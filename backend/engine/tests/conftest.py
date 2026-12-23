from pathlib import Path

import pytest

from skin_engine.snapshot import Snapshot

SEED = Path(__file__).resolve().parents[2] / "seed" / "skincare_seed_v1.json"


@pytest.fixture(scope="session")
def snapshot():
    return Snapshot.from_file(SEED)


@pytest.fixture(scope="session")
def cases(snapshot):
    """The seed's test cases, keyed by their letter (A, B, C, D, E)."""
    return {case["name"][0]: case for case in snapshot.data["test_cases"]}
