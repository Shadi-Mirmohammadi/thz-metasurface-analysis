"""Modulation depth of a reflective terahertz absorber from an HFSS conductivity sweep.

Usage:
    python modulation.py synthetic_reflection.csv
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def load_sweep(csv_file):
    """Read an HFSS reflection export: conductivity (S/m), frequency (GHz), |S11|."""
    data = pd.read_csv(csv_file)
    if data.shape[1] != 3:
        raise ValueError(f"expected three columns (conductivity, frequency, |S11|), the file has {data.shape[1]}")
    frequency_header = data.columns[1]
    data.columns = ["sigma", "freq", "S11"]
    if not (data["sigma"] == 0).any():
        raise ValueError("the first column must be the conductivity and include sigma = 0")
    if "GHz" not in frequency_header:
        raise ValueError(f'the frequency must be in GHz, the header says "{frequency_header}"')
    if data["S11"].min() < 0 or data["S11"].max() > 1.01:
        raise ValueError("|S11| must lie between 0 and 1: export mag(S) from HFSS, not dB(S)")
    return data


def find_resonance(data):
    """Frequency of the lowest |S11| in the dark state (sigma = 0)."""
    dark = data[data["sigma"] == 0]
    return dark.loc[dark["S11"].idxmin(), "freq"]


def absorption(s11):
    """Absorbed fraction of the incident power. The ground plane blocks transmission."""
    return 1 - s11**2


def modulation_depth(value, dark):
    """Change from the dark state divided by the larger of the two values, in percent.

    The sign is dropped, so a small decrease and a small increase look the same.
    """
    return 100 * np.abs(value - dark) / np.maximum(value, dark)


def modulation_table(data):
    """|S11|, absorption and the three modulation depths at the dark-state resonance."""
    resonance = find_resonance(data)
    at_resonance = data[data["freq"] == resonance]
    s11 = at_resonance.set_index("sigma")["S11"].sort_index()
    missing = sorted(set(data["sigma"]) - set(s11.index))
    if missing:
        raise ValueError(f"no point at {resonance:g} GHz for sigma = {missing}, "
                         "export every state with the same frequencies")
    absorbed = absorption(s11)
    return pd.DataFrame({
        "S11": s11,
        "absorption": absorbed,
        "MD_amplitude": modulation_depth(s11, s11.loc[0]),
        "MD_power": modulation_depth(s11**2, s11.loc[0]**2),
        "MD_absorption": modulation_depth(absorbed, absorbed.loc[0]),
    })


def plot_sweep(data, table, title):
    """Absorption spectra next to the three modulation depths."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))

    colors = plt.cm.viridis(np.linspace(0, 0.9, len(table)))
    for sigma, color in zip(table.index, colors):
        state = data[data["sigma"] == sigma]
        ax1.plot(state["freq"], 100 * absorption(state["S11"]), color=color, label=f"{sigma:g}")
    ax1.set_xlabel("Frequency (GHz)")
    ax1.set_ylabel("Absorption (%)")
    ax1.set_ylim(0, 100)
    ax1.legend(title="σ (S/m)", ncols=2)

    ax2.plot(table.index, table["MD_amplitude"], "o-", color="#257de0", label="reflection amplitude")
    ax2.plot(table.index, table["MD_power"], "s-", color="#f47230", label="reflected power")
    ax2.plot(table.index, table["MD_absorption"], "^-", color="#00b894", label="absorption")
    ax2.set_xlabel("Substrate conductivity σ (S/m)")
    ax2.set_ylabel("Modulation depth (%)")
    ax2.set_ylim(0, 100)
    ax2.legend(loc="lower right")

    fig.suptitle(title)
    fig.tight_layout()
    return fig


def main():
    parser = argparse.ArgumentParser(description="Modulation depth from an HFSS reflection sweep")
    parser.add_argument("csv_file", help="columns: sigma (S/m), frequency (GHz), |S11|")
    parser.add_argument("--output", help="figure file (default: <csv name>_modulation.png)")
    args = parser.parse_args()

    try:
        data = load_sweep(args.csv_file)
        table = modulation_table(data)
    except ValueError as error:
        parser.error(str(error))
    print(f"{args.csv_file}: resonance at {find_resonance(data):.1f} GHz in the dark state")
    print(table.round(3).to_string())

    name = Path(args.csv_file).stem
    output = args.output or f"{name}_modulation.png"
    plot_sweep(data, table, title=name.replace("_", " ")).savefig(output, dpi=150)
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
