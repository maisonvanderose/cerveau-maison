# Contributions log

Who brought which idea or decision to Le Cerveau de la Maison, beyond Hyperion (Claude) writing code with me.
Format: `date · who · what · status`. Newest at the bottom. Hands-on work counts too.

**Who:** `Alex` = me · `Atlas` = Atlas (ChatGPT: review, LLM-as-judge, artistic voice) · `Alex+H` = an idea of mine shaped together with Hyperion.

---

## Product and vision

- `2026-12-11 · Alex · The project itself: my own conversational agent for Maison Vanderose, as a working demo for the Koïno mission · adopted`
- `2026-12-12 · Alex · Real seed data from my brand/collab pipeline instead of fake data · adopted`
- `2026-12-12 · Alex · Reversible pseudonymisation of names and emails ("Orrrr we can anonymise/hash them…") · adopted, refined into tokens + local mapping table`
- `2026-12-12 · Alex · The « Sur mesure » button: switch the theme live from Maison Vanderose to the client's colours · adopted`
- `2026-12-12 · Alex · Business vision: one engine, two editions (Creator and Agency); Creator Concierge; guinea pig = me · adopted`
- `2026-12-12 · Atlas · "The smallest real agent first": no dashboard or multi-agent before something works · adopted as the build rule`

## Data model

- `2026-12-14 · Alex · Opportunity pipeline split into three stories: sale (idea → pitched → in discussion → won/lost), production (creative → filming → editing → revision → completed), payment (amount, due date, paid date) · adopted`
- `2026-12-14 · Alex · Ask Atlas to review the schema against how brand deals really work · done`
- `2026-12-14 · Atlas · Six separate life cycles (relationship, opportunity, project, deliverable, contract, payment); organizations, interactions, deliverables, deal type, confirmation before writes, provenance, usage rights, exclusivity, affiliate · adopted (Friday subset) + target model in PLAN.md`
- `2026-12-14 · Alex · Social platforms and handles for brands, contacts and talents · adopted as the social_profiles table`
- `2026-12-14 · Alex+H · Cut Atlas's MVP down to what fits by Friday, rest schema-ready · decided`
- `2026-12-14 · Alex · Spotted that agency, venue and end client of one gig were separate roles (Encore Talent / Grand Hall Theater / Northfield Health) · adopted as the project_organizations link table`
- `2026-12-14 · Atlas · Seed rules: no won/paid/completed without evidence, unknowns stay empty · applied to all seed data`
- `2026-12-14 · Alex · Pointed to the Maison Vanderose Dropbox as the seed source; corrected names, fees and cities from memory (Moreau, Chloé Garnier, Encore Talent ~$800, San Francisco) · done`
- `2026-12-14 · Atlas · schema.sql review: caught the missing opportunities.stage column (real bug), PRAGMA foreign_keys must be enabled per connection, cross-account integrity, orphan interactions · stage + orphan CHECK fixed by Alex; PRAGMA in db.py; cross-account documented for phase 4`

## Engineering and setup

- `2026-12-14 · Alex · Python 3.13 instead of 3.15 (lesson from AdoptionIA: libraries lag behind new versions) · adopted`
- `2026-12-14 · Alex · Code and commits in English, agent UI and demo data in French · adopted`
- `2026-12-14 · Alex · Short repo name cerveau-maison; suffix -mv when a name is taken · adopted`
- `2026-12-14 · Alex · Daily JOURNAL.md so Atlas stays up to date by reading the repo · adopted`
- `2026-12-14 · Alex · Hands-on: created the venv, .gitignore, first commit, GitHub repo and push myself; caught and fixed two remote URL typos with git remote -v · done`
- `2026-12-14 · Alex · Hands-on: typed schema.sql by hand (10 tables), found and fixed 4 syntax bugs in projects from the SQLite error message · done`
- `2026-12-14 · Alex · Hands-on: ran the integrity tests myself in an in-memory database (CHECK, foreign key, defaults, NOT NULL, composite key, JOIN) · all pass`
- `2026-12-14 · Alex · Hands-on: cerveau/db.py (connection with foreign keys per connection, database creation with an overwrite lock); ran it, checked the 10 tables in the real file, tested the lock; rewrote the error message in my own voice · done`
- `2026-12-14 · Atlas · db.py review: close the connection and remove a half-built database if schema creation fails · adopted`
- `2026-12-14 · Alex · Hands-on: added the try/except cleanup, then tested it by deliberately breaking schema.sql (error re-raised, no leftover file, clean rebuild) · done`
- `2026-12-14 · Alex · Hands-on: added the platform type and the project_organizations table to schema.sql, rebuilt the database, typed organizations.csv and checked every seed file's columns with awk · done`
- `2026-12-14 · Alex · Called the balance: Hyperion writes data files and boilerplate, I keep code that teaches me something, decisions and milestone checks · adopted`
- `2026-12-18 · Alex · Hands-on: typed cerveau/tools.py steps 4a–4c and named the variables in clean() myself (key, value) · done`
- `2026-12-18 · Alex+H · Accent-insensitive search: COLLATE NOCASE only handles ASCII, so unaccent() is registered in SQLite and used in search and find_id; tested in a scratch copy first · adopted`
- `2026-12-18 · Alex · System prompt rule: translate common words (Italie → Italy), never proper names · adopted`
- `2026-12-19 · Alex · Hands-on: built and committed tools, pseudonymisation, agent loop, tests, Streamlit app, LLM layer and README in one day; fixed the triple-quote punctuation myself (2c59fc2) · done`
- `2026-12-19 · Alex · Hands-on: debugged "ModuleNotFoundError: dotenv" and worked out that streamlit ran outside the venv; fix: python -m streamlit run app.py · done`
- `2026-12-22 · Alex+H · Demo built voice first, screen second, cut together in iMovie, so the model's waiting time disappears · adopted`
- `2026-12-23 · Alex · Hands-on: scrubbed real names from the git history with git filter-repo, re-added the remote and force-pushed, then made the repo public · done`
- `2026-12-23 · Alex · Recorded the voice-over (35 takes, FR and EN); spotted the plosives and fixed them with a windscreen; snapped as a sync marker · done`
- `2026-12-23 · Alex · Kept FR_05 as is: the video is a dress rehearsal for the AFNAP demo · adopted`
- `2026-12-24 · Alex · notes/ folder kept out of git for collaborators' production notes (Calliope's first two notes) · done`
- `2026-12-24 · Alex · Hands-on: fixed "no upstream branch" after the history rewrite with git push --set-upstream origin main · done`
- `2026-12-25 · Alex · Hands-on: click-tested every demo path before re-filming and logged each problem with screenshots (prospects mislabelled, invented fields, Annuler re-proposing, Gemini timeouts) · done`
- `2026-12-25 · Alex · Organizations need a sector (beauty, travel, home...) as well as a type · adopted`
- `2026-12-25 · Alex · The collaboration date (a project) and the pitch date (an interaction) are two separate facts, and the agent must ask for both · adopted`
- `2026-12-25 · Alex · Confirmed cards stay in the conversation, marked as saved, and the reply restates what was saved · adopted`
- `2026-12-25 · Alex · Product direction: the agent takes input in any form (typed, pasted e-mail, inbox, proposal screenshot or PDF) and keeps asking until the record is complete; first step done, the code refuses incomplete rows · adopted`
- `2026-12-25 · Alex · Data model from a real case: a project is the umbrella (a trip, a shoot), each brand is its own opportunity under it, crew like a photographer go on the project as talents; projects must be renamable as they grow · adopted (edit tool to build)`
- `2026-12-25 · Alex · Pitch deadline at the idea stage, so a future reminder agent can ping before it ("should we prep the moodboard?") · adopted (agent asks; reminder agent on the roadmap)`
