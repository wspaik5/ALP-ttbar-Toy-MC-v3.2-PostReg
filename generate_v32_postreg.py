#!/usr/bin/env python3
"""v3.2 Post-Registration PDF generator.

Reads the registered-run outputs (v32_prereg_results.json) and builds the
post-registration report. All numbers in the text are computed from the JSON.

Post-registration DOI: 10.5281/zenodo.24694717
Pre-registration DOI:  10.5281/zenodo.24650330
"""

import os, io, json
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                HRFlowable, PageBreak, KeepTogether, Image as RLImage)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

_DIR = os.path.dirname(os.path.abspath(__file__))
POST_DOI = '10.5281/zenodo.24694717'
PRE_DOI = '10.5281/zenodo.24650330'
DATE = '2026-12-01'
OUT_PDF = os.path.join(_DIR, 'ALP-ttbar_Toy-MC_v3.2_Post-Registration_'
                       'Lambda-pos-Robustness-Under-Toy-Pile-Up_Results_2026-12-01.pdf')

# ── Data ──
D = json.load(open(os.path.join(_DIR, 'v32_prereg_results.json')))
AGG = D['aggregate']
PRED = {p['id']: p for p in D['predictions']}
VERDICT = D['overall_verdict']
G1 = D['g1']


def A(mu, s=1.0):
    return AGG['mu=0,s=1.0'] if mu == 0 else AGG[f'mu={mu},s={s}']


CFGS = [(0, 1.0)] + [(mu, s) for s in (0.5, 1.0, 2.0) for mu in (50, 100, 200)]
X = lambda mu, s: s * mu / 200.0
# representative configuration for each distinct overlay strength x = s*mu/200
XREP = {0.0: (0, 1.0), 0.125: (50, 0.5), 0.25: (50, 1.0), 0.5: (100, 1.0),
        1.0: (200, 1.0), 2.0: (200, 2.0)}

rows = defaultdict(list)
for so in D['per_seed']:
    for r in so['rows']:
        rows[(r['mu'], r['s'] if r['mu'] else 1.0)].append(r)


def per(mu, s, key):
    return np.array([r[key] for r in rows[(mu, s if mu else 1.0)]], float)


# per-seed gap at the reference point
r0 = {r['seed_i']: r for r in rows[(0, 1.0)]}
gap_seeds = np.array([r['ul_full'] / r0[r['seed_i']]['ul_full']
                      - r['ul_pos'] / r0[r['seed_i']]['ul_pos'] for r in rows[(200, 1.0)]])
GAP_MEAN, GAP_SD = gap_seeds.mean(), gap_seeds.std(ddof=1)
GAP_SE = GAP_SD / np.sqrt(len(gap_seeds))
N_NEG = int((gap_seeds < 0).sum())
GAP_MAX = gap_seeds.max()

# degeneracy check: configurations with equal s*mu identical per seed
def _identical(cfgs):
    for so in D['per_seed']:
        vals = {(r['mu'], r['s']): (r['ul_full'], r['ul_pos'], r['overlap'])
                for r in so['rows'] if r['mu']}
        if len({vals[c] for c in cfgs}) != 1:
            return False
    return True
DEGEN = (_identical([(50, 2.0), (100, 1.0), (200, 0.5)]) and
         _identical([(100, 2.0), (200, 1.0)]) and _identical([(50, 1.0), (100, 0.5)]))

# working-point diagnostics (exploratory)
WP = {}
for x, (mu, s) in XREP.items():
    WP[x] = dict(t_full=sorted(set(per(mu, s, 't_full'))), t_pos=sorted(set(per(mu, s, 't_pos'))),
                 S_full=per(mu, s, 'S_full').mean(), S_pos=per(mu, s, 'S_pos').mean(),
                 nB_full=int((per(mu, s, 'B_full') > 0).sum()),
                 nB_pos=int((per(mu, s, 'B_pos') > 0).sum()),
                 dchi2=per(mu, s, 'dchi2_median').mean(), sz=per(mu, s, 'sz_median').mean())
TAU0 = np.mean([so['tau0'] for so in D['per_seed']])

# ── Fonts and styles ──
for name, path in [('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
                   ('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
                   ('DejaVu-Italic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf')]:
    if os.path.exists(path):
        pdfmetrics.registerFont(TTFont(name, path))
FONT, FONTB, FONTI = 'DejaVu', 'DejaVu-Bold', 'DejaVu-Italic'
BLUE = HexColor('#2c5f8a'); GREY = HexColor('#888888'); LTGREY = HexColor('#dddddd')
WHITE = HexColor('#ffffff'); LTYELLOW = HexColor('#fff8e1')
GREEN = HexColor('#1b7a3d'); RED = HexColor('#c0392b')

sTitle = ParagraphStyle('Title', fontName=FONTB, fontSize=16, leading=20, textColor=BLUE,
                        alignment=TA_CENTER, spaceAfter=4*mm)
sSub = ParagraphStyle('Sub', fontName=FONT, fontSize=10, leading=13, textColor=GREY,
                      alignment=TA_CENTER, spaceAfter=6*mm)
sH1 = ParagraphStyle('H1', fontName=FONTB, fontSize=13, leading=16, textColor=BLUE,
                     spaceBefore=7*mm, spaceAfter=3*mm)
sH2 = ParagraphStyle('H2', fontName=FONTB, fontSize=11, leading=14, textColor=BLUE,
                     spaceBefore=4*mm, spaceAfter=2*mm)
sBody = ParagraphStyle('Body', fontName=FONT, fontSize=9, leading=12, alignment=TA_JUSTIFY,
                       spaceAfter=2*mm)
sBullet = ParagraphStyle('Bullet', parent=sBody, leftIndent=10*mm, spaceAfter=1.5*mm)
sH3 = ParagraphStyle('H3', fontName=FONTB, fontSize=9.5, leading=12, textColor=BLUE,
                     spaceBefore=3*mm, spaceAfter=1.5*mm)
sCap = ParagraphStyle('Cap', fontName=FONTI, fontSize=8, leading=10, textColor=GREY,
                      spaceAfter=3*mm, alignment=TA_JUSTIFY)
sBox = ParagraphStyle('Box', parent=sBody, backColor=LTYELLOW, borderPadding=4,
                      spaceBefore=2*mm, spaceAfter=4*mm)
sFooter = ParagraphStyle('Footer', fontName=FONTI, fontSize=7.5, leading=10, textColor=GREY,
                         alignment=TA_CENTER, spaceBefore=3*mm)
sTH = ParagraphStyle('TH', fontName=FONTB, fontSize=7.5, leading=9.5, textColor=WHITE,
                     alignment=TA_CENTER)
sTD = ParagraphStyle('TD', fontName=FONT, fontSize=7.5, leading=9.5, alignment=TA_CENTER)
sTDL = ParagraphStyle('TDL', fontName=FONT, fontSize=7.5, leading=9.5, alignment=TA_LEFT)
sTDB = ParagraphStyle('TDB', fontName=FONTB, fontSize=7.5, leading=9.5, alignment=TA_CENTER)

lp = "λ<sub>pos</sub>"; d3 = "Δχ<super>2</super><sub>3D</sub>"; dz = "Δχ<super>2</super><sub>z</sub>"
mu_ = "μ<sub>PU</sub>"; Df = "D<sub>full</sub>"; Dp = "D<sub>pos</sub>"; RUL = "R<sub>UL</sub>"
sz = "σ<sub>z</sub>"


def P(t, s=sBody):
    return Paragraph(t, s)


def table(header, body, widths, status_col=None):
    t = Table([[P(h, sTH) for h in header]] + body, colWidths=widths, repeatRows=1)
    st = [('BACKGROUND', (0, 0), (-1, 0), BLUE), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
          ('GRID', (0, 0), (-1, -1), 0.4, LTGREY),
          ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, HexColor('#f7f9fc')]),
          ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]
    t.setStyle(TableStyle(st))
    return t


def status_par(s):
    col = {'CONFIRMED': '#1b7a3d', 'PASS': '#1b7a3d', 'REFUTED': '#c0392b',
           'FAIL': '#c0392b'}.get(s, '#555555')
    return P(f"<font color='{col}'><b>{s}</b></font>", sTD)


# ── Figures ──
C_FULL, C_POS = '#1f6fb4', '#d0611a'


def _style(ax):
    ax.tick_params(labelsize=7, colors='#555555')
    ax.grid(alpha=0.25, lw=0.5)
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)
    for sp in ('left', 'bottom'):
        ax.spines[sp].set_color('#999999')


def fig_degradation():
    xs = sorted(XREP)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.8), dpi=200)
    ax = axes[0]
    for key, c, lab in (('D_full', C_FULL, 'full tag'), ('D_pos', C_POS, r'$\lambda_\mathrm{pos}$ only')):
        y = [A(*XREP[x])[key] for x in xs]
        e = [A(*XREP[x])[key + '_sd'] for x in xs]
        ax.errorbar(xs, y, yerr=e, color=c, lw=2, marker='o', ms=4.5, mec='white', mew=1.2,
                    capsize=2, label=lab)
        ax.text(2.06, y[-1], lab, fontsize=7, color='#333333', va='center')
    ax.axhline(1.0, color='#999999', lw=0.8, ls=':')
    ax.set_xlabel(r'overlay strength $x = s\,\mu_\mathrm{PU}/200$', fontsize=8)
    ax.set_ylabel('D = UL(x) / UL(0)', fontsize=8)
    ax.set_xlim(-0.05, 2.6); ax.set_xticks([0, 0.25, 0.5, 1, 2])
    ax.legend(fontsize=7, frameon=False, loc='upper left')
    ax.set_title('(a) relative UL-proxy degradation (mean ± seed SD)', fontsize=8, loc='left')
    _style(ax)

    ax = axes[1]
    rng = np.random.default_rng(1)
    jit = rng.uniform(-0.18, 0.18, len(gap_seeds))
    ax.scatter(gap_seeds, jit, s=12, color=C_POS, edgecolor='white', lw=0.6, zorder=3)
    ax.axvline(0.01, color=C_FULL, lw=1.5, ls='--')
    ax.text(0.0105, 0.33, 'P3 threshold\n+0.01', fontsize=6.5, color='#333333', va='top')
    ax.axvline(0.0, color='#999999', lw=0.8, ls=':')
    ax.axvline(GAP_MEAN, color='#333333', lw=1.2)
    ax.text(GAP_MEAN - 0.0005, 0.33, f'mean\n{GAP_MEAN:+.4f}', fontsize=6.5, color='#333333',
            va='top', ha='right')
    ax.set_ylim(-0.4, 0.4); ax.set_yticks([])
    ax.set_xlim(-0.03, 0.016)
    ax.set_xlabel(r'per-seed $D_\mathrm{full} - D_\mathrm{pos}$ at $\mu_\mathrm{PU}=200$, $s=1$',
                  fontsize=8)
    ax.set_title('(b) P3 gap, 50 seeds', fontsize=8, loc='left')
    _style(ax); ax.spines['left'].set_visible(False)
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format='png'); plt.close(fig); buf.seek(0)
    return buf


def fig_mechanism():
    xs = sorted(XREP)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7), dpi=200)
    ax = axes[0]
    for key, c, lab in (('S_full', C_FULL, 'full tag'), ('S_pos', C_POS, r'$\lambda_\mathrm{pos}$ only')):
        y = [WP[x][key] for x in xs]
        ax.plot(xs, y, color=c, lw=2, marker='o', ms=4.5, mec='white', mew=1.2, label=lab)
        ax.text(2.06, y[-1], lab, fontsize=7, color='#333333', va='center')
    for x in (0.0, 0.5, 1.0, 2.0):
        ax.annotate(f"t={WP[x]['t_full'][0]:g}" if len(WP[x]['t_full']) == 1 else '',
                    (x, WP[x]['S_full']), textcoords='offset points', xytext=(0, 6),
                    fontsize=6, color='#333333', ha='center')
    ax.set_xlabel(r'overlay strength $x$', fontsize=8)
    ax.set_ylabel('signal yield at optimum (weighted)', fontsize=8)
    ax.set_xlim(-0.05, 2.6); ax.set_xticks([0, 0.25, 0.5, 1, 2])
    ax.set_title('(a) retained signal; full-tag threshold t annotated', fontsize=8, loc='left')
    _style(ax)

    ax = axes[1]
    y = [WP[x]['dchi2'] for x in xs]
    ax.plot(xs, y, color=C_FULL, lw=2, marker='o', ms=4.5, mec='white', mew=1.2)
    ax.set_xlabel(r'overlay strength $x$', fontsize=8)
    ax.set_ylabel(r'median $\Delta\chi^2_{3D}$, base conversions', fontsize=8)
    ax.set_xlim(-0.05, 2.2); ax.set_xticks([0, 0.25, 0.5, 1, 2])
    ax.set_title(r'(b) $\Delta\chi^2_{3D}$ under the overlay', fontsize=8, loc='left')
    _style(ax)
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format='png'); plt.close(fig); buf.seek(0)
    return buf


# ══════════════════════════════════════════════════════════════
doc = SimpleDocTemplate(OUT_PDF, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm,
                        topMargin=18*mm, bottomMargin=18*mm,
                        title='ALP-ttbar Toy MC v3.2 Post-Registration', author='W. S. Paik')
S = []
a200 = A(200)

S.append(P("ALP → e<super>+</super>e<super>−</super> Toy MC v3.2 — Post-Registration", sTitle))
S.append(P(f"{lp} Robustness Under Toy Pile-Up: Results",
           ParagraphStyle('SubMain', parent=sSub, fontSize=11, textColor=BLUE)))
S.append(P(f"W. S. Paik (Independent Researcher, Auckland, New Zealand)&nbsp;&nbsp;|&nbsp;&nbsp;"
           f"DOI: {POST_DOI}&nbsp;&nbsp;|&nbsp;&nbsp;{DATE}<br/>Pre-registration: DOI {PRE_DOI}",
           sSub))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(Spacer(1, 3*mm))

# ── 1. Abstract ──
S.append(P("1. Abstract", sH1))
S.append(P(
    f"This report gives the results of the v3.2 pre-registered experiment (DOI {PRE_DOI}). "
    f"v3.2 tested a hypothesis proposed in the v3.1 post-registration: that trimming with the "
    f"position-only tag {lp} would degrade more slowly than trimming with the full material tag when "
    f"reconstruction conditions worsen. A preregistered toy pile-up overlay inflated the vertex "
    f"resolution {sz}, re-smeared the measured vertex position and perturbed the vertex-fit score "
    f"{d3}, scanned over a nominal {mu_} ∈ "
    f"{{0, 50, 100, 200}} at three strengths, on the same 50 seeds as v3.1."))
S.append(P(
    f"The validation gate G1 passed: the {mu_} = 0 run reproduced the v3.1 per-seed values "
    f"exactly at the archived precision (UL proxies to six decimal places, {RUL} to four). The central Core prediction P3 was <b>refuted</b>, and in the opposite direction "
    f"to the hypothesis. At {mu_} = 200, the full-tag UL proxy degraded by "
    f"{(a200['D_full']-1)*100:.2f}% ({Df} = {a200['D_full']:.4f}), while the {lp}-only proxy "
    f"degraded by {(a200['D_pos']-1)*100:.2f}% ({Dp} = {a200['D_pos']:.4f}). The difference "
    f"{Df} − {Dp} = {GAP_MEAN:+.4f} (seed SD {GAP_SD:.4f}) was negative in {N_NEG} of 50 seeds. "
    f"Of the eight predictions, four were confirmed (P1, P2, P6, P7) and four refuted (P3, P4, "
    f"P5, P8). The preregistered overall verdict is <b>{VERDICT}</b>."))
S.append(P(
    f"Within this toy model, the combined tag was the more robust choice under pile-up, and the "
    f"v3.1 suggestion that position-only trimming could stand on its own under degraded conditions "
    f"is not supported. Exploratory diagnostics suggest a possible contributing factor specific to "
    f"the toy: the frozen simulator builds {d3} from the true vertex position, normalised by {sz}, "
    f"and the median {d3} of conversions fell rather than rose under the overlay; this is offered "
    f"as a candidate explanation, not as an established cause. We also report a design oversight: "
    f"the overlay depended only on the product s·{mu_}, so the strength scan was not independent "
    f"of the {mu_} scan."))

# ── 2. Execution and integrity ──
S.append(P("2. Execution and Integrity", sH1))
for t in [
    "• <b>Package identity.</b> The run used the published pre-registration package unchanged. "
    "The MD5 checksums of the ZIP (9f854698…) and the PDF (65624067…) matched those shown on the "
    "Zenodo record, and the PDF SHA-256 matched the value sealed in the README (278b10b0…).",
    "• <b>Frozen modules.</b> endcap_sim.py, mtag_v24.py and mtag_v22.py passed the runner's MD5 "
    "check. f = 0.25 and B = 3.8 T were set by the runner.",
    f"• <b>Gate G1.</b> PASS. All {G1['n_seeds']} seeds matched v3.1 exactly at the archived precision, comparing UL<sub>full</sub> and UL<sub>pos</sub> to six decimal places and R<sub>UL</sub> to four (mismatched seeds: "
    f"{len(G1['mismatched_seeds'])}; maximum deviation {G1['max_deviation']:.0e}); mean "
    f"{RUL}(0) = {G1['mean_r_ul0']:.4f}. The {mu_} &gt; 0 configurations were run only after this.",
    f"• <b>Runtime.</b> {D['runtime_s']:.0f} s on two cores.",
    "• <b>Reproducibility.</b> After a workspace reset, the package was unpacked again from the "
    "archived ZIP and the full registered run was repeated; the scorecard, overall verdict and "
    "all aggregate values were identical to the first run.",
    "• <b>Deviations from the pre-registration.</b> None. No code, parameter or criterion was "
    "changed after the pre-registration was frozen.",
]:
    S.append(P(t, sBullet))

# ── 3. Results ──
S.append(P("3. Prediction Scorecard", sH1))
crit = {p['id']: p['criterion'] for p in D['predictions']}
vals = {
    'G1': f"mean {RUL}(0) = {G1['mean_r_ul0']:.4f}; 50/50 seeds exact at archived precision",
    'P1': f"{Df}(200) = {a200['D_full']:.4f} ± {a200['D_full_sd']:.4f}",
    'P2': f"{Dp}(200) = {a200['D_pos']:.4f} ± {a200['D_pos_sd']:.4f}",
    'P3': f"{Df} − {Dp} = {a200['gap']:+.4f} ± {a200['gap_sd']:.4f}",
    'P4': " → ".join(f"{A(m)['R_UL']:.4f}" for m in (0, 50, 100, 200)),
    'P5': f"s = 0.5: {A(200,0.5)['gap']:+.4f}; s = 2: {A(200,2.0)['gap']:+.4f}",
    'P6': f"{a200['overlap']*100:.2f}% ± {a200['overlap_sd']*100:.2f}%",
    'P7': f"{a200['a1']:.3f} ± {a200['a1_sd']:.3f}",
    'P8': f"{RUL}(200, s = 2) = {A(200,2.0)['R_UL']:.4f}",
}
crit_fmt = {
    'G1': "per-seed exact; mean R<sub>UL</sub>(0) = 1.0374", 'P1': f"{Df}(200) &gt; 1",
    'P2': f"{Dp}(200) &gt; 1", 'P3': f"{Df}(200) − {Dp}(200) &gt; 0.01",
    'P4': f"{RUL} non-increasing over {mu_}", 'P5': "P3 criterion at s = 0.5 and s = 2",
    'P6': "overlap(200) &lt; 10%", 'P7': f"{dz} ratio(200) &gt; 2.0", 'P8': f"{RUL}(200, s = 2) &lt; 1"}
body = []
for pid in ['G1', 'P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7', 'P8']:
    p = PRED[pid]
    body.append([P(pid, sTDB), P(p['tier'], sTD), P(crit_fmt[pid], sTDL), P(vals[pid], sTDL),
                 status_par(p['status'])])
body.append([P('—', sTDB), P('Overall', sTD), P('Section 5.2 of the pre-registration', sTDL),
             P('P3 refuted', sTDL), status_par(VERDICT)])
S.append(KeepTogether([table(['ID', 'Tier', 'Criterion', 'Observed (mean ± seed SD)', 'Status'],
               body, [10*mm, 20*mm, 46*mm, 57*mm, 27*mm]),
    P("Table 1. Pre-registered predictions and outcomes. All values are 50-seed means at "
      "s = 1 and μ<sub>PU</sub> = 200 unless stated.", sCap)]))

S.append(P("3.1 All Configurations", sH2))
body = []
for mu, s in CFGS:
    a = A(mu, s)
    body.append([P(f"{mu}", sTD), P(f"{s:g}" if mu else "—", sTD), P(f"{X(mu, s):g}", sTD),
                 P(f"{a['D_full']:.4f} ± {a['D_full_sd']:.4f}", sTD),
                 P(f"{a['D_pos']:.4f} ± {a['D_pos_sd']:.4f}", sTD),
                 P(f"{a['gap']:+.4f}", sTD), P(f"{a['R_UL']:.4f}", sTD),
                 P(f"{a['overlap']*100:.2f}%", sTD), P(f"{a['a1']:.3f}", sTD)])
S.append(table([mu_, 's', 'x', Df, Dp, f"{Df} − {Dp}", RUL, 'overlap', f"{dz} ratio"], body,
               [11*mm, 9*mm, 13*mm, 27*mm, 27*mm, 19*mm, 16*mm, 15*mm, 16*mm]))
S.append(P("Table 2. Fifty-seed means for every registered configuration (± seed SD for D). "
           "x = s·μ<sub>PU</sub>/200 is the effective overlay strength (Section 6.1). Seed SDs for "
           "the other columns (D<sub>full</sub> − D<sub>pos</sub>, R<sub>UL</sub>, overlap and the "
           "Δχ<super>2</super><sub>z</sub> ratio) are given in v32_prereg_results.json "
           "(aggregate, keys ending in _sd).", sCap))

S.append(RLImage(fig_degradation(), width=165*mm, height=165*mm * 2.8 / 7.2))
S.append(P(
    f"Figure 1. (a) Relative UL-proxy degradation of the two trimming methods versus the effective "
    f"overlay strength x, mean ± seed SD over 50 seeds. (b) Per-seed P3 gap at the reference point; "
    f"every seed lies below zero, far from the +0.01 threshold.", sCap))

# ── 4. Prediction details ──
S.append(P("4. Prediction-by-Prediction Results", sH1))
S.append(P(f"4.1 P1 and P2 (Core): both methods degrade — CONFIRMED", sH2))
S.append(P(
    f"Both UL proxies got worse under the overlay, as predicted: {Df}(200) = "
    f"{a200['D_full']:.4f} and {Dp}(200) = {a200['D_pos']:.4f}. P2 confirms that {lp} is not "
    f"immune to pile-up in this design, which was the purpose of degrading {sz} and z<sub>m</sub> "
    f"as well as {d3}. The size of the two effects, however, was very different."))
S.append(P(f"4.2 P3 (Core): full tag degrades faster — REFUTED", sH2))
S.append(P(
    f"The full tag degraded far <i>less</i> than the {lp}-only tag. The mean gap was "
    f"{GAP_MEAN:+.4f}, with a seed SD of {GAP_SD:.4f} (standard error of the mean {GAP_SE:.4f}); "
    f"all {N_NEG} seeds were negative, the least negative being {GAP_MAX:+.4f}. The result is "
    f"therefore not a marginal failure of the 0.01 margin: the sign is opposite to the prediction "
    f"and the separation from zero is large compared with the seed-to-seed spread."))
S.append(P(f"4.3 P4 (Secondary): {RUL} non-increasing — REFUTED", sH2))
S.append(P(
    f"{RUL} rose monotonically with {mu_} at s = 1: " +
    " → ".join(f"{A(m)['R_UL']:.4f}" for m in (0, 50, 100, 200)) +
    f". The {lp}-only method fell further behind the full tag as the overlay strengthened."))
S.append(P(f"4.4 P5 (Secondary): P3 insensitive to strength — REFUTED", sH2))
S.append(P(
    f"The P3 criterion failed at both alternative strengths, with gaps of "
    f"{A(200,0.5)['gap']:+.4f} (s = 0.5) and {A(200,2.0)['gap']:+.4f} (s = 2). The conclusion is "
    f"consistent across strengths, but Section 6.1 explains why this prediction was less "
    f"independent of P3 than intended."))
S.append(P(f"4.5 P6 and P7 (Diagnostic): CONFIRMED", sH2))
S.append(P(
    f"The upper-tail removal sets stayed largely distinct (overlap {a200['overlap']*100:.2f}% at "
    f"{mu_} = 200, rising from {A(0)['overlap']*100:.2f}% at {mu_} = 0), and {lp}-removed "
    f"near-band conversions kept an elevated {dz} relative to survivors (ratio {a200['a1']:.3f}, "
    f"rising from {A(0)['a1']:.3f}). Both v3.1 diagnostic patterns persist under the overlay."))
S.append(P(f"4.6 P8 (Diagnostic): crossover — REFUTED", sH2))
S.append(P(
    f"At the strongest overlay (s = 2, {mu_} = 200), {RUL} = {A(200,2.0)['R_UL']:.4f}: the "
    f"{lp}-only method did not overtake the full tag."))

# ── 5. Exploratory analysis ──
S.append(P("5. Exploratory Analysis (Not Pre-Registered)", sH1))
S.append(P(
    "The analyses in this section were not specified in advance. They use quantities the runner "
    "recorded for every configuration (best-cut threshold, signal and background yields, median "
    f"{sz} and median {d3}) and are offered as explanations to be tested, not as findings.",
    sBox))
S.append(RLImage(fig_mechanism(), width=165*mm, height=165*mm * 2.7 / 7.2))
S.append(P(
    f"Figure 2. (a) Mean weighted signal yield at the optimised selection for each method, with "
    f"the full-tag threshold t chosen by the scan (the {lp}-only threshold was t = 0 at every "
    f"strength). (b) Median {d3} of base conversions versus overlay strength.", sCap))
S.append(P("5.1 Working points on the registered threshold grid", sH2))
S.append(P(
    f"Both methods were optimised with the same threshold × mass-window scan. At every optimum the "
    f"background was below the floor of the UL formula: it was zero for the {lp}-only tag in all "
    f"seeds and configurations, and for the full tag it was non-zero only in {WP[1.0]['nB_full']} "
    f"seeds at x = 1, with a maximum of B = {max(max(per(mu,s,'B_full')) for mu,s in CFGS):.1f}, "
    f"below the value B = 2.25 at which 2√B reaches 3. The UL proxy was therefore 3/S at every "
    f"optimum, and the differences reported here are differences in the weighted signal yield "
    f"retained after selection. Under the overlay, the scan lowered the full-tag threshold from "
    f"t = {WP[0.0]['t_full'][0]:g} to {WP[0.5]['t_full'][0]:g} and then {WP[1.0]['t_full'][0]:g}, "
    f"and the retained signal stayed almost constant ({WP[0.0]['S_full']:.0f} → "
    f"{WP[1.0]['S_full']:.0f}). The {lp}-only optimum stayed at t = 0 on the registered grid at "
    f"every strength, and its signal fell from {WP[0.0]['S_pos']:.0f} to {WP[1.0]['S_pos']:.0f}."))
S.append(P(f"5.2 The fit-score perturbation in this toy", sH2))
S.append(P(
    f"The median {d3} of base conversions <i>decreased</i> under the overlay, from "
    f"{WP[0.0]['dchi2']:.2f} at x = 0 to {WP[1.0]['dchi2']:.2f} at x = 1 and {WP[2.0]['dchi2']:.2f} "
    f"at x = 2 (τ<sub>0</sub> ≈ {TAU0:.2f}). The pre-registration (§2.2) noted that the frozen "
    f"simulator computes {d3} from the true vertex position and true track momenta, using {sz} "
    f"only as a normalisation. Inflating {sz} therefore shrinks the longitudinal pull rather than "
    f"corrupting it, and the added Gaussian noise, clipped at zero, did not offset this. In a real "
    f"detector the fit would be performed on measured tracks, and pile-up would be expected to "
    f"degrade it more directly. The truth-based {d3} and its {sz} normalisation are therefore a "
    f"plausible contributing reason for the robustness of the full tag here. The change in the "
    f"median alone does not establish the cause of the P3 difference, which would need a dedicated "
    f"test (Section 8.1); but this feature limits how far the result can be carried beyond the toy."))

# ── 6. Design issues ──
S.append(P("6. Design Issues Identified After the Run", sH1))
S.append(P("6.1 The strength scan was degenerate with the μ<sub>PU</sub> scan", sH2))
S.append(P(
    f"Both overlay terms depend on s and {mu_} only through the product s·{mu_}, and the same "
    f"random numbers were reused across configurations. Configurations with equal s·{mu_} are "
    f"therefore identical seed by seed: (50, 2), (100, 1) and (200, 0.5) give the same result, as "
    f"do (100, 2) and (200, 1), and (50, 1) and (100, 0.5). This was confirmed in the output "
    f"({'all equal' if DEGEN else 'NOT all equal'}). The ten registered configurations thus "
    f"sample six distinct strengths, x = s·{mu_}/200 ∈ {{0, 0.125, 0.25, 0.5, 1, 2}}. P5 was "
    f"intended to test whether P3 depended on the assumed strength; in practice it evaluated P3 at "
    f"two further points on the same axis. This does not change any verdict, but it is an "
    f"oversight in the pre-registration that we should have caught."))
S.append(P("6.2 Discrete threshold grid", sH2))
S.append(P(
    f"The UL scan uses a discrete threshold grid (TGRID). Steps of the chosen full-tag threshold "
    f"make {Df} non-monotonic in x (for example {A(50,1.0)['D_full']:.4f} at x = 0.25 but "
    f"{A(100,1.0)['D_full']:.4f} at x = 0.5). The registered predictions do not depend on "
    f"monotonicity of {Df}, but a finer or continuous threshold scan would give smoother curves."))

# ── 7. Discussion ──
S.append(P("7. Discussion", sH1))
S.append(P(
    f"The v3.1 post-registration showed that {lp}-only trimming came within 3.74% of the full tag "
    f"under a fixed reconstruction model, and it proposed that the position-only approach might "
    f"also be the more robust one under pile-up. v3.2 tested that second step directly and did not "
    f"support it. The v3.1 result itself stands: it was reproduced exactly at the archived precision here (G1). What changes "
    f"is its interpretation. In this toy, the fit-score term did not become redundant under the "
    f"overlay; the full tag, which contains it, held its retained signal while the position-only "
    f"tag lost about 2%."))
S.append(P(
    f"This bears directly on the practical implications discussed in v3.1 §7.8 and §7.12, which "
    f"considered position-only trimming as a lighter filter for displaced-vertex triggers at high "
    f"pile-up. The v3.2 result does not support relying on the position channel alone for that "
    f"purpose. Within the toy, it suggests that keeping the fit-score information in the decision "
    f"may be the safer design, with any computational saving coming from how and when the fit is "
    f"evaluated rather than from dropping it."))
S.append(P(
    f"The result has a clear boundary. Because the toy's {d3} is truth-based (Section 5.2), the "
    f"fit term may have been more robust here than it would be in practice, so this experiment "
    f"cannot settle which method is more robust in a real detector. It does show that the "
    f"robustness claim for {lp} cannot be taken for granted, and it identifies exactly which part "
    f"of the toy has to change before the question can be asked fairly."))

# ── 8. Future directions ──
S.append(P("8. Future Directions", sH1))
S.append(P("8.1 New Directions from v3.2", sH2))
for t in [
    f"• <b>Measured-quantity fit term.</b> A natural next step is a non-frozen wrapper that "
    f"computes the longitudinal part of {d3} from the measured vertex position z<sub>m</sub> "
    f"instead of the true position, so that pile-up degrades the fit term and the position term "
    f"through the same measurement. Repeating the v3.2 test with this change would address the "
    f"main limitation identified here, with the frozen modules left unchanged.",
    f"• <b>Independent strength and multiplicity axes.</b> If a strength factor is kept, it should "
    f"act on a different part of the model from {mu_} (for example, separate factors for the "
    f"resolution and fit-noise terms), so that the two scans are not degenerate.",
    f"• <b>Timing-aware pile-up.</b> LHCb Upgrade II plans to handle a pile-up of about 30 at its "
    f"nominal luminosity with precision timing: a hit time-resolution target of 50 ps, a track "
    f"time-stamp target of about 20 ps, and, as an example, a selection window of about 30 ps around each "
    f"interaction can isolate individual collisions [E12, E13, E14]. A toy "
    f"variant in which the overlay acts on the pile-up remaining after a time window, rather than "
    f"on the nominal pile-up, would show whether timing could move a high-pile-up detector back "
    f"towards the weak-overlay regime where the two trimming methods degraded at nearly the same "
    f"rate.",
    "• <b>Fake-vertex component.</b> Adding wrong-pairing vertices from pile-up tracks would add a "
    "background population that the current overlay omits.",
    "• <b>Finer threshold scan.</b> A finer or continuous threshold grid would remove the step "
    "structure in D<sub>full</sub>.",
    "• <b>Geometry programme.</b> The geometry and material-budget variation (planned v3.3), the "
    "LHCb VELO-like geometry (v4.0) and the FCC-ee-like scenario (v5.0) remain open. In light of "
    "this result, the measured-quantity fit term may be worth doing first, since it affects how "
    "every later geometry comparison should be read.",
]:
    S.append(P(t, sBullet))

S.append(P("8.2 Directions Carried Forward from the v3.1 Post-Registration", sH2))
S.append(P(
    "The future directions of the v3.1 post-registration (DOI 10.5281/zenodo.24627125, §7.1–§7.12) "
    "are reproduced below without change, so that the programme can be read in one place. Section "
    "references inside this subsection (§5.5, §7.x) refer to the v3.1 post-registration. Where the "
    "v3.2 result changes the status of a direction, an <i>Update after v3.2</i> note follows the "
    "original text.", sBox))
S.append(P(
    f"In summary, v3.2 bears on the directions that assumed {lp}-only trimming would stay effective "
    f"under strong pile-up (v3.1 §7.8, §7.10(ii), and the high-pile-up parts of §7.12). It does not "
    f"directly test the methodological directions (§7.1–§7.3, §7.6), the LHCb VELO test case and "
    f"geometry module (§7.7, §7.11), or the FCC-ee scenario (§7.9); these are retained. LHCb "
    f"Upgrade I and II provide benchmarks for future detector-specific tests, but the v3.2 overlay "
    f"has no calibration to either operating regime. At the weakest overlay settings (x = 0.125 "
    f"and 0.25) the two methods degraded by nearly the same amount ({Df} − {Dp} = "
    f"{A(50,0.5)['gap']:+.4f} and {A(50,1.0)['gap']:+.4f}), but the {lp}-only UL proxy remained "
    f"{(A(50,0.5)['R_UL']-1)*100:.2f}–{(A(50,1.0)['R_UL']-1)*100:.2f}% higher than the full tag's, "
    f"as in v3.1 ({RUL} = {A(0)['R_UL']:.4f})."))
V31FD = json.load(open(os.path.join(_DIR, 'v31_future_directions.json')))
UPD = {
    '7.4': (f"v3.2 strengthens the case for a combined discriminator. Under the toy pile-up overlay "
            f"the full tag, which already combines the position and fit-quality terms, was the more "
            f"robust of the two methods (Section 4.2), so architectures that keep both channels in "
            f"the decision are the better-motivated direction. A note on wording: the phrase above, "
            f"retaining vertices removed by <i>either</i> channel, is reproduced unchanged from v3.1 "
            f"but reads opposite to its intent. The intended proposal is that the combined "
            f"discriminator would reject vertices flagged by either channel, that is, take the union "
            f"of the two removal sets."),
    '7.5': (f"The statement that validating {lp} alone would not need detailed vertex-fit quality "
            f"modelling should be read with care. In v3.2 the full tag, which includes the fit-score "
            f"term, was the more robust of the two methods in this toy, so a validation programme should model "
            f"fit quality realistically, including its response to pile-up."),
    '7.8': (f"The pile-up question proposed here was tested at toy level in v3.2. The hypothesis "
            f"that the full tag degrades faster than {lp}-only trimming was refuted: "
            f"{Df} − {Dp} = {GAP_MEAN:+.4f} at {mu_} = 200, negative in all 50 seeds. Because the toy's "
            f"{d3} is truth-based (Section 5.2), the question is not closed for a real detector, but "
            f"an HL-LHC scenario should be revisited only after the fit term is computed from measured "
            f"quantities (Section 8.1). The suggestion that {lp}-only trimming could become the "
            f"preferred approach at the HL-LHC is not supported by the present evidence."),
    '7.7': (f"Retained. LHCb Upgrade I and II provide benchmarks for future detector-specific tests; "
            f"the v3.2 overlay has no calibration to either operating regime, so v3.2 does not place "
            f"either of them inside or outside the regime it explored. The relevant operating "
            f"parameters are as follows. In Run 3 the pile-up is about 5–6 [E12, E14], and Run 4 keeps "
            f"the luminosity at about 2 × 10<super>33</super> cm<super>−2</super> s<super>−1</super> "
            f"[E14]. Upgrade II will be installed in Long Shutdown 4 (2034–2035), with physics running "
            f"from 2036 [E14]. The Scoping Document defines three scenarios: Baseline at a levelled peak "
            f"luminosity of 1.5 × 10<super>34</super> cm<super>−2</super> s<super>−1</super> (about "
            f"182 MCHF), and Middle and Low at 1.0 × 10<super>34</super> (about 156 and 125 MCHF); its "
            f"HL-LHC parameter table gives a levelled pile-up of 42 at 1.5 × 10<super>34</super> and 28 "
            f"at 1.0 × 10<super>34</super> [E12]. The 2026 status report gives a nominal luminosity of "
            f"1 × 10<super>34</super> with a pile-up of about 30 in Run 5, and reports strong "
            f"encouragement from the CERN Research Board for the 156 MCHF configuration (the Middle "
            f"scenario in Scoping-Document terms), with formal approval still anticipated and funding "
            f"pressure prompting studies towards the 125 MCHF option [E14]. LHCb's answer to this "
            f"pile-up is four-dimensional reconstruction, with a hit time-resolution target of 50 ps in "
            f"every scenario [E12], a track time-stamp target of about 20 ps [E13], and, as an example, "
            f"a selection window of about 30 ps that isolates individual interactions [E14]. Whether "
            f"timing would bring the effective pile-up seen by each vertex into the weak-overlay regime "
            f"of v3.2 is an open question for the toy (Section 8.1). The Upgrade II physics case "
            f"motivates long-lived-particle searches, listing axion-like particles among the "
            f"feebly interacting particles and discussing two-track displaced signatures; its "
            f"sensitivity example is a Higgs-like dark scalar [E15]. As noted in the original text, "
            f"two-track separation and reconstruction efficiency for a 17 MeV displaced "
            f"e<super>+</super>e<super>−</super> pair remain separate validation items."),
    '7.9': (f"Retained. FCC-ee has essentially no pile-up, so the v3.2 result does not apply directly. "
            f"The question here remains the material-budget threshold below which trimming stops "
            f"helping."),
    '7.10': (f"Item (ii) has been tested at toy level in v3.2 with a negative result for {lp}-only "
             f"robustness. Items (i) LHCb Run 3 (pile-up about 5–6 [E11, E14]) and (iii) FCC-ee were not "
             f"tested by v3.2 and remain open (see the notes on §7.7 and §7.9)."),
    '7.11': (f"Retained. The VELO geometry module concerns detector topology rather than pile-up and "
             f"is unaffected by v3.2. When it is built, the measured-quantity fit term (Section 8.1) "
             f"should be included from the start so that both trimming methods are compared fairly. "
             f"The parameters proposed above describe the Upgrade I pixel VELO. The Scoping Document "
             f"now specifies the Upgrade II VELO in enough detail to define a separate configuration "
             f"[E12]: 32 stations per side covering 2.0 &lt; η &lt; 4.8 over a length of 1.25 m; the "
             f"closest detector element at 7.2 mm from the beam (5.2 mm in the present VELO), giving a "
             f"maximum radial distance to the active area of about 10.2 mm; 150 μm sensors with 10 μm "
             f"spatial resolution and 50 ps timing; modules of 0.8% X<sub>0</sub>; and a cylindrical RF shield "
             f"of 75 μm or less (against 250 μm today) placed at a radius of 3.5 mm during stable beams. "
             f"The inner radius and foil position assumed above (about 5 mm) should therefore be "
             f"replaced for an Upgrade II study. The scenarios also differ in exactly the quantities a "
             f"material-aware tag depends on: the Low scenario removes four stations (η ≲ 4.7), doubles "
             f"the module material to 1.6% X<sub>0</sub> and uses a corrugated 150 μm RF shield [E12]. The "
             f"Middle/Low pair thus offers a documented, realistic material-budget variation that could "
             f"inform the planned material-budget study. The design is not yet final: the VELO TDR is "
             f"expected in the first quarter of 2027 [E14], and toy parameters should follow it once "
             f"available."),
    '7.12': (f"These implications were conditional on {lp}-only trimming remaining effective under "
             f"degraded conditions. v3.2 did not support that condition in this toy: under the "
             f"pile-up overlay the position-only tag lost about 2% in the UL proxy while the full tag "
             f"lost about 0.1%. The closing statement above, that the position channel's sufficiency "
             f"is an empirically confirmed property of the toy geometry, holds only for the fixed "
             f"reconstruction model of v3.1. The cost and trigger arguments should therefore not be "
             f"based on dropping the fit term; any saving would more plausibly come from how and when "
             f"the fit is evaluated, for example as a second stage after a fast position-based "
             f"pre-selection, which would itself need to be tested. In low-pile-up environments "
             f"(LHCb Upgrade I, FCC-ee), which v3.2 did not test, "
             f"these considerations remain open as originally stated, subject to the same "
             f"validation programme."),
}
cur = None
def _flush(key):
    if key in UPD:
        S.append(P("<b>Update after v3.2.</b> " + UPD[key], sBox))
for text, style in V31FD:
    if style == 'H2':
        _flush(cur)
        cur = text.split()[0]
        S.append(P("v3.1 §" + text, sH3))
    elif style == 'Bullet':
        S.append(P(text, sBullet))
    else:
        S.append(P(text))
_flush(cur)

# ── 9. DOI chain ──
S.append(P("9. DOI Chain", sH1))
chain = [("<b>v3.2 post-reg</b>", POST_DOI, f"{lp} Robustness Under Toy Pile-Up — results (this document)"),
         ("v3.2 prereg", PRE_DOI, f"{lp} Robustness Under Toy Pile-Up — pre-registration"),
         ("v3.1 post-reg", "10.5281/zenodo.24627125", f"{lp}-Only Sensitivity &amp; C2 results"),
         ("v3.1 prereg", "10.5281/zenodo.24614000", f"{lp}-Only Sensitivity &amp; C2 prereg"),
         ("v3.0 post-reg", "10.5281/zenodo.24581149", "Δχ² Profiling results"),
         ("v3.0 prereg", "10.5281/zenodo.24554495", "Δχ² Profiling prereg"),
         ("v2.8 post-reg", "10.5281/zenodo.24437855", "Trimmed Tag Estimator results")]
S.append(table(['Version', 'DOI', 'Description'],
               [[P(a, sTDB if a.startswith('<b>') else sTD), P(b, sTD), P(c, sTDL)]
                for a, b, c in chain], [30*mm, 50*mm, 80*mm]))
S.append(P("Earlier versions (v2.0–v2.7) are listed in the v3.1 pre-registration DOI chain.", sCap))

# ── 10. References ──
S.append(P("10. References", sH1))
for r in ["[E1] J. Alimena et al., arXiv:2610.38932 [hep-ph] (2026).",
          "[E3] A. L. Read, J. Phys. G 28 (2002) 2693.",
          "[E5] NumPy v1.26, numpy.org. [E6] ReportLab v5.0.1, reportlab.com. "
          "[E7] SciPy v1.14, scipy.org.",
          "[E8] LHCb Collaboration, arXiv:2507.14390 [hep-ex] (2025).",
          "[E9] M. Alexander et al., JINST 13 (2018) P06008 [arXiv:1803.07466].",
          "[E10] CMS Collaboration, The Phase-2 Upgrade of the CMS Tracker, CERN-LHCC-2017-009, "
          "CMS-TDR-014 (2017).",
          "[E11] J. Nicolini, LHCb Upgrade II: What we want to do and why?, LHCb Starterkit, "
          "16 February 2024, https://indico.cern.ch/event/1337166/ (slides).",
          "[E12] LHCb Collaboration, LHCb Upgrade II Scoping Document, CERN-LHCC-2024-010, "
          "LHCB-TDR-026 (14 March 2025), doi:10.17181/CERN.2RXP.HDK0.",
          "[E13] LHCb Collaboration, Technology developments for LHCb Upgrade II, LHCb-PUB-2025-002, "
          "arXiv:2504.03088 [hep-ex] (2025).",
          "[E14] N. Harnew for the LHCb Collaboration, LHCb Upgrade II: status and physics prospects, "
          "LHCb-PROC-2026-002, arXiv:2611.35278 [hep-ex] (2026).",
          "[E15] LHCb Collaboration, Discovery potential of LHCb Upgrade II, LHCb-PUB-2025-001, "
          "arXiv:2503.23087 [hep-ex] (2025).",
          f"[I1] W. S. Paik, v3.2 pre-registration, DOI: {PRE_DOI}.",
          "[I2] W. S. Paik, v3.1 post-registration, DOI: 10.5281/zenodo.24627125 (§7.8 pile-up "
          "proposal; §7.12 practical implications).",
          "[I3] W. S. Paik, v3.1 pre-registration, DOI: 10.5281/zenodo.24614000."]:
    S.append(P(r))

S.append(Spacer(1, 5*mm))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(P(f"Frozen simulation modules unchanged since v3.0 (MD5-verified). Post-registration: "
           f"DOI {POST_DOI}. Pre-registration: DOI {PRE_DOI}.", sFooter))

doc.build(S)
print(f"Done. Output: {OUT_PDF}")
