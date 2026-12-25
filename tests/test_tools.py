from contextlib import closing

import pytest

from cerveau.db import connect
from cerveau.tools import ToolError, add_record, commit_record, get_related, search


def test_brands_show_last_contact(db_path):
    with closing(connect(db_path)) as conn:
        rows = search(conn, "organizations", filters={"type": "brand"})["rows"]
    assert {r["name"] for r in rows} >= {"Bose", "Lofree", "Maison Cosy"}
    assert all("last_interaction_date" in r for r in rows)
    assert all(r["relationship"] in ("already in touch", "prospect, never contacted") for r in rows)


def test_talents_who_worked_in_italy(db_path):
    with closing(connect(db_path)) as conn:
        project = search(conn, "projects", filters={"country": "italy"})["rows"][0]
        related = get_related(conn, "projects", project["id"])
    assert "Marc Delorme" in [t["name"] for t in related["talents"]]


def test_add_record_does_not_save_until_commit(db_path):
    with closing(connect(db_path)) as conn:
        before = conn.execute("SELECT COUNT(*) FROM opportunities").fetchone()[0]
        pending = add_record(conn, "opportunities",
                             {"title": "Test", "organization": "bose", "project": "Florence Wedding",
                              "deal_type": "paid", "stage": "idea"})
        assert conn.execute("SELECT COUNT(*) FROM opportunities").fetchone()[0] == before
        assert pending["display"]["organization"] == "Bose"  # exact name, not what was typed
        commit_record(conn, pending)
        assert conn.execute("SELECT COUNT(*) FROM opportunities").fetchone()[0] == before + 1


@pytest.mark.parametrize("fields, message", [
    ({"title": "x", "organization": "Boze"}, "No organizations called"),
    ({"title": "x", "organization": "Bose", "deal_type": "paid", "stage": "maybe"}, "CHECK constraint"),
    ({"title": "x", "organization": "Bose"}, "Missing for opportunities: deal_type, stage"),
    ({"name": "Nuxe", "type": "brand"}, "Missing for organizations: sector"),
    ({"titel": "x", "organization": "Bose"}, "no column"),
])
def test_add_record_explains_mistakes(db_path, fields, message):
    table = "organizations" if "name" in fields else "opportunities"
    with closing(connect(db_path)) as conn:
        with pytest.raises(ToolError, match=message):
            add_record(conn, table, fields)


def test_unknown_table_is_refused(db_path):
    with closing(connect(db_path)) as conn:
        with pytest.raises(ToolError):
            search(conn, "accounts")


def test_search_ignores_accents_and_case(db_path):
    with closing(connect(db_path)) as conn:
        assert search(conn, "projects", text="FLÖRENCE")["count"] == 1
        assert search(conn, "projects", filters={"country": "ítaly"})["count"] == 1

def test_a_pitched_opportunity_needs_its_pitch(db_path):
    fields = {"title": "x", "organization": "Bose", "deal_type": "paid", "stage": "pitched"}
    with closing(connect(db_path)) as conn:
        with pytest.raises(ToolError, match="pitch_date, pitch_channel"):
            add_record(conn, "opportunities", fields)


def test_the_pitch_is_saved_as_an_interaction(db_path):
    fields = {"title": "Pitch test", "organization": "Bose", "deal_type": "paid", "stage": "pitched",
              "pitch_date": "2026-12-01", "pitch_channel": "email"}
    with closing(connect(db_path)) as conn:
        new_id = commit_record(conn, add_record(conn, "opportunities", fields))
        row = conn.execute("SELECT date, channel FROM interactions WHERE opportunity_id = ?",
                           (new_id,)).fetchone()
        assert tuple(row) == ("2026-12-01", "email")


def test_a_new_organization_is_explained(db_path):
    with closing(connect(db_path)) as conn:
        with pytest.raises(ToolError, match="propose it first"):
            add_record(conn, "opportunities", {"title": "x", "organization": "Zzzz",
                                               "deal_type": "paid", "stage": "idea"})
