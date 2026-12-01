# ALP-ttbar Toy MC v3.2 — Post-Registration Results

**λ_pos Robustness Under Toy Pile-Up**

DOI: [10.5281/zenodo.24694717](https://doi.org/10.5281/zenodo.24694717)
Pre-registration: [10.5281/zenodo.24650330](https://doi.org/10.5281/zenodo.24650330)
Predecessor: [10.5281/zenodo.24627125](https://doi.org/10.5281/zenodo.24627125) (v3.1 post-registration)
Date: 2026-12-01
Author: W. S. Paik (Independent Researcher, Auckland, New Zealand)

## Summary

v3.2 tested whether full-tag trimming degrades faster than λ_pos-only trimming under a
preregistered toy pile-up overlay that inflates σ_z, re-smears the measured vertex position
and perturbs the vertex-fit score Δχ²_3D (μ_PU ∈ {0, 50, 100, 200}, strength s ∈ {0.5, 1, 2}, 50 seeds).

**Overall verdict: NOT SUPPORTED.** The central Core prediction P3 was refuted in the
opposite direction: at μ_PU = 200 the full tag degraded by 0.09% (D_full = 1.0009) and
λ_pos-only by 2.15% (D_pos = 1.0215); D_full − D_pos = −0.0206 (seed SD 0.0013),
negative in all 50 seeds.

| ID | Tier | Criterion | Observed | Status |
|----|------|-----------|----------|--------|
| G1 | Gate | per-seed exact closure with v3.1 at the archived precision (UL to 6 d.p., R_UL to 4 d.p.) | 50/50 exact; mean R_UL(0) = 1.0374 | PASS |
| P1 | Core | D_full(200) > 1 | 1.0009 ± 0.0010 | CONFIRMED |
| P2 | Core | D_pos(200) > 1 | 1.0215 ± 0.0008 | CONFIRMED |
| P3 | Core | D_full(200) − D_pos(200) > 0.01 | −0.0206 ± 0.0013 | REFUTED |
| P4 | Secondary | R_UL non-increasing in μ_PU | 1.0374 → 1.0375 → 1.0493 → 1.0587 | REFUTED |
| P5 | Secondary | P3 criterion at s = 0.5 and s = 2 | −0.0115; −0.0253 | REFUTED |
| P6 | Diagnostic | overlap(200) < 10% | 5.86% | CONFIRMED |
| P7 | Diagnostic | Δχ²_z ratio(200) > 2.0 | 2.645 | CONFIRMED |
| P8 | Diagnostic | R_UL(200, s = 2) < 1 | 1.0634 | REFUTED |

Seed SDs for all aggregate quantities are in `v32_prereg_results.json` (`aggregate`, keys ending in `_sd`).

Exploratory (not pre-registered): both tags were optimised with the same threshold × mass-window
scan. At every optimum the background was below the UL-formula floor (λ_pos-only B = 0 everywhere;
full tag B ≤ 2.2 in 13 seeds at x = 1, below B = 2.25), so the UL proxy was 3/S and the differences
are differences in retained weighted signal. The full-tag threshold moved 25 → 16 → 12 and its
signal stayed almost constant; the λ_pos-only optimum stayed at t = 0 on the registered grid and its
signal fell. The median Δχ²_3D of conversions fell (4.92 → 3.91 → 3.27). Because the frozen
simulator builds Δχ²_3D from the true vertex position normalised by σ_z, this is a plausible
contributing reason for the full tag's robustness, not an established cause of the P3 difference.

Future directions (§8): new v3.2 directions (§8.1), led by computing the fit term from
measured quantities, and all v3.1 future directions (§7.1–§7.12) reproduced unchanged (§8.2),
with "Update after v3.2" notes. Directions that assumed λ_pos-only robustness under strong
pile-up (§7.8, §7.10(ii), high-pile-up parts of §7.12) are revised; directions v3.2 did not test
(methodological §7.1–§7.3/§7.6, LHCb VELO §7.7/§7.11, FCC-ee §7.9) are retained. LHCb Upgrade I and
II provide benchmarks for future detector-specific tests; the v3.2 overlay has no calibration to
either operating regime. At the weakest overlay the two methods degraded by nearly the same amount,
but the λ_pos-only UL proxy stayed 3.74–3.75% above the full tag's, as in v3.1.
LHCb parameters used (CERN-LHCC-2024-010, arXiv:2611.35278, arXiv:2504.03088, arXiv:2503.23087):
scenarios Baseline (1.5×10^34, ~182 MCHF), Middle and Low (1.0×10^34, ~156 / ~125 MCHF); levelled
pile-up 42 at 1.5×10^34 and 28 at 1.0×10^34 (Scoping Document Table 3), ~30 at 1×10^34 (2026 status
report); LS4 2034–2035, physics from 2036; Upgrade II VELO closest element 7.2 mm (5.2 mm today),
cylindrical RF shield ≤75 µm at r = 3.5 mm, modules 0.8% X0 (Low: 1.6% X0, 150 µm corrugated
shield); hit time-resolution target 50 ps, track time-stamp target ~20 ps, example selection window
~30 ps; VELO TDR expected Q1 2027. A timing-aware pile-up overlay is added as a new direction.

Design issue found after the run: the overlay depends only on s·μ_PU, so configurations
with equal s·μ_PU are identical and the strength scan was not independent of the μ_PU scan.

## Integrity

- Run from the published pre-registration package unchanged (ZIP MD5 9f854698180c575e083cdc4694f3ffed,
  matching Zenodo); frozen-module MD5 check passed; f = 0.25, B = 3.8 T.
- No deviations from the pre-registration.
- Reproducibility: the full registered run was repeated from the archived ZIP after a
  workspace reset; per-seed values, scorecard and verdict were identical.

## Contents

```
├── ALP-ttbar_Toy-MC_v3.2_Post-Registration_Lambda-pos-Robustness-Under-Toy-Pile-Up_Results_2026-12-01.pdf
├── README.md
├── generate_v32_postreg.py             (post-registration PDF generator; reads the JSON)
├── v31_future_directions.json          (v3.1 §7 future-directions text, reproduced in §8.2)
├── v32_prereg_results.json             (full registered-run output)
├── v32_prereg_per_seed.csv             (per-seed, per-configuration values)
├── v32_prereg_prediction_scorecard.csv (gate, 8 predictions, overall verdict)
├── run_v32_prereg.py                   (registered runner, unchanged from pre-registration)
├── pileup_v32.py                       (toy pile-up overlay, unchanged)
├── generate_v32_prereg.py              (pre-registration PDF generator, unchanged)
├── v31_reference_inv_a_per_seed.csv    (v3.1 per-seed reference for G1)
└── frozen/                             (MD5-verified, unchanged since v3.0)
    ├── endcap_sim.py                   (MD5: 7daa81b2723a1c13df68ee69b428c2d0)
    ├── mtag_v24.py                     (MD5: 39451a2189d71ec4a9d5990eacb54c6e)
    └── mtag_v22.py                     (MD5: a687701efe4476a999e27b32341c8c39)
```

## Reproducing

```bash
pip install numpy scipy reportlab matplotlib
python run_v32_prereg.py          # registered run (~5 min on 2 cores)
python generate_v32_postreg.py    # rebuild this report from the JSON
```

PDF generation requires the DejaVu Sans fonts.

## PDF SHA-256

Regenerating the PDF locally may give a different hash (embedded timestamps, font paths).

```
e8a63775e6f6cec6068a6e4acc7d9a00b01108649aef3aa7fd2d777f79658bfb
```
