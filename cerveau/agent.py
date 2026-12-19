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
- To add something, call add_record directly with every field you can fill in. \
The user will see a Confirmer button, so don't ask for permission in text first.
- Today is {today}. Turn relative dates ("la semaine prochaine") into YYYY-MM-DD.
- A month without a year means the most recent one (septembre = September of this year or last)."""

@dataclass
class AgentReply:
    text: str              # what the LLM said (with pseudonyms)
    pending: dict = None   # a row waiting for Confirmer/Annuler, or None


class Agent:
    def __init__(self, provider, db_path=DB_PATH, chat=None):
        self.db_path = db_path
        self.refresh_names()
        system = SYSTEM_PROMPT.format(today=date.today().isoformat())
        self.chat = chat or make_chat(provider, system, TOOL_SPECS)
        self.pending = None  # the prepared row, its tool call, and the turn's other results

    def refresh_names(self):
        with closing(connect(self.db_path)) as conn:
            self.privacy = Pseudonymizer(conn)

    def ask(self, question):
        """A new question from the user. Real names are masked before the LLM sees them."""
        if self.pending:
            return AgentReply("Confirme ou annule d'abord l'ajout en attente.", self.pending["record"])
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
            outcome = {"saved": False, "reason": "The user cancelled. Nothing was saved."}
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
                    if call.name == "add_record" and self.pending is None:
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