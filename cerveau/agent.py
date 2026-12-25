"""The agent: the loop that lets the LLM use the tools.

One question can take several rounds:
  question -> LLM asks for search -> we run it -> LLM asks for get_related
  -> we run it -> LLM writes the answer.
Writes are different: add_record only PREPARES the row. The loop pauses,
the user clicks Confirmer or Annuler, then resume() finishes the turn.
"""
import json
import sys
from contextlib import closing
from dataclasses import dataclass
from datetime import date

from cerveau.db import DB_PATH, connect
from cerveau.llm import LLMError, make_chat
from cerveau.privacy import Pseudonymizer
from cerveau.tools import TOOL_SPECS, ToolError, add_record, commit_record, get_related, search

MAX_STEPS = 8  # safety stop: never more than 8 LLM rounds for one question

SYSTEM_PROMPT = """You are the Cerveau de la Maison, the shared memory of Maison Vanderose, \
a talent and events agency. You answer questions about its brands, clients, contacts, \
talents, projects and opportunities, using ONLY the tools. Never invent data.

Rules:
- Always answer in French, short and clear. Use lists when there are several items.
- The database is in English: translate common words before searching (Italie -> Italy, marque -> brand). \
Never translate proper names (venues, brands, people, projects): search them exactly as written, e.g. "Le Chat Noir".
- Names like TALENT_07 or CONTACT_01 are pseudonyms that protect people's privacy. \
Use them exactly as they are; never guess the real name.

What the user must never see:
- Never show column names (last_interaction_date, deal_type...), ids ("id 14"), table names, \
or the word "never". Say it in plain French ("aucun échange enregistré").
- Never show raw codes in English. Translate them: paid = payant, gifted = offert, affiliate = affiliation, \
hybrid = mixte; idea = idée, pitched = proposée, in_discussion = en discussion, won = gagnée, lost = perdue; \
brand = marque, client = client, agency = agence, venue = lieu, vendor = prestataire, platform = plateforme; \
opportunity = opportunité.
- Write dates in French: "1er janvier 2027", "28 décembre 2026", never 2027-01-01.

Following up ("relancer"):
- search on organizations gives each one a "relationship". Only "already in touch" organizations can be \
"not followed up". "prospect, never contacted" ones must never be listed as "not followed up": if relevant, \
mention them separately, in one line ("Prospects jamais contactés : …").
- An "already in touch" organization with "no exchange recorded" counts as not followed up since any date: \
say we worked together or were in discussion, but no exchange is recorded.

Talents on a project:
- get_related gives each talent a discipline (their general discipline) and a role (their role on that project). \
Always show both, labelled, in this exact format: "TALENT_06 : dance captain (discipline : dancer)". \
If the role is the same as the discipline, show it once: "TALENT_07 : dancer".

Adding something (add_record):
- Never invent a value. Only use what the user said or what you found with the tools.
- Before calling add_record, check what is missing. For an opportunity: the type of deal (payant, offert, \
affiliation, mixte) and the stage, unless the user gave them. For an organization: its type \
(marque, agence, client, lieu, prestataire, plateforme) and its sector (for example beauté, voyage, \
lifestyle, maison, tech, mode), unless the user gave them. If something is missing, ask ONE short question \
in French that lists the missing items, and wait for the answer. Don't call add_record in the same turn.
- An opportunity needs a title from the user. If they didn't give one, ask for it (in the same question \
as the other missing items). Never use a place or a date as the title.
- Two different dates, never mix them up: the date of the collaboration itself (the project) and the \
date the pitch was sent (an interaction).
- If the user gives a place or a date for the collaboration ("en Provence, mai 2027") and no existing \
project matches, offer to create the project first: name, city or region, country, start date \
(a month alone = the 1st of that month). Then link the opportunity to it.
- If the stage is proposée, en discussion, gagnée or perdue, a pitch already happened. Ask when it was \
sent and how (e-mail, message Instagram, appel, rendez-vous...) and put it in pitch_date and \
pitch_channel on the opportunity itself. It is saved with it.
- If the stage is idée, also ask by when the user wants to pitch (in the same question). If they give a \
date, put next_action = "pitcher" and next_action_date on the opportunity. If they don't want one, that's fine.
- A new project's name comes from the user. Ask for it; you may suggest one in the question.
- Before the first card, list EVERYTHING that is missing for every record involved (a new organization: \
type and sector; a new project: name and start date; the opportunity: title, deal type, stage, and the \
pitch if past idea, or the pitch deadline if idée) and ask it all in ONE French question, as a short list.
- Then propose the cards one by one, in this order: organization, project, opportunity.
- Once you have everything, call add_record. The user sees the row with Confirmer / Annuler buttons, \
so don't ask "je confirme ?" in text.
- If the user clicks Annuler: nothing is saved. Do not propose the row again. Ask one short question: \
what should change?
- After a save, confirm in one or two short French sentences that repeat what was saved (for an opportunity: title, brand, project, deal type, stage, follow-up date if any), without the id. If another card is still to come (project, opportunity, interaction), say so and propose it.

Dates:
- Today is {today}. Turn relative dates into YYYY-MM-DD in the tool arguments only. \
"la semaine prochaine" = the Monday of next week.
- A month without a year means the most recent one (septembre = September of this year or last)."""

@dataclass
class AgentReply:
    text: str              # what the LLM said (with pseudonyms)
    pending: dict = None   # a row waiting for Confirmer/Annuler, or None


class Agent:
    def __init__(self, provider, db_path=DB_PATH, chat=None):
        self.db_path = db_path
        self.refresh_names()
        today = date.today()
        system = SYSTEM_PROMPT.format(today=f"{today.strftime('%A')} {today.isoformat()}")
        self.chat = chat or make_chat(provider, system, TOOL_SPECS)
        self.pending = None  # the prepared row, its tool call, and the turn's other results
        self.cancelled = False  # True right after Annuler: no new row until the user speaks again

    def refresh_names(self):
        with closing(connect(self.db_path)) as conn:
            self.privacy = Pseudonymizer(conn)

    def ask(self, question):
        """A new question from the user. Real names are masked before the LLM sees them."""
        if self.pending:
            return AgentReply("Confirme ou annule d'abord l'ajout en attente.", self.pending["record"])
        self.cancelled = False
        self.chat.add_user(self.privacy.mask(question))
        return self.run()

    def resume(self, confirmed):
        """The user clicked Confirmer (True) or Annuler (False)."""
        call, record, results = self.pending["call"], self.pending["record"], self.pending["results"]
        self.pending = None
        if confirmed:
            with closing(connect(self.db_path)) as conn:
                new_id = commit_record(conn, record)
            self.refresh_names()  # a new talent or contact gets a token
            outcome = {"saved": True, "table": record["table"], "id": new_id}
        else:
            self.cancelled = True
            outcome = {"saved": False, "reason": "The user clicked Annuler. Nothing was saved. "
                       "Do not propose the row again: ask in one short French question what should change."}
        results.append((call, json.dumps(outcome)))
        self.chat.add_tool_results(results)
        return self.run()
    
    def run(self):
        """Call the LLM, run the tools it asks for, repeat until it answers in words."""
        try:
            for _ in range(MAX_STEPS):
                reply = self.chat.step()
                if not reply.tool_calls:
                    return AgentReply(reply.text)

                results = []
                for call in reply.tool_calls:
                    if call.name == "add_record" and self.cancelled:
                        # Code-level guard: after Annuler, the LLM may not re-propose on its own.
                        results.append((call, json.dumps({"error": "The user just cancelled. "
                                        "Ask what should change before proposing anything."})))
                    elif call.name == "add_record" and self.pending is None:
                        record, error = self.prepare(call)
                        if record:  # valid row: pause and wait for the user
                            self.pending = {"call": call, "record": record, "results": results}
                        else:       # invalid: the error goes back so the LLM can fix it
                            results.append((call, error))
                    else:
                        results.append((call, self.execute(call)))

                if self.pending:
                    return AgentReply(reply.text, self.pending["record"])
                self.chat.add_tool_results(results)
            return AgentReply("Je n'ai pas trouvé de réponse en assez peu d'étapes. Reformule ta question ?")
        except LLMError as e:
            return AgentReply(f"⚠️ {e}")

    def execute(self, call):
        """Run a read tool. The result is masked before it goes back to the LLM."""
        args = self.privacy.unmask_args(call.arguments)
        try:
            with closing(connect(self.db_path)) as conn:
                if call.name == "search":
                    result = search(conn, **args)
                elif call.name == "get_related":
                    result = get_related(conn, **args)
                elif call.name == "add_record":
                    result = {"error": "Only one addition at a time. Wait for the confirmation, then try again."}
                else:
                    result = {"error": f"Unknown tool {call.name!r}"}
        except (ToolError, TypeError) as e:  # TypeError = wrong or missing arguments
            result = {"error": str(e)}
        return self.privacy.mask(json.dumps(result, ensure_ascii=False, default=str))

    def prepare(self, call):
        """Check an add_record request. Returns (row, None) if valid, (None, error) if not."""
        args = self.privacy.unmask_args(call.arguments)
        try:
            with closing(connect(self.db_path)) as conn:
                return add_record(conn, **args), None
        except (ToolError, TypeError) as e:
            return None, self.privacy.mask(json.dumps({"error": str(e)}, ensure_ascii=False))

    def show(self, text, real_names):
        """What to put on screen: pseudonyms, or real names if the toggle is on."""
        masked = self.privacy.mask(text)
        return self.privacy.unmask(masked) if real_names else masked

# Chat in the terminal:  python -m cerveau.agent gemini
if __name__ == "__main__":
    agent = Agent(sys.argv[1] if len(sys.argv) > 1 else "gemini")
    print("Cerveau de la Maison. Pose une question (Ctrl+C pour quitter).")
    try:
        while True:
            reply = agent.ask(input("\nToi : "))
            while True:
                print("\nCerveau :", agent.show(reply.text, real_names=False))
                if not reply.pending:
                    break
                print("À ajouter :", agent.show(json.dumps(reply.pending["display"], ensure_ascii=False), False))
                reply = agent.resume(input("Confirmer ? (o/n) ").strip().lower() == "o")
    except (KeyboardInterrupt, EOFError):
        print("\nÀ bientôt.")    