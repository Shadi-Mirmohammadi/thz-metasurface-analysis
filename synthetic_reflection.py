"""Write synthetic_reflection.csv, a made-up conductivity sweep for trying the analysis.

Model: one resonator in front of a mirror, seen through one port (temporal coupled-mode
theory). The resonator loses energy at two rates, by radiating back into the port (gamma_r)
and by absorption (gamma_a), both given as half widths in GHz:

    S11(f) = 1 - 2 gamma_r / (gamma_r + gamma_a + i (f - f0))

A conducting substrate adds to gamma_a. The values are round numbers and do not describe
the device in the paper.
"""

import numpy as np
import pandas as pd

CSV_FILE = "synthetic_reflection.csv"
HFSS_COLUMNS = ["$sigma []", "Freq [GHz]", "mag(S(FloquetPort1:1,FloquetPort1:1)) []"]

F0 = 500.0          # resonance frequency, GHz
GAMMA_R = 2.0       # radiation, GHz
GAMMA_DARK = 6.0    # absorption without substrate conductivity, GHz
EPS_R = 10.0        # relative permittivity of the substrate
SIGMAS = [0, 1, 2, 5, 10, 20, 50]    # substrate conductivity, S/m

EPS_0 = 8.854e-12   # F/m


def reflection(f, gamma_r, gamma_a, f0=F0):
    """Complex S11 of the resonator; f and the rates in GHz."""
    return 1 - 2 * gamma_r / (gamma_r + gamma_a + 1j * (f - f0))


def substrate_loss(sigma, eps_r=EPS_R):
    """Absorption rate in GHz that a conductivity in S/m adds.

    A field inside a conducting dielectric decays at sigma / (2 eps_0 eps_r) per second.
    Dividing by 2 pi turns this into a half width in Hz.
    """
    return sigma / (4 * np.pi * EPS_0 * eps_r) / 1e9


def synthetic_sweep():
    """Table with the three columns of the HFSS export, one block per conductivity."""
    freq = np.arange(400, 601, 1.0)
    blocks = []
    for sigma in SIGMAS:
        s11 = abs(reflection(freq, GAMMA_R, GAMMA_DARK + substrate_loss(sigma)))
        blocks.append(pd.DataFrame({"sigma": sigma, "freq": freq, "S11": s11.round(6)}))
    sweep = pd.concat(blocks, ignore_index=True)
    sweep.columns = HFSS_COLUMNS
    return sweep


if __name__ == "__main__":
    synthetic_sweep().to_csv(CSV_FILE, index=False)
    print(f"Wrote {CSV_FILE}")
