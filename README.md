# THz Metasurface Modulator Analysis

[![tests](https://github.com/Shadi-Mirmohammadi/thz-metasurface-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/Shadi-Mirmohammadi/thz-metasurface-analysis/actions/workflows/tests.yml)

Python code that computes the modulation depth of a terahertz absorber from an HFSS reflection sweep. The absorber is an array of gold H-shaped resonators on Fe-doped β-Ga₂O₃ with a gold ground plane. It is designed to be switched by light, which raises the conductivity σ of the crystal (Jiang et al., *Photonics* 9, 233, 2022).

![Simulated absorption against frequency for six substrate conductivities](absorption_vs_conductivity.png)

Each curve is one substrate conductivity (figure from the IRMMW-THz 2026 poster). In the dark the surface absorbs 95.8% of the power at 300.4 GHz. Raising σ to 25 S/m flattens the resonance without shifting it, and the surface absorbs 17.0% and reflects the rest. All device numbers in this repository are HFSS simulation results.

## Results

| At 300.4 GHz | Dark (0 S/m) | 25 S/m | Modulation depth |
|---|---|---|---|
| Reflection amplitude \|S11\| | 0.205 | 0.911 | 77.5% |
| Reflected power \|S11\|² | 4.2% | 83.0% | 95.0% |
| Absorbed power 1 − \|S11\|² | 95.8% | 17.0% | 82.2% |

The depths are computed from unrounded values. From 15 to 30 S/m the absorption stays between 16.8% and 17.6%.

The sweep has 13 conductivity states from 0 to 30 S/m. `MD_vs_sigma.png` shows the modulation depth of |S11| for all of them.

## Run it

```
git clone https://github.com/Shadi-Mirmohammadi/thz-metasurface-analysis
cd thz-metasurface-analysis
pip install -r requirements.txt
python modulation.py synthetic_reflection.csv
```

The HFSS export is not included. `synthetic_reflection.csv` is a synthetic sweep in the same format. The command prints this table and saves a figure:

```
synthetic_reflection.csv: resonance at 500.0 GHz in the dark state
         S11  absorption  MD_amplitude  MD_power  MD_absorption
sigma
0      0.500       0.750         0.000     0.000          0.000
1      0.550       0.697         9.173    17.505          7.073
2      0.592       0.650        15.503    28.602         13.353
5      0.680       0.538        26.454    45.909         28.292
10     0.765       0.415        34.601    57.230         44.602
20     0.846       0.284        40.899    65.071         62.097
50     0.924       0.145        45.913    70.746         80.612
```

An HFSS export needs three columns in this order: σ in S/m (including σ = 0), frequency in GHz, and |S11| as a magnitude.

## How the numbers are computed

1. The resonance is the frequency with the lowest |S11| in the dark state. Frequencies are used as exported (0.4 GHz step), without interpolation. The dark resonance is about 1.2 GHz wide, so its lowest point falls between two exported frequencies. The dark |S11| of 0.205 is therefore an upper limit, and the depths at 25 S/m are lower limits.
2. The ground plane blocks transmission, so the absorption is 1 − |S11|².
3. The modulation depth of a quantity x is |x − x_dark| / max(x, x_dark). The sign of the change is dropped. At 0.01 S/m |S11| is slightly lower than in the dark (0.185 against 0.205), which appears as a depth of 10% in `MD_vs_sigma.png`.

## Limits of the model

- The light is not simulated. σ is an input of the HFSS model, and it is the same everywhere in the crystal.
- The crystal has no loss of its own in the model, so in the dark only the gold absorbs. The resonance is sensitive to small conductivities: at 1 S/m the absorption is 67.5%.
- The crystal is described by one permittivity. Real β-Ga₂O₃ has a different one along each crystal axis.

## Synthetic sweep and tests

`synthetic_reflection.py` writes the synthetic file from a one-port resonator model (temporal coupled-mode theory):

```
S11(f) = 1 - 2 gamma_r / (gamma_r + gamma_a + i (f - f0))
```

The resonator radiates back at the rate `gamma_r` and absorbs at the rate `gamma_a`. A substrate conductivity adds `sigma / (4 pi eps_0 eps_r)` to `gamma_a`, so the dip gets broader and shallower. The parameters are round numbers (`f0` = 500 GHz, `eps_r` = 10) that do not describe the device.

`pytest` checks the code against closed-form results of this model (equal rates give zero reflection, no absorption gives full reflection) and checks that the three published depths follow from the two published absorption values.

## Files

- `modulation.py`: the calculation and the command line
- `metasurface_md_analysis.ipynb`: the same calculation on the HFSS export, with the saved outputs. It imports `modulation.py`, so in Google Colab both files have to be uploaded
- `synthetic_reflection.py`, `synthetic_reflection.csv`: the synthetic sweep
- `test_modulation.py`: the tests

## Paper

*Optically Tunable Terahertz Metasurface Absorber Based on Fe-Doped β-Ga₂O₃*, IRMMW-THz 2026, Salt Lake City, October 2026. [Project page](https://shadi-mirmohammadi.github.io/projects/thz-metasurface/)
