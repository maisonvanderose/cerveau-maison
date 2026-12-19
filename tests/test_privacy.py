from contextlib import closing

from cerveau.db import connect
from cerveau.privacy import Pseudonymizer


def make(db_path):
    with closing(connect(db_path)) as conn:
        return Pseudonymizer(conn)


def test_mask_and_unmask(db_path):
    p = make(db_path)
    masked = p.mask("Marc Delorme a dansé à Florence.")
    assert "Marc" not in masked
    assert p.unmask(masked) == "Marc Delorme a dansé à Florence."


def test_any_case_is_masked(db_path):
    assert "marc" not in make(db_path).mask("marc delorme").lower()


def test_same_person_same_token(db_path):
    p = make(db_path)
    assert p.mask("Marc Delorme") == p.mask("MARC DELORME")


def test_unknown_tokens_stay(db_path):
    assert make(db_path).unmask("TALENT_999") == "TALENT_999"