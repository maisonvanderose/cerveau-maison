# Journal: Le Cerveau de la Maison

One entry per working day: what was done, what was decided, what's next. Short enough to paste to Atlas.
The full plan lives in [PLAN.md](PLAN.md); the timeline in [ROADMAP.md](ROADMAP.md).

---

## Mon 14 Dec 2026 · Sprint day 1

**Done**
- Project folder `~/Developer/cerveau-maison`, Python 3.13.2 virtual environment (same as AdoptionIA; 3.15 is too new for some libraries).
- `.gitignore`: `.venv/`, `.env`, `*.db`, `__pycache__/`, `data/private/`, `.DS_Store`. Real data and secrets never go to GitHub.
- First commit `f1cd653` "Add project plan and roadmap", pushed to the **private** repo `github.com/maisonvanderose/cerveau-maison`.
- **`schema.sql` typed by hand: 10 tables** (accounts, organizations, contacts, projects, opportunities, interactions, deliverables, talents, talent_projects, social_profiles), with foreign keys, `CHECK` guard rails, defaults and a composite key. Tested in an in-memory database: the guard rail rejects a mistyped value (`'brnad'`).
- `CONTRIBUTIONS.md`: log of who brought which idea (me, Atlas), plus my hands-on work.
- `cerveau/db.py` (pulled forward from Tuesday): `connect()` enables foreign keys on every connection (Atlas's point), `create_database()` builds `data/private/cerveau.db` from `schema.sql` and refuses to overwrite an existing database.
- **Schema, 11 tables:** `'platform'` added to organization types; new link table `project_organizations` (venue / end client / partner), so a gig can say "booked by Encore Talent, at the Grand Hall Theater, for Northfield Health".
- **Seed data from the Maison Vanderose Dropbox** (contracts, invoices, proposals; read locally, nothing sent anywhere): 9 CSV files in `data/private/seed/` (git-ignored). 12 organizations, 9 projects (2023–2025: San Francisco, Atherton, Saint-Tropez, Los Angeles, Florence), 12 opportunities (9 won, totals summed from the invoices, USD and EUR; 3 wish-list ideas: Maison Cosy, Bose, Lofree), 35 talents, 52 talent-project links, 3 interactions, 1 contact, 1 deliverable. Column check passed on every file.

**Decided**
- Repo name `cerveau-maison` (no articles); suffix `-mv` when a name is taken. Product name stays "Le Cerveau de la Maison".
- Code, commits and README in English; the agent's interface and demo data in French.
- **Data model** after Atlas's review: six separate life cycles (relationship, opportunity, project, deliverable, contract, payment). Friday subset = 9 tables: accounts, organizations, contacts, interactions, opportunities, deliverables, projects, talents, talent_projects. Payments, contracts/rights, affiliate, affiliations, and ingestion are schema-ready, built after Friday. Details in PLAN.md. **Correction 15 Dec:** switching between LLM providers is an explicit Koïno requirement, so it is in the Friday demo (at least two providers, switched by config); see KOINO_BRIEF.md.
- Social profiles in their own table (one row per platform and handle; store the handle, build the URL in code).
- Opportunity stages: idea → pitched → in_discussion → won / lost. Production stages (per deliverable): creative → filming → editing → revision → completed.
- Store facts, calculate conclusions ("late payment" is computed, never stored).
- Confirmation before any write by the agent.
- Seed data: real records from past gigs. Atlas's rules applied: no "won" or "completed" without a signed contract or invoice as evidence, unknowns stay empty.
- Money lives on the opportunity (the deal), not the project (the event), with its currency, so nothing is counted twice.
- Real names stay in the private database; the demo video shows pseudonyms only.
- Division of work for the sprint: Hyperion writes data files and repetitive boilerplate; I write the code that teaches me something, make the decisions, and run one check per milestone.

**Next (Tue 15)**
- `seed.py`: read the CSVs, turn names into ids, load the database.
- Then the three tools: `search`, `get_related`, `add_record`, tested on their own; pseudonymisation layer.

---

## Tue 15 Dec 2026 · Sprint day 2

**Done**
- Re-read the Koïno mission and saved it word for word in `KOINO_BRIEF.md`, with a checklist of every deliverable and how the Friday demo shows it (committed Wed).
- **Correction:** switching between LLM providers is an explicit Koïno requirement, so it moved into the Friday demo (at least two providers, switched by config).
- AFNAP got its own plan file (`~/Developer/afnap/PLAN.md`); PLAN.md now points to it.
- New idea in PLAN.md: **the family notebook**, a shared handoff space (markdown files in git + an MCP server) that Atlas, Hyperion, Iris and Callie read and write through scheduled tasks. Multi-agent answer for Koïno, Bloc 2 material for the RNCP.
- No code: a low day (about 3 hours). `seed.py` moved to Wednesday.

**Next (Wed 16)**
- `seed.py`, then the three tools and the pseudonymisation layer.

---

## Wed 16 Dec 2026 · Sprint day 3

**Done**
- `facebook` added to the social platforms in `schema.sql`; Koïno brief, AFNAP pointer and family notebook plan committed (`a9aa6ad`).
- **`cerveau/seed.py`**, worked through step by step: reads the 9 CSVs, turns names into ids, loads the database in one transaction. Ran it on the real data, committed (`da751e7`).
- **Plan reset at 22:00.** We were a day behind and the step-by-step pace couldn't make Friday, which is fixed (the Koïno CEO has the date). Hyperion built the rest of the MVP in a scratch copy, tested it end to end (17 automated tests passing, interface checked on screenshots), and turned it into two personal build guides, `docs/Build_Thursday.md` and `docs/Build_Friday.md`: every file block by block, why each piece exists, and a check after each step. I type and run every step myself.
- What the guides build: the three tools (`search`, `get_related`, `add_record` with confirmation), pseudonymisation (TALENT_01, CONTACT_01… before anything reaches a model), the LLM abstraction layer, the agent loop, tests, and the Streamlit interface with the three themes (Maison Vanderose, Neutre, Koïno) behind the « Sur mesure » button.

**Decided**
- **Demo models:** Gemini 3.8 Flash (Google) and GPT-OSS 120B via Groq, both free. Claude, GPT and Grok adapters are written and switch on as soon as a key is in `.env`.
- The build guides stay out of git (personal learning notes).
- One demo project renamed "Florence Wedding" so no client names appear on screen.
- After Friday I rebuild pieces with the guide closed (privacy layer first, then `search`), so the understanding is mine and not only the code.

**Next**
- **Thu 17:** follow `Build_Thursday.md` (after the doctor): data rename, keys, tools, privacy, first real model calls, agent, tests, interface, README, push.
- **Fri 18 morning:** rehearse, record the 3-minute demo, upload as an unlisted video, apply on rejoindre.koino.fr and message the CEO.

---

## Thu 17 Dec 2026 · Sprint day 4

**Done**
- Doctor in the afternoon; no code.
- Found the BSG (Sorbonne library) software engineer listing and prepared the application, letter by Atlas.

**Decided**
- **New timeline:** build Friday and the weekend, record over the weekend, send the video **Monday 21 Dec** morning. The Koïno CEO hasn't answered Monday's InMail, so the Friday date was only ever ours. The video goes as a follow-up in the same thread.
- Mon–Wed next week: library days at the Marais (rue Pavée) while the plumbers are in.

---

## Fri 18 Dec 2026 · Sprint day 5

**Done**
- **Step 0:** personal build guides kept out of git (`3b1f637`).
- **Step 1:** demo project renamed "Florence Wedding", checked with `grep` (no matches left), database rebuilt, all seed counts match.
- **Steps 2–3:** `requirements.txt` (`ac847ca`), `.env` with the keys, `.env.example` with empty values (`25f5634`, `e693e78`).
- **Step 4 in progress:** `cerveau/tools.py`, 4a to 4c typed and understood (my own names in `clean()`: `key`, `value`).
- **Accent-insensitive search added to the plan:** `COLLATE NOCASE` only handles ASCII, so "Évian" ≠ "evian". New `unaccent()` function in `db.py`, registered in SQLite and used in `search` and `find_id` (new step 4f, new test, 18 tests expected). Tested in a scratch copy first.
- **System prompt rule:** translate common words (Italie → Italy), never proper names (Le Chat Noir).
- **Learning plan:** two speeds. The build follows the guide, with one deep question per step; everything else goes to the pantry (`docs/Build_Digest.md`, 20 entries + library sessions) for library days.
- Pantry Session 5 added: judge House Brain's trajectories with **raven-1** (free until 31 Dec), including "did it confirm before writing?". Not weekend scope.

**Next**
- **Tonight (after pharmacy + 6:45 meds):** finish Step 4 (4d, 4e, 4f, check, commit) at minimum; ideally through Step 7.
- **Weekend:** rest of the guide, then rehearse and record the 3-minute demo.
- **Mon 21:** video link into the applications, follow-up to Koïno in the same InMail thread.
