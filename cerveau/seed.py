"""
Load the seed CSVs (data/private/seed/) into the database.
Run on a fresh database:  python -m cerveau.seed
The CSVs use NAMES ("Harbor & Pine Inc."), the database uses IDS (3).
Turning one into the other is the job of this file.
"""
import csv

from cerveau.db import DB_PATH, ROOT, connect

SEED_DIR = ROOT / "data" / "private" / "seed"


def read_csv(filename):
    """
    Read a seed CSV and return a list of dicts, one per row.
    Empty cells become None, so SQLite stores NULL and not "" (an empty string
    would break the CHECK rules and the number columns).
    """
    with open(SEED_DIR / filename, newline="", encoding="utf-8") as f:
        return [
            {key: (value if value != "" else None) for key, value in row.items()}
            for row in csv.DictReader(f)
        ]


def id_of(conn, table, name, column="name"):
    """Return the id of the row in `table` whose `column` equals `name`.
    - If name is None (empty cell in the CSV), return None.
    - If no row matches, raise an error that says which table and which name,
      so a typo in a CSV is caught immediately instead of silently ignored.
    """
    if name is None:
        return None
    row = conn.execute(
        f"SELECT id FROM {table} WHERE {column} = ?", (name,)
    ).fetchone()

    if row is None:
        raise ValueError(f"No row in {table} with {column} = {name!r}")
    return row["id"]


def seed_account(conn):
    """
    Every row belongs to an account. For now there is one: the house.
    """
    cur = conn.execute("INSERT INTO accounts (name) VALUES (?)", ("Maison Vanderose",))
    return cur.lastrowid


# ---------------------------------------------------------------------------
# WORKED EXAMPLE: no name→id lookups needed, only the account.
# ---------------------------------------------------------------------------
def seed_organizations(conn, account_id):
    rows = read_csv("organizations.csv")
    for row in rows:
        conn.execute(
            "INSERT INTO organizations (account_id, name, type, sector, notes) "
            "VALUES (?, ?, ?, ?, ?)",
            (account_id, row["name"], row["type"], row["sector"], row["notes"]),
        )
    print(f"organizations: {len(rows)}")


# ---------------------------------------------------------------------------
# YOUR TURN. Same pattern as above. The new ingredient is id_of():
# where the CSV has a name, the INSERT needs id_of(conn, "<table>", row["<col>"]).
# The order of the functions matters: a row can only point to rows that
# already exist (that's what the foreign keys enforce).
# ---------------------------------------------------------------------------
def seed_contacts(conn, account_id):
    rows = read_csv("contacts.csv")
    for row in rows:
        conn.execute(
            "INSERT INTO contacts (account_id, name, organization_id, email, role, how_we_met, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (account_id, row["name"], id_of(conn, "organizations", row["organization"]), row["email"], row["role"], row["how_we_met"], row["notes"]),
            )
    print(f"contacts: {len(rows)}")

def seed_projects(conn, account_id):
    rows = read_csv("projects.csv")
    for row in rows:
        conn.execute(
            "INSERT INTO projects (account_id, name, city, country, start_date, end_date, budget, status) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (account_id, row["name"], row["city"], row["country"], row["start_date"], row["end_date"], row["budget"], row["status"]),
            )
    print(f"projects: {len(rows)}")

def seed_talents(conn, account_id):
    rows = read_csv("talents.csv")
    for row in rows:
        conn.execute(
            "INSERT INTO talents (account_id, name, discipline, city, languages, notes) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (account_id, row["name"], row["discipline"], row["city"], row["languages"], row["notes"]),
            )
    print(f"talents: {len(rows)}")


def seed_project_organizations(conn):
    rows = read_csv("project_organizations.csv")
    for row in rows:
        conn.execute(
            "INSERT INTO project_organizations (project_id, organization_id, role) "
            "VALUES (?, ?, ?)",
            (id_of(conn, "projects", row["project"]), id_of(conn, "organizations", row["organization"]), row["role"]),
            )
    print(f"project_organizations: {len(rows)}")    

def seed_talent_projects(conn):
    rows = read_csv("talent_projects.csv")
    for row in rows:
        conn.execute(
            "INSERT INTO talent_projects (talent_id, project_id, role) "
            "VALUES (?, ?, ?)",
            (id_of(conn, "talents", row["talent"]), id_of(conn, "projects", row["project"]), row["role"])
            )
    print(f"talent_projects: {len(rows)}")

def seed_opportunities(conn, account_id):
    rows = read_csv("opportunities.csv")
    for row in rows:
        conn.execute(
            "INSERT INTO opportunities (account_id, title, organization_id, contact_id, project_id, deal_type, stage, value, currency, next_action, next_action_date, lost_reason, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (account_id, row["title"], id_of(conn, "organizations", row["organization"]), id_of(conn, "contacts", row["contact"]), 
                id_of(conn, "projects", row["project"]), row["deal_type"], row["stage"], row["value"], row["currency"], row["next_action"],
                row["next_action_date"], row["lost_reason"], row["created_at"] or "2026-12-14"),
            )
    print(f"opportunities: {len(rows)}")

def seed_interactions(conn, account_id):
    rows = read_csv("interactions.csv")
    for row in rows:
        conn.execute(
            "INSERT INTO interactions (account_id, date, channel, contact_id, organization_id, opportunity_id, summary, follow_up_date) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (account_id, row["date"], row["channel"], id_of(conn, "contacts", row["contact"]), id_of(conn, "organizations", row["organization"]), 
                id_of(conn, "opportunities", row["opportunity"], column="title"), row["summary"], row["follow_up_date"])
            )
    print(f"interactions: {len(rows)}")
    # opportunity is looked up by TITLE, not name: id_of(..., column="title")

def seed_deliverables(conn, account_id):
    rows = read_csv("deliverables.csv")
    for row in rows:
        conn.execute(
            "INSERT INTO deliverables (account_id, opportunity_id, platform, format, quantity, due_date, production_stage, revisions_allowed, revisions_used, publish_date, url) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (account_id, id_of(conn, "opportunities", row["opportunity"], column="title"), row["platform"], row["format"], row["quantity"], row["due_date"], row["production_stage"], row["revisions_allowed"], row["revisions_used"], row["publish_date"], row["url"])
        )
    print(f"deliverables: {len(rows)}")
   
def seed_social_profiles(conn, account_id):
    rows = read_csv("social_profiles.csv")
    for row in rows:
        talent_id = contact_id = organization_id = None
        if row["owner_type"] == "talent":
            talent_id = id_of(conn, "talents", row["owner"])
        elif row["owner_type"] == "contact":
            contact_id = id_of(conn, "contacts", row["owner"])
        elif row["owner_type"] == "organization":
            organization_id = id_of(conn, "organizations", row["owner"])
        else:
            raise ValueError(f"Unknown owner_type: {row['owner_type']!r}")
        conn.execute(
            "INSERT INTO social_profiles (account_id, talent_id, contact_id, organization_id, platform, handle, followers) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (account_id, talent_id, contact_id, organization_id, row["platform"], row["handle"], row["followers"]),
        )
    print(f"social_profiles: {len(rows)}")


def main(db_path=DB_PATH):
    conn = connect(db_path)
    with conn:  # one transaction: if anything fails, NOTHING is saved
        account_id = seed_account(conn)
        seed_organizations(conn, account_id)
        seed_contacts(conn, account_id)
        seed_projects(conn, account_id)
        seed_talents(conn, account_id)
        seed_project_organizations(conn)
        seed_talent_projects(conn)
        seed_opportunities(conn, account_id)
        seed_interactions(conn, account_id)
        seed_deliverables(conn, account_id)
        seed_social_profiles(conn, account_id)
    conn.close()
    print("Seed done.")


if __name__ == "__main__":
    main()
