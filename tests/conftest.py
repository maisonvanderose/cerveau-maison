"""
Shared test setup: a fresh database, seeded from the CSVs, in a temporary folder.
The real database in data/private/ is never touched.
"""

import pytest

from cerveau import seed
from cerveau.db import create_database


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test.db"
    create_database(path)
    seed.main(path)
    return path