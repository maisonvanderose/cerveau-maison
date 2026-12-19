# Le Cerveau de la Maison

A conversational "shared brain" for a talent and events agency. You ask questions in French, in plain language, and the agent searches, cross-references and adds records in the agency's database. It runs on Gemini, Groq, Claude, GPT or Grok, switched in one click.

Built on real data from my own agency, Maison Vanderose (contracts, invoices, proposals from 2023–2025).

## What it does

| You ask | What happens |
|---|---|
| « Quelles marques n'avons-nous pas relancées depuis septembre ? » | Searches brands with their last contact date, then filters |
| « Quels talents avons-nous déjà engagés en Italie ? » | Finds the projects in Italy, then the talents linked to them |
| « Ajoute une opportunité avec Bose sur le projet Florence, avec une relance la semaine prochaine. » | Prepares the record and checks it against the database rules. **Nothing is saved until you click Confirmer.** |

## Architecture

```
app.py (Streamlit, French UI, « Sur mesure » themes)
   │
cerveau/agent.py      the loop: LLM → tools → LLM … → answer; pauses before any write
   ├── cerveau/llm.py       one interface, two adapters: OpenAI format (Gemini, Groq, GPT, Grok) + Anthropic (Claude)
   ├── cerveau/privacy.py   real names → TALENT_07 / CONTACT_01 before anything leaves the machine
   └── cerveau/tools.py     search · get_related · add_record (the LLM never writes SQL)
          │
      SQLite (schema.sql: 11 tables, foreign keys, CHECK rules)
```

- **LLM abstraction:** the agent only knows `add_user()`, `step()`, `add_tool_results()`. A new provider is one entry in `PROVIDERS`.
- **Safe writes:** `add_record` does a dry-run insert (SQLite checks every rule, then rolls back) and the user confirms before the real insert. Errors go back to the LLM so it can correct itself.
- **Privacy by design:** people's names and emails are swapped for stable pseudonyms before every LLM call, and swapped back only on screen.
- **Ready for more agents:** the tools are plain functions over the database. Other agents (ingestion, reminders, an MCP server) can plug into the same base.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then add a free Gemini or Groq key
python -m cerveau.db          # create the database
python -m cerveau.seed        # load the seed data (CSV files, private)
streamlit run app.py
```

Terminal version: `python -m cerveau.agent gemini`. Tests (no API key needed, a fake LLM plays the model): `pytest`.

## Next

Ingestion from documents, emails and meeting notes (extraction → human validation → records); contracts table; an evaluation set of 20–30 questions to compare models; accounts and roles; an MCP server so other assistants can use the same brain.