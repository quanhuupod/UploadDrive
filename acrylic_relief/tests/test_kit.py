"""Physical validation kit: blank sheets never become a 'calibrated' profile."""
import csv
import os

import numpy as np
import pytest

from acrylic_relief.kit import SHEETS, calibrate, write_sheets


def test_blank_sheets_refused(tmp_path):
    write_sheets(str(tmp_path))
    assert sorted(os.listdir(tmp_path)) == sorted(SHEETS)
    with pytest.raises(ValueError):
        calibrate(str(tmp_path))


def test_sheets_never_overwritten(tmp_path):
    write_sheets(str(tmp_path))
    p = tmp_path / "A4_pin_dims.csv"
    p.write_text(p.read_text() + "X1,v,3.6,3.61,8,8,17,17,0.1,up,\n")
    write_sheets(str(tmp_path))
    assert "X1" in p.read_text()


def test_calibrate_arithmetic_on_a_SYNTHETIC_fixture(tmp_path):
    """Synthetic numbers generated here only to check the arithmetic (they
    are NOT measurements and are never written outside tmp_path)."""
    write_sheets(str(tmp_path))
    dev = np.array([0.02, -0.03, 0.05, 0.0, -0.01, 0.04])
    with open(tmp_path / "A4_pin_dims.csv", "a", newline="") as fh:
        w = csv.writer(fh)
        for i, e in enumerate(dev):
            w.writerow([f"S{i}", "fixture", 3.6, 3.6 + e, "", "", "", "", "", "", ""])
    prof, notes = calibrate(str(tmp_path))
    assert prof["pin_d"] == pytest.approx(3 * np.std(dev) + abs(np.mean(dev)))
    assert prof["hole_d"] == 0.10  # untouched -> still the assumed default
    assert "calibrated from 6 measurements" in prof["source"]
