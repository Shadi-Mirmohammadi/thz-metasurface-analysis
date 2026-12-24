"""Checks against closed-form results of the resonator model and the published numbers."""

import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from modulation import absorption, load_sweep, modulation_depth, modulation_table
from synthetic_reflection import (CSV_FILE, EPS_0, F0, GAMMA_DARK, GAMMA_R, HFSS_COLUMNS,
                                  SIGMAS, reflection, substrate_loss, synthetic_sweep)


def test_critical_coupling_gives_zero_reflection():
    # Equal radiation and absorption rates: everything is absorbed at the resonance.
    s11 = abs(reflection(F0, gamma_r=3, gamma_a=3))
    assert s11 == pytest.approx(0, abs=1e-12)
    assert absorption(s11) == pytest.approx(1)


def test_resonator_without_loss_reflects_everything():
    # Energy conservation: no absorption and no transmission leaves |S11| = 1 everywhere.
    f = np.linspace(400, 600, 201)
    assert abs(reflection(f, gamma_r=3, gamma_a=0)) == pytest.approx(1)


def test_substrate_loss_agrees_with_the_loss_tangent():
    # Q = 1 / tan(delta) and Q = f0 / (full width), so the half width is f0 tan(delta) / 2.
    sigma, eps_r = 10, 12
    loss_tangent = sigma / (2 * np.pi * F0 * 1e9 * EPS_0 * eps_r)
    assert substrate_loss(sigma, eps_r) == pytest.approx(F0 * loss_tangent / 2)


def test_table_recovers_the_closed_form_at_resonance():
    # From the CSV file to the table, against the two closed forms at f = f0:
    # |S11| = |gamma_a - gamma_r| / (gamma_a + gamma_r)
    # absorption = 4 gamma_a gamma_r / (gamma_a + gamma_r)^2
    table = modulation_table(load_sweep(CSV_FILE))
    gamma_a = GAMMA_DARK + substrate_loss(np.array(SIGMAS))
    s11 = abs(gamma_a - GAMMA_R) / (gamma_a + GAMMA_R)
    absorbed = 4 * gamma_a * GAMMA_R / (gamma_a + GAMMA_R)**2
    assert table["S11"].to_numpy() == pytest.approx(s11, abs=1e-5)
    assert table["absorption"].to_numpy() == pytest.approx(absorbed, abs=1e-5)
    assert table["MD_amplitude"].to_numpy() == pytest.approx(100 * (1 - s11[0] / s11), abs=1e-2)
    assert table["MD_power"].to_numpy() == pytest.approx(100 * (1 - (s11[0] / s11)**2), abs=1e-2)
    assert table["MD_absorption"].to_numpy() == pytest.approx(100 * (1 - absorbed / absorbed[0]), abs=1e-2)


def test_published_numbers_are_consistent():
    # 95.8% and 17.0% absorption with no transmission fix |S11| in both states, and with it
    # the three published depths. The inputs are rounded, so the depths agree to 0.1.
    dark, pumped = 0.958, 0.170
    s11_dark, s11_pumped = np.sqrt(1 - dark), np.sqrt(1 - pumped)
    assert modulation_depth(s11_pumped, s11_dark) == pytest.approx(77.5, abs=0.1)
    assert modulation_depth(s11_pumped**2, s11_dark**2) == pytest.approx(95.0, abs=0.1)
    assert modulation_depth(pumped, dark) == pytest.approx(82.2, abs=0.1)


def test_synthetic_file_matches_the_script():
    pd.testing.assert_frame_equal(pd.read_csv(CSV_FILE), synthetic_sweep())


@pytest.mark.parametrize("unit", [lambda s11: 20 * np.log10(s11), lambda s11: 100 * s11])
def test_export_in_db_or_percent_is_refused(tmp_path, unit):
    sweep = synthetic_sweep()
    sweep[HFSS_COLUMNS[2]] = unit(sweep[HFSS_COLUMNS[2]])
    sweep.to_csv(tmp_path / "wrong_unit.csv", index=False)
    with pytest.raises(ValueError, match="between 0 and 1"):
        load_sweep(tmp_path / "wrong_unit.csv")


def test_swapped_columns_are_refused(tmp_path):
    sweep = synthetic_sweep()[[HFSS_COLUMNS[1], HFSS_COLUMNS[0], HFSS_COLUMNS[2]]]
    sweep.to_csv(tmp_path / "swapped.csv", index=False)
    with pytest.raises(ValueError, match="first column"):
        load_sweep(tmp_path / "swapped.csv")


def test_state_without_a_point_at_the_resonance_is_refused():
    data = load_sweep(CSV_FILE)
    data.loc[data["sigma"] == 10, "freq"] += 0.5
    with pytest.raises(ValueError, match="no point at 500 GHz for sigma = \\[10\\]"):
        modulation_table(data)


def test_command_line(tmp_path):
    figure = tmp_path / "sweep.png"
    run = subprocess.run([sys.executable, "modulation.py", CSV_FILE, "--output", str(figure)],
                         check=True, capture_output=True, text=True)
    assert f"resonance at {F0:.1f} GHz" in run.stdout
    assert figure.stat().st_size > 0
