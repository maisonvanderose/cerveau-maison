"""The agent's three tools: search, get_related, add_record.

The LLM never writes SQL. It can only call these functions, with arguments
that are checked here first. That is the safety rail of the whole project.
"""
import sqlite3

ACCOUNT_ID = 1  # one account for now: Maison Vanderose

# The tables the agent may read, and the column that "names" a row in each.
TABLES = {
    "organizations": "name",
    "contacts": "name",
    "projects": "name",
    "talents": "name",
    "opportunities": "title",
    "interactions": "summary",
    "deliverables": "format",
    "social_profiles": "handle",
}

# The tables the agent may add rows to (always after the user confirms).
WRITABLE = {"organizations", "contacts", "projects", "talents",
            "opportunities", "interactions", "deliverables"}

# Foreign keys: the column, the table it points to, and that table's name column.
# Used in both directions: ids -> names when reading, names -> ids when writing.
LINKS = {
    "organization_id": ("organizations", "name"),
    "contact_id": ("contacts", "name"),
    "project_id": ("projects", "name"),
    "opportunity_id": ("opportunities", "title"),
    "talent_id": ("talents", "name"),
}


class ToolError(Exception):
    """A mistake in the LLM's request. The message goes back to the LLM so it can fix it."""


def columns(conn, table):
    """The column names of a table, read from the database itself."""
    return [row["name"] for row in conn.execute(f"PRAGMA table_info({table})")]


def check_table(table, allowed):
    if table not in allowed:
        raise ToolError(f"Unknown table {table!r}. Choose one of: {', '.join(sorted(allowed))}")


def clean(row):
    """Turn a database row into a dict, dropping empty values and account_id."""
    return {key: value for key, value in dict(row).items() if value is not None and key != "account_id"}

# ---------------------------------------------------------------------------
# 1. search
# ---------------------------------------------------------------------------
def search(conn, table, text=None, filters=None, limit=25):
    """Find rows in one table.
    text:    words to look for in every text column (case doesn't matter).
    filters: exact values for some columns, e.g. {"type": "brand"}.
    Each row also gets the NAMES behind its foreign keys (organization, project...).
    """
    check_table(table, TABLES)
    cols = columns(conn, table)
    filters = filters or {}

    # SELECT part: every column, plus one readable name per foreign key.
    select = ["t.*"]
    for col in cols:
        if col in LINKS:
            other, label = LINKS[col]
            select.append(f"(SELECT {label} FROM {other} WHERE id = t.{col}) AS {col[:-3]}")
    if table == "organizations":
        # Last time we were in touch, directly or through one of its opportunities.
        select.append(
            "(SELECT MAX(i.date) FROM interactions i WHERE i.organization_id = t.id "
            "OR i.opportunity_id IN (SELECT id FROM opportunities WHERE organization_id = t.id)"
            ") AS last_interaction_date"
        )
        # Already in touch = an exchange on record, or an opportunity past the idea stage.
        # Computed here so the LLM doesn't have to work it out (it got it wrong for Meta).
        select.append(
            "CASE WHEN EXISTS (SELECT 1 FROM interactions i WHERE i.organization_id = t.id) "
            "OR EXISTS (SELECT 1 FROM opportunities o WHERE o.organization_id = t.id AND o.stage != 'idea') "
            "THEN 'already in touch' ELSE 'prospect, never contacted' END AS relationship"
        )

    # WHERE part: always this account, then the text and the filters.
    where, params = ["t.account_id = ?"], [ACCOUNT_ID]
    if text:
        text_cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})") if r["type"] == "TEXT"]
        where.append("(" + " OR ".join(f"t.{c} LIKE unaccent(?)" for c in text_cols) + ")")
        params += [f"%{text}%"] * len(text_cols)
    for col, value in filters.items():
        if col not in cols:
            raise ToolError(f"Table {table} has no column {col!r}. Columns: {', '.join(cols)}")
        where.append(f"unaccent(t.{col}) = unaccent(?)")
        params.append(value)

    sql = (f"SELECT {', '.join(select)} FROM {table} t "
           f"WHERE {' AND '.join(where)} LIMIT ?")
    rows = [clean(r) for r in conn.execute(sql, params + [int(limit)])]
    if table == "organizations":
        for row in rows:
            row.setdefault("last_interaction_date", "no exchange recorded")
    return {"count": len(rows), "rows": rows}

# ---------------------------------------------------------------------------
# 2. get_related
# ---------------------------------------------------------------------------
# For each table: the linked records to fetch, as {label: SQL}. "?" is the record's id.
RELATED = {
    "projects": {
        "talents": "SELECT t.id, t.name, t.discipline, tp.role FROM talent_projects tp "
                   "JOIN talents t ON t.id = tp.talent_id WHERE tp.project_id = ?",
        "organizations": "SELECT o.id, o.name, o.type, po.role FROM project_organizations po "
                         "JOIN organizations o ON o.id = po.organization_id WHERE po.project_id = ?",
        "opportunities": "SELECT id, title, stage, value, currency FROM opportunities WHERE project_id = ?",
    },
    "talents": {
        "projects": "SELECT p.id, p.name, p.city, p.country, p.start_date, tp.role FROM talent_projects tp "
                    "JOIN projects p ON p.id = tp.project_id WHERE tp.talent_id = ?",
        "social_profiles": "SELECT platform, handle, followers FROM social_profiles WHERE talent_id = ?",
    },
    "organizations": {
        "contacts": "SELECT id, name, role, email FROM contacts WHERE organization_id = ?",
        "opportunities": "SELECT id, title, stage, value, currency, next_action, next_action_date "
                         "FROM opportunities WHERE organization_id = ?",
        "interactions": "SELECT id, date, channel, summary FROM interactions WHERE organization_id = ? "
                        "ORDER BY date DESC",
        "projects": "SELECT p.id, p.name, p.city, p.country, po.role FROM project_organizations po "
                    "JOIN projects p ON p.id = po.project_id WHERE po.organization_id = ?",
    },
    "contacts": {
        "opportunities": "SELECT id, title, stage, value, currency FROM opportunities WHERE contact_id = ?",
        "interactions": "SELECT id, date, channel, summary FROM interactions WHERE contact_id = ? "
                        "ORDER BY date DESC",
    },
    "opportunities": {
        "interactions": "SELECT id, date, channel, summary, follow_up_date FROM interactions "
                        "WHERE opportunity_id = ? ORDER BY date DESC",
        "deliverables": "SELECT id, platform, format, quantity, due_date, production_stage "
                        "FROM deliverables WHERE opportunity_id = ?",
    },
}


def get_related(conn, table, record_id):
    """One record, plus everything linked to it (talents of a project, projects of a talent...)."""
    check_table(table, RELATED)
    found = search(conn, table, filters={"id": record_id}, limit=1)["rows"]
    if not found:
        raise ToolError(f"No {table} row with id {record_id}. Use search first to find the id.")
    result = {"record": found[0]}
    for label, sql in RELATED[table].items():
        result[label] = [clean(r) for r in conn.execute(sql, (record_id,))]
    return result

# ---------------------------------------------------------------------------
# 3. add_record (prepare) and commit_record (write, after the user said yes)
# ---------------------------------------------------------------------------
def find_id(conn, table, label, value):
    """Name -> (id, exact name), forgiving about upper/lower case. Errors list close matches."""
    rows = conn.execute(
        f"SELECT id, {label} AS label FROM {table} WHERE {label} = ? COLLATE NOCASE AND account_id = ?",
        (value, ACCOUNT_ID)).fetchall()
    if len(rows) == 1:
        return rows[0]["id"], rows[0]["label"]
    close = [r[label] for r in conn.execute(
        f"SELECT {label} FROM {table} WHERE {label} LIKE ? AND account_id = ? LIMIT 5",
        (f"%{value}%", ACCOUNT_ID))]
    problem = "Several" if rows else "No"
    hint = (f" Did you mean: {', '.join(close)}?" if close else
            f" If it is new, propose it first with add_record on {table} "
            f"(it needs: {', '.join(REQUIRED.get(table, [label]))}), then this row.")
    raise ToolError(f"{problem} {table} called {value!r}.{hint}")


# What the user must have said before a row can be proposed. The database has defaults for some of
# these (deal_type = paid, stage = idea), so without this list the model could skip the question
# and the default would be saved silently. A missing field goes back to the model as an error,
# so it has to ask.
REQUIRED = {
    "opportunities": ["title", "organization", "deal_type", "stage"],
    "organizations": ["name", "type", "sector"],
    "projects": ["name", "country", "start_date"],
    "interactions": ["date", "channel", "summary"],
    "contacts": ["name"],
}


# Extra fields an opportunity can carry: the pitch, saved as an interaction on commit.
PITCH_FIELDS = ("pitch_date", "pitch_channel", "pitch_summary")
CHANNELS = ("email", "instagram_dm", "call", "meeting", "event", "whatsapp", "other")


def add_record(conn, table, fields):
    """Check a new row WITHOUT saving it. Returns what would be saved.
    Linked records can be given by name: {"organization": "Bose"} becomes organization_id.
    """
    check_table(table, WRITABLE)
    fields = dict(fields)
    pitch = {k: fields.pop(k) for k in PITCH_FIELDS if k in fields}
    if table != "opportunities" and pitch:
        raise ToolError(f"{', '.join(pitch)} only exist on opportunities.")
    cols = columns(conn, table)
    values, display = {}, {}
    for key, value in fields.items():
        if f"{key}_id" in LINKS:  # a name, e.g. "project": "Florence Wedding"
            other, label = LINKS[f"{key}_id"]
            values[f"{key}_id"], display[key] = find_id(conn, other, label, value)
        elif key in ("id", "account_id"):
            raise ToolError(f"Don't set {key}: the database fills it in.")
        elif key in cols:
            values[key] = value
            display[key] = value
        else:
            raise ToolError(f"Table {table} has no column {key!r}. Columns: {', '.join(cols)}")
    missing = [f for f in REQUIRED.get(table, []) if fields.get(f) in (None, "")]
    if table == "opportunities" and fields.get("stage") in ("pitched", "in_discussion", "won", "lost"):
        # Past the idea stage, a pitch was sent: when and how are part of the record.
        missing += [f for f in ("pitch_date", "pitch_channel") if pitch.get(f) in (None, "")]
        if pitch.get("pitch_channel") and pitch["pitch_channel"] not in CHANNELS:
            raise ToolError(f"pitch_channel must be one of: {', '.join(CHANNELS)}.")
        display.update({k: v for k, v in pitch.items() if v})
    if missing:
        raise ToolError(f"Missing for {table}: {', '.join(missing)}. Ask the user for them in one "
                        "short French question. Never fill them in yourself.")
    values["account_id"] = ACCOUNT_ID

    # Dry run: insert, let SQLite check every rule (NOT NULL, CHECK, foreign keys), then undo.
    try:
        insert(conn, table, values)
    except sqlite3.Error as e:
        raise ToolError(f"The database refused this row: {e}")
    finally:
        conn.rollback()
    record = {"table": table, "values": values, "display": display}
    if pitch.get("pitch_date"):
        record["pitch"] = pitch
    return record


def insert(conn, table, values):
    names = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    cur = conn.execute(f"INSERT INTO {table} ({names}) VALUES ({marks})", list(values.values()))
    return cur.lastrowid


def commit_record(conn, pending):
    """The user said yes: save the row for real. Returns the new id."""
    with conn:  # one transaction: the opportunity and its pitch are saved together, or neither
        new_id = insert(conn, pending["table"], pending["values"])
        pitch = pending.get("pitch")
        if pitch:
            insert(conn, "interactions", {
                "account_id": ACCOUNT_ID,
                "organization_id": pending["values"]["organization_id"],
                "opportunity_id": new_id,
                "date": pitch["pitch_date"],
                "channel": pitch["pitch_channel"],
                "summary": pitch.get("pitch_summary") or f"Pitch : {pending['values']['title']}",
            })
        return new_id

# ---------------------------------------------------------------------------
# What the LLM is told about the tools (JSON Schema). llm.py adapts this
# neutral format to each provider.
# ---------------------------------------------------------------------------
TOOL_SPECS = [
    {
        "name": "search",
        "description": (
            "Search one table of the agency's database. Returns matching rows with the names "
            "of linked records. Organizations also get last_interaction_date (the last time we "
            "were in touch). The data is stored in English (e.g. country 'Italy', type 'brand')."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "table": {"type": "string", "enum": sorted(TABLES)},
                "text": {"type": "string", "description": "Words to look for in any text column."},
                "filters": {
                    "type": "object",
                    "description": "Exact column values, e.g. {\"type\": \"brand\"} or {\"country\": \"Italy\"}.",
                },
            },
            "required": ["table"],
        },
    },
    {
        "name": "get_related",
        "description": (
            "Get one record by id and everything linked to it: the talents and organizations "
            "of a project, the projects of a talent, the opportunities and interactions of an "
            "organization, etc. Use search first to find the id."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "table": {"type": "string", "enum": sorted(RELATED)},
                "record_id": {"type": "integer"},
            },
            "required": ["table", "record_id"],
        },
    },
    {
        "name": "add_record",
        "description": (
            "Prepare a new row (an opportunity, an interaction, a contact...). Nothing is saved "
            "until the user clicks Confirm, so call this as soon as you have the fields. Give "
            "linked records by exact name: organization, contact, project, opportunity (its "
            "title), talent. Dates are YYYY-MM-DD. Opportunity stage: idea, pitched, "
            "in_discussion, won, lost. deal_type: paid, gifted, affiliate, hybrid. "
            "A follow-up on an opportunity goes in next_action and next_action_date. "
            "If the stage is past idea, the opportunity also takes pitch_date (YYYY-MM-DD), "
            "pitch_channel (email, instagram_dm, call, meeting, event, whatsapp, other) and an "
            "optional pitch_summary: when and how the pitch was sent. It is saved as an "
            "interaction. "
            "Organization type: brand, agency, client, venue, vendor, platform; its field "
            "sector holds the category (beauty, travel, lifestyle, home...)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "table": {"type": "string", "enum": sorted(WRITABLE)},
                "fields": {"type": "object", "description": "Column names and values for the new row."},
            },
            "required": ["table", "fields"],
        },
    },
]