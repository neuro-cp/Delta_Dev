import pytest

from regions.assembly_differentiation.seed import get_seed_hex, get_seed_int


def test_ohana_seed_fingerprint_is_preserved():
    assert get_seed_hex() == "125162f1126f"
    assert get_seed_int(32) == 307323633
    assert get_seed_int(64) == 1319944953332182253


def test_ohana_seed_rejects_unsupported_widths():
    with pytest.raises(ValueError):
        get_seed_int(16)
