"""Release contract for the Examenverwerker 0.20 candidate."""
from examenverwerker import __version__


def test_candidate_version_is_0200():
    assert __version__ == "0.20.0"
