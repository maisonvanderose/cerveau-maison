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

**Decided**
- Repo name `cerveau-maison` (no articles); suffix `-mv` when a name is taken. Product name stays "Le Cerveau de la Maison".
- Code, commits and README in English; the agent's interface and demo data in French.
- **Data model** after Atlas's review: six separate life cycles (relationship, opportunity, project, deliverable, contract, payment). Friday subset = 9 tables: accounts, organizations, contacts, interactions, opportunities, deliverables, projects, talents, talent_projects. Payments, contracts/rights, affiliate, affiliations, ingestion and provider switching are schema-ready, built after Friday. Details in PLAN.md.
- Social profiles in their own table (one row per platform and handle; store the handle, build the URL in code).
- Opportunity stages: idea → pitched → in_discussion → won / lost. Production stages (per deliverable): creative → filming → editing → revision → completed.
- Store facts, calculate conclusions ("late payment" is computed, never stored).
- Confirmation before any write by the agent.
- Seed data: 10–20 real records typed by hand in a spreadsheet, exported to CSV in `data/private/`.

**Next (Tue 15)**
- Seed data spreadsheet → CSV → load script.
- Then the three tools: `search`, `get_related`, `add_record`, tested on their own; pseudonymisation layer.
