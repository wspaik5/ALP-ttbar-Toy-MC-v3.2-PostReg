#!/usr/bin/env python3
"""v3.2 Pre-Registration PDF generator.

lambda_pos Robustness Under Toy Pile-Up (from v3.1 post-registration §7.8).
Set PREREG_DOI below once the Zenodo DOI is reserved, then re-run.
"""

import os, sys, io
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, HRFlowable, PageBreak, KeepTogether,
                                Image as RLImage)

_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _DIR)
import pileup_v32 as pu

PREREG_DOI = os.environ.get('V32_DOI', '10.5281/zenodo.24650330')
DATE = '2026-11-30'

# ── Fonts ──
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
for name, path in [
    ('DejaVu', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
    ('DejaVu-Bold', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
    ('DejaVu-Italic', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf'),
]:
    if os.path.exists(path):
        pdfmetrics.registerFont(TTFont(name, path))
FONT, FONTB, FONTI = 'DejaVu', 'DejaVu-Bold', 'DejaVu-Italic'

BLUE = HexColor('#2c5f8a'); GREY = HexColor('#888888'); LTGREY = HexColor('#dddddd')
WHITE = HexColor('#ffffff'); LTYELLOW = HexColor('#fff8e1')

sTitle = ParagraphStyle('Title', fontName=FONTB, fontSize=16, leading=20, textColor=BLUE,
                        alignment=TA_CENTER, spaceAfter=4*mm)
sSubTitle = ParagraphStyle('SubTitle', fontName=FONT, fontSize=10, leading=13, textColor=GREY,
                           alignment=TA_CENTER, spaceAfter=6*mm)
sH1 = ParagraphStyle('H1', fontName=FONTB, fontSize=13, leading=16, textColor=BLUE,
                     spaceBefore=8*mm, spaceAfter=3*mm)
sH2 = ParagraphStyle('H2', fontName=FONTB, fontSize=11, leading=14, textColor=BLUE,
                     spaceBefore=5*mm, spaceAfter=2*mm)
sBody = ParagraphStyle('Body', fontName=FONT, fontSize=9, leading=12, alignment=TA_JUSTIFY,
                       spaceAfter=2*mm)
sEq = ParagraphStyle('Eq', fontName=FONT, fontSize=9, leading=13, alignment=TA_CENTER,
                     spaceBefore=1*mm, spaceAfter=2*mm)
sBullet = ParagraphStyle('Bullet', fontName=FONT, fontSize=9, leading=12, leftIndent=10*mm,
                         spaceAfter=1.5*mm, alignment=TA_JUSTIFY)
sCaption = ParagraphStyle('Caption', fontName=FONTI, fontSize=8, leading=10, textColor=GREY,
                          spaceAfter=3*mm, alignment=TA_JUSTIFY)
sFooter = ParagraphStyle('Footer', fontName=FONTI, fontSize=7.5, leading=10, textColor=GREY,
                         alignment=TA_CENTER, spaceBefore=3*mm)
sBox = ParagraphStyle('Box', parent=sBody, backColor=LTYELLOW, borderPadding=4,
                      spaceBefore=2*mm, spaceAfter=4*mm)
sTH = ParagraphStyle('TH', fontName=FONTB, fontSize=8, leading=10, textColor=WHITE)
sTD = ParagraphStyle('TD', fontName=FONT, fontSize=8, leading=10, alignment=TA_CENTER)
sTDL = ParagraphStyle('TDL', fontName=FONT, fontSize=8, leading=10, alignment=TA_LEFT)
sTDB = ParagraphStyle('TDB', fontName=FONTB, fontSize=8, leading=10, alignment=TA_CENTER)

lp = "λ<sub>pos</sub>"
d3 = "Δχ<super>2</super><sub>3D</sub>"
dz = "Δχ<super>2</super><sub>z</sub>"
sz = "σ<sub>z</sub>"
mu = "μ<sub>PU</sub>"
Df = "D<sub>full</sub>"
Dp = "D<sub>pos</sub>"
RUL = "R<sub>UL</sub>"


def P(t, s=sBody):
    return Paragraph(t, s)


def make_table(header, rows, widths):
    t = Table([header] + rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), BLUE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.4, LTGREY),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, HexColor('#f7f9fc')]),
        ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    return t


def H(cells):
    return [P(c, sTH) for c in cells]


# ── Figure 1: overlay strength vs mu (design inputs only, no outcomes) ──
def fig_overlay():
    cols = {0.5: '#1f6fb4', 1.0: '#d0611a', 2.0: '#7b4fa0'}
    mus = np.linspace(0, 200, 201)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.7), dpi=200)
    for ax, fn, ylab in [
        (axes[0], lambda m, s: pu.sz_factor(m, s), r'$\sigma_{z,\mathrm{PU}}/\sigma_z$'),
        (axes[1], lambda m, s: np.sqrt(s * m / pu.MU_REF), r'$\tau/\tau_0$'),
    ]:
        for s, c in cols.items():
            y = fn(mus, s)
            ax.plot(mus, y, color=c, lw=2, label=f's = {s:g}')
            pts = np.array([0, 50, 100, 200])
            ax.plot(pts, fn(pts, s), 'o', color=c, ms=4.5, mec='white', mew=1.2)
            ax.text(204, y[-1], f's={s:g}', color='#333333', fontsize=7, va='center')
        ax.set_xlabel(r'$\mu_\mathrm{PU}$ (nominal toy label)', fontsize=8)
        ax.set_ylabel(ylab, fontsize=8)
        ax.set_xlim(0, 230); ax.set_xticks([0, 50, 100, 200])
        ax.tick_params(labelsize=7, colors='#555555')
        ax.grid(alpha=0.25, lw=0.5)
        for sp in ('top', 'right'):
            ax.spines[sp].set_visible(False)
        for sp in ('left', 'bottom'):
            ax.spines[sp].set_color('#999999')
    axes[0].legend(fontsize=7, frameon=False, loc='upper left')
    axes[0].set_title('(a) vertex-position resolution', fontsize=8, loc='left')
    axes[1].set_title(r'(b) $\Delta\chi^2_{3D}$ noise width', fontsize=8, loc='left')
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format='png'); plt.close(fig); buf.seek(0)
    return buf


OUT_PDF = os.path.join(_DIR,
    'ALP-ttbar_Toy-MC_v3.2_Pre-Registration_Lambda-pos-Robustness-Under-Toy-Pile-Up_2026-11-30.pdf')
doc = SimpleDocTemplate(OUT_PDF, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm,
                        topMargin=18*mm, bottomMargin=18*mm,
                        title='ALP-ttbar Toy MC v3.2 Pre-Registration', author='W. S. Paik')
S = []

# ── Title ──
S.append(P("ALP → e<super>+</super>e<super>−</super> Toy MC v3.2 — Pre-Registration", sTitle))
S.append(P(f"{lp} Robustness Under Toy Pile-Up",
           ParagraphStyle('SubMain', parent=sSubTitle, fontSize=11, textColor=BLUE)))
S.append(P(f"W. S. Paik (Independent Researcher, Auckland, New Zealand)&nbsp;&nbsp;|&nbsp;&nbsp;"
           f"DOI: {PREREG_DOI}&nbsp;&nbsp;|&nbsp;&nbsp;{DATE}", sSubTitle))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(Spacer(1, 4*mm))

# ── 1. Abstract ──
S.append(P("1. Abstract", sH1))
S.append(P(
    f"The v3.1 post-registration (DOI 10.5281/zenodo.24627125) found that trimming with the "
    f"position-only tag {lp} gave an upper-limit (UL) proxy only 3.74% higher than trimming with the "
    f"full tag at the optimised toy selection (A3, {RUL} = 1.0374), and argued that a tag anchored "
    f"to the fixed detector geometry could be more robust than the fit-quality term {d3}/2 when "
    f"reconstruction conditions degrade. That argument was a hypothesis, not a result. This "
    f"pre-registration specifies a direct toy-level test: a preregistered pile-up (PU) overlay that "
    f"degrades <i>both</i> the vertex-position measurement used by {lp} and the fit quality used by "
    f"the full tag, scanned over a nominal {mu} ∈ {{0, 50, 100, 200}} at three overlay strengths "
    f"s ∈ {{0.5, 1, 2}}, on the same 50 seeds and configuration as v3.1."))
S.append(P(
    f"The central question is whether the full-tag UL proxy degrades faster than the {lp}-only UL "
    f"proxy as {mu} increases. Eight predictions (3 Core, 2 Secondary, 3 Diagnostic) and one "
    f"validation gate are fixed below. The Core hypothesis P3 requires a minimum difference of "
    f"0.01 in relative degradation at {mu} = 200, so that a marginal difference cannot count as "
    f"support. No new frozen code is introduced; the overlay is a separate, non-frozen module "
    f"(pileup_v32.py) applied to the outputs of the MD5-verified frozen simulator."))

# ── 2. Motivation ──
S.append(P("2. Motivation and Context", sH1))
S.append(P("2.1 v3.1 Results Relevant to This Study", sH2))
rows = [
    ["A1", "Core", f"{dz} ratio, {lp}-removed vs surviving near-band", "2.1616", "CONFIRMED"],
    ["A3", "Core", f"{RUL} = UL<sub>pos</sub>/UL<sub>full</sub>", "1.0374", "CONFIRMED"],
    ["A4", "Secondary", "Upper-tail removal-set overlap", "3.59%", "CONFIRMED"],
    ["A5", "Diagnostic", f"Spearman ρ(|{lp}|, {dz})", "−0.6552", "REFUTED"],
]
S.append(make_table(H(["ID", "Tier", "Quantity", "v3.1 value", "Verdict"]),
                    [[P(r[0], sTDB), P(r[1], sTD), P(r[2], sTDL), P(r[3], sTD), P(r[4], sTD)]
                     for r in rows], [12*mm, 20*mm, 80*mm, 22*mm, 26*mm]))
S.append(Spacer(1, 2*mm))
S.append(P(
    f"These results do not show that the two tag components are independent, and they do not show "
    f"robustness under degraded conditions: v3.1 ran under a single, fixed reconstruction model. "
    f"The v3.1 post-registration §7.8 therefore proposed a pile-up test in which the critical "
    f"observable is the <i>differential degradation rate</i> of the two trimming methods. This study "
    f"implements that test within the existing toy geometry, before any change of detector model "
    f"(the LHCb VELO geometry is deferred to a later version; see §8)."))

S.append(P("2.2 Avoiding a Result True by Construction", sH2))
S.append(P(
    f"Inspection of the frozen simulator shows that {d3} is computed from the true vertex z and "
    f"true track momenta plus fixed-seed noise, using {sz} only as a normalisation, whereas {lp} "
    f"depends on the measured vertex position z<sub>m</sub> and on {sz}. A pile-up model that only "
    f"inflated {d3} would leave {lp} unchanged by definition, and the outcome of P3 would be "
    f"decided by the design rather than by the test. The overlay below therefore also degrades "
    f"{sz} and z<sub>m</sub>, so that both trimming methods are exposed to pile-up and the full "
    f"tag, which contains the same position term, is exposed to the fit-quality degradation in "
    f"addition.", sBox))

# ── 3. Design ──
S.append(PageBreak())
S.append(P("3. Experimental Design", sH1))
S.append(P("3.1 Configuration (unchanged from v3.1)", sH2))
cfg = [
    ["Configuration", "E3: f = 0.25, η<sub>ref</sub> = 2.0, B = 3.8 T, 17-band endcap geometry "
     "(f and B set explicitly by the runner, overriding any environment values)"],
    ["Signal mass", "m<sub>a</sub> = 17 MeV"],
    ["Seeds", "i = 50–99 (50 seeds); data seeds 100·i + 5 (conversions), 100·i + 11 (signal)"],
    ["Sample sizes", "1.5 M conversions / 300 k signal generated; capped to 100 k / 50 k base"],
    ["Trimming", "k = 1% from each tail of the tag distribution over base conversions"],
    ["UL proxy", "Threshold × mass-window scan (TGRID, 63 windows), frozen upper_limit()"],
    ["Frozen modules", "endcap_sim.py (7daa81b2…), mtag_v24.py (39451a21…), mtag_v22.py (a687701e…)"],
    ["New module", "pileup_v32.py (non-frozen; archived with this pre-registration)"],
]
S.append(make_table(H(["Item", "Value"]), [[P(a, sTDL), P(b, sTDL)] for a, b in cfg],
                    [32*mm, 128*mm]))

S.append(P("3.2 Toy Pile-Up Overlay", sH2))
S.append(P(
    f"The overlay acts on each generated sample after the frozen simulator and before tag "
    f"evaluation. Its strength grows linearly with {mu} (normalised to μ<sub>ref</sub> = 200) and "
    f"is multiplied by the strength factor s:"))
S.append(P(f"(1)&nbsp;&nbsp; σ<super>2</super><sub>z,PU</sub> = {sz}<super>2</super> · "
           f"[1 + 1.25 · s · {mu}/200]", sEq))
S.append(P(f"(2)&nbsp;&nbsp; z<sub>m,PU</sub> = z<sub>m</sub> + u<sub>z</sub> · "
           f"√(σ<super>2</super><sub>z,PU</sub> − {sz}<super>2</super>),&nbsp;&nbsp; "
           f"u<sub>z</sub> ~ N(0, 1)", sEq))
S.append(P(f"(3)&nbsp;&nbsp; Δχ<super>2</super><sub>3D,PU</sub> = max[0, "
           f"Δχ<super>2</super><sub>3D</sub>(σ<sub>z,PU</sub>) + τ · u<sub>χ</sub>],&nbsp;&nbsp; "
           f"τ<super>2</super> = τ<sub>0</sub><super>2</super> · s · {mu}/200,&nbsp;&nbsp; "
           f"u<sub>χ</sub> ~ N(0, 1)", sEq))
S.append(P(
    f"In (3), Δχ<super>2</super><sub>3D</sub>(σ<sub>z,PU</sub>) is the frozen "
    f"compute_dchi2_endcap() evaluated with the inflated resolution, and τ<sub>0</sub> is the "
    f"median {d3} of base conversions at {mu} = 0 in the same seed; it is fixed by this rule, not "
    f"tuned. The clipping at zero follows the frozen module's own noise convention. At s = 1 and "
    f"{mu} = 200 the overlay gives σ<sub>z,PU</sub> = 1.5 {sz} and τ = τ<sub>0</sub>. At "
    f"{mu} = 0 the overlay is the identity for every s."))
S.append(P(
    f"Both tags are then evaluated on the degraded quantities: the full tag "
    f"λ = Δχ<super>2</super><sub>3D,PU</sub>/2 + ln p<sub>sig</sub>(z<sub>m,PU</sub>) − "
    f"ln max[p<sub>conv</sub>(z<sub>m,PU</sub>, σ<sub>z,PU</sub>), P<sub>FLOOR</sub>], and "
    f"{lp} = the same expression without the {d3} term. Trimming, the UL-proxy scan and all "
    f"diagnostics are recomputed for each (μ<sub>PU</sub>, s) configuration."))

S.append(RLImage(fig_overlay(), width=165*mm, height=165*mm * 2.7 / 7.2))
S.append(P(
    f"Figure 1. Preregistered overlay strength versus {mu} for the three strength factors: "
    f"(a) vertex-position resolution factor from Eq. (1); (b) {d3} noise width relative to "
    f"τ<sub>0</sub> from Eq. (3). Markers show the scanned points. These are design inputs only; "
    f"no outcome is shown.", sCaption))

fac = []
for s in (0.5, 1.0, 2.0):
    fac.append([f"{s:g}"] + [f"{pu.sz_factor(m, s):.3f} / {np.sqrt(s*m/200):.3f}"
                             for m in (50, 100, 200)])
S.append(make_table(H(["s", f"{mu} = 50", f"{mu} = 100", f"{mu} = 200"]),
                    [[P(r[0], sTDB)] + [P(c, sTD) for c in r[1:]] for r in fac],
                    [20*mm, 46*mm, 46*mm, 46*mm]))
S.append(P(f"Table 1. Overlay factors σ<sub>z,PU</sub>/{sz} / τ/τ<sub>0</sub> for each scanned "
           f"configuration.", sCaption))

S.append(P("3.3 Random Numbers and Configurations", sH2))
S.append(P(
    f"PU random numbers use dedicated seeds 100·i + 77 (conversions) and 100·i + 78 (signal), "
    f"independent of the data seeds. The draws u<sub>z</sub> and u<sub>χ</sub> are made once per "
    f"sample and reused, with rescaled amplitude, in every (μ<sub>PU</sub>, s) configuration "
    f"(common random numbers), so that the {mu} dependence is not masked by fresh noise at each "
    f"point. The scan has 10 configurations per seed: {mu} = 0 (shared) plus "
    f"{{50, 100, 200}} × {{0.5, 1, 2}}."))

S.append(P("3.4 Note on the UL Proxy", sH2))
S.append(P(
    f"In the v3.1 per-seed data, the optimised selection for both trimming methods was "
    f"background-free (B = 0 at the best threshold), so the UL proxy reduced to "
    f"3/S and was governed by the signal yield retained at a zero-background threshold. If this "
    f"persists under the overlay, D<sub>full</sub> and D<sub>pos</sub> will measure how much signal "
    f"each tag must give up to keep the background-free working point as the tag distributions "
    f"broaden. The best-cut S, B and threshold are recorded for every configuration so that this "
    f"can be checked in the post-registration."))

S.append(P("3.5 Pre-Freeze Checks (Disclosed)", sH2))
S.append(P(
    f"Two checks were run before freezing this document. Neither inspects any {mu} &gt; 0 "
    f"outcome on the registered seeds."))
S.append(P(
    f"• <b>G1 closure (registered seeds, {mu} = 0 only):</b> the v3.2 runner reproduced the v3.1 "
    f"per-seed UL<sub>full</sub>, UL<sub>pos</sub> and {RUL} exactly for all 50 seeds (maximum "
    f"deviation 0 at the archived precision; mean {RUL}(0) = 1.0374). This reproduces published "
    f"v3.1 values and reveals no new outcome.", sBullet))
S.append(P(
    f"• <b>Smoke test (unregistered seed i = 0):</b> all 10 configurations ran and returned finite "
    f"metrics, with the structural check σ<sub>z,PU</sub>/{sz} = 1.5 at (200, 1). The runner prints "
    f"pass/fail only; no metric values were displayed. Runtime ≈ 12 s per seed.", sBullet))
S.append(P(
    f"• <b>Decision-logic tests (synthetic inputs only):</b> the gate and verdict code was tested on "
    f"constructed values, not on simulation output. G1 failed, as required, when two seeds were "
    f"perturbed in opposite directions so that the mean {RUL}(0) was unchanged, when a seed was "
    f"missing, and when a seed value was non-finite. With G1 failed, every prediction was reported as "
    f"NOT EVALUATED and no {mu} &gt; 0 configuration was run (end-to-end test on a deliberately "
    f"altered reference file). A P3 gap equal to 0.01 was classified as REFUTED, and a non-finite "
    f"metric as NOT EVALUABLE.", sBullet))
S.append(P("G1 is nonetheless re-evaluated in the registered run and gates all predictions (§5.2)."))

# ── 4. Metrics ──
S.append(PageBreak())
S.append(P("4. Metrics", sH1))
S.append(P(
    f"For each seed and configuration, UL<sub>full</sub>(μ, s) and UL<sub>pos</sub>(μ, s) are the "
    f"optimised UL proxies after full-tag and {lp}-only trimming. Per seed:"))
S.append(P(f"{Df}(μ, s) = UL<sub>full</sub>(μ, s) / UL<sub>full</sub>(0);&nbsp;&nbsp; "
           f"{Dp}(μ, s) = UL<sub>pos</sub>(μ, s) / UL<sub>pos</sub>(0);&nbsp;&nbsp; "
           f"{RUL}(μ, s) = UL<sub>pos</sub>(μ, s) / UL<sub>full</sub>(μ, s)", sEq))
S.append(P(
    f"D &gt; 1 means the UL proxy got worse. All predictions are evaluated on the mean over the 50 "
    f"seeds. Two diagnostics keep the v3.1 definitions: the upper-tail overlap "
    f"|U<sub>pos</sub> ∩ U<sub>full</sub>| / |U<sub>pos</sub>| (v3.1 A4), and the {dz} ratio of "
    f"{lp}-removed to surviving near-band conversions (v3.1 A1), both computed with the degraded "
    f"z<sub>m,PU</sub> and σ<sub>z,PU</sub> that the analysis would see. Seed-level standard "
    f"deviations are reported alongside every mean (D<sub>full</sub>, D<sub>pos</sub>, {RUL}, "
    f"D<sub>full</sub> − D<sub>pos</sub>, overlap and the {dz} ratio). A mean is taken over all 50 "
    f"seeds; if any seed value of a metric is non-finite, that metric is non-finite."))

# ── 5. Predictions ──
S.append(P("5. Predictions", sH1))
S.append(P("Unless stated, predictions refer to s = 1 and μ<sub>PU</sub> = 200."))
pr = [
    ["G1", "Gate", f"{mu} = 0 closure with v3.1", f"per-seed exact; mean {RUL}(0) = 1.0374"],
    ["P1", "Core", "Full-tag UL proxy degrades", f"{Df}(200) &gt; 1"],
    ["P2", "Core", f"{lp}-only UL proxy also degrades", f"{Dp}(200) &gt; 1"],
    ["P3", "Core", "Full tag degrades faster (central hypothesis)",
     f"{Df}(200) − {Dp}(200) &gt; 0.01"],
    ["P4", "Secondary", f"{RUL} non-increasing in {mu}",
     f"{RUL}(0) ≥ {RUL}(50) ≥ {RUL}(100) ≥ {RUL}(200)"],
    ["P5", "Secondary", "P3 insensitive to overlay strength", "P3 criterion holds at s = 0.5 and s = 2"],
    ["P6", "Diagnostic", "Removal sets remain distinct", "overlap(200) &lt; 10%"],
    ["P7", "Diagnostic", "A1-type signal persists", f"{dz} ratio(200) &gt; 2.0"],
    ["P8", "Diagnostic", "Crossover at strongest overlay", f"{RUL}(200, s = 2) &lt; 1"],
]
S.append(make_table(H(["ID", "Tier", "Prediction", "Criterion"]),
                    [[P(r[0], sTDB), P(r[1], sTD), P(r[2], sTDL), P(r[3], sTDL)] for r in pr],
                    [12*mm, 20*mm, 64*mm, 64*mm]))
S.append(Spacer(1, 2*mm))
S.append(P("5.1 Rationale", sH2))
S.append(P(
    f"P1 and P2 are expected because the overlay broadens both tag distributions; P2 in particular "
    f"states that {lp} is <i>not</i> expected to be immune, since its inputs are degraded. P3 follows "
    f"from the structure of the tags: the full tag contains the same position term as {lp} and, in "
    f"addition, the degraded fit-quality term, so it is exposed to two sources of broadening. "
    f"The opposite outcome is possible: the {d3} term could still carry useful discrimination after "
    f"the noise is added and partly offset the position-term loss, in which case P3 would be "
    f"refuted. P4 and P5 test whether any effect seen in P3 is systematic in {mu} and robust to the "
    f"arbitrary overlay strength. P6–P8 are diagnostic and are not used for the overall verdict; P8 "
    f"asks whether {lp}-only trimming can overtake the full tag when the overlay is strongest."))

S.append(P("5.2 Decision Rules", sH2))
for t in [
    "• <b>Gate.</b> The registered run first computes μ<sub>PU</sub> = 0 for all 50 seeds and "
    "compares UL<sub>full</sub>, UL<sub>pos</sub> and R<sub>UL</sub> seed by seed with the archived "
    "v3.1 values; G1 passes only if every seed matches and the mean R<sub>UL</sub>(0) is 1.0374. "
    "The μ<sub>PU</sub> &gt; 0 configurations are run only after G1 passes. If G1 fails, every "
    "prediction is recorded as NOT EVALUATED, the run is reported as a code failure, and the cause is "
    "investigated before any re-run, which would be declared as a deviation.",
    "• <b>Thresholds are fixed.</b> The 0.01 margin applies to P3 and to both strengths in P5. A "
    "difference of 0.01 or less counts as REFUTED, not as weak support; the difference is rounded to "
    "10 decimal places before comparison so that floating-point error cannot push an exact 0.01 over "
    "the margin.",
    "• <b>Non-finite values.</b> A prediction whose metric is non-finite is recorded as NOT "
    "EVALUABLE, which is distinct from REFUTED. Non-finite values are written as null in the JSON "
    "output.",
    "• <b>Overall verdict.</b> SUPPORTED if P1, P2 and P3 are all confirmed; PARTIAL if P3 is "
    "confirmed but P1 or P2 is refuted; NOT SUPPORTED if P3 is refuted; INDETERMINATE if any of "
    "P1–P3 is NOT EVALUABLE. The verdict is computed by the runner and written to both the "
    "scorecard CSV and the results JSON.",
    "• <b>Reporting.</b> All predictions are reported with their verdicts, including refutations. "
    "Any deviation from this document (code fix, changed parameter) is listed explicitly in the "
    "post-registration.",
]:
    S.append(P(t, sBullet))

# ── 6. Limitations ──
S.append(P("6. Interpretive Limits", sH1))
for t in [
    f"• {mu} is a nominal toy label. It is not calibrated to the HL-LHC pile-up of about 200 "
    "interactions per crossing [E10], and the overlay factors (1.5 σ<sub>z</sub>, τ = τ<sub>0</sub> "
    "at the reference point) are assumptions, not measured detector behaviour. The three strengths "
    "exist to show how much the conclusions depend on that choice.",
    "• The overlay omits fake vertices from wrong pairings of pile-up tracks, which would add a "
    "background population with its own z distribution. A confirmed P3 would therefore be a "
    "statement about resolution and fit-quality degradation only.",
    f"• A confirmed P3 would support the robustness hypothesis within this toy model. It would not "
    f"show that {lp}-only trimming is preferable in a real experiment, which requires the "
    f"validation programme in the v3.1 post-registration §7.5.",
    f"• As in v3.1, these results cannot establish independence of the {lp} and {d3} components.",
]:
    S.append(P(t, sBullet))

# ── 7. Outputs ──
S.append(P("7. Archived Code and Outputs", sH1))
S.append(P(
    "run_v32_prereg.py (runner, with --closure and --smoke modes), pileup_v32.py (overlay), "
    "generate_v32_prereg.py (this document), the three frozen modules, and "
    "v31_reference_inv_a_per_seed.csv (v3.1 per-seed reference for G1). The registered run writes "
    "v32_prereg_results.json, v32_prereg_per_seed.csv and v32_prereg_prediction_scorecard.csv."))

# ── 8. Future directions ──
S.append(P("8. Future Directions", sH1))
S.append(P(
    f"Depending on the outcome, the planned sequence is: v3.3, geometry and material-budget "
    f"variation within the endcap model (number of disks, per-layer X/X<sub>0</sub>), optionally "
    f"adding a fake-vertex pile-up component; v4.0, an LHCb VELO-like geometry module "
    f"(velo_sim.py, mtag_velo.py) added alongside the unchanged frozen modules (v3.1 post-reg "
    f"§7.11); and v5.0, an FCC-ee-like ultra-low-material scenario to locate the point where "
    f"material-aware trimming stops helping (§7.9). The trim-fraction scan (§7.1) remains open and "
    f"was deliberately kept out of v3.2 to keep this test focused."))

# ── 9. DOI chain ──
S.append(P("9. DOI Chain", sH1))
chain = [
    ("<b>v3.2 prereg</b>", PREREG_DOI, f"{lp} Robustness Under Toy Pile-Up (this document)"),
    ("v3.1 post-reg", "10.5281/zenodo.24627125", f"{lp}-Only Sensitivity &amp; C2 results"),
    ("v3.1 prereg", "10.5281/zenodo.24614000", f"{lp}-Only Sensitivity &amp; C2 prereg"),
    ("v3.0 post-reg", "10.5281/zenodo.24581149", "Δχ² Profiling results"),
    ("v3.0 prereg", "10.5281/zenodo.24554495", "Δχ² Profiling prereg"),
    ("v2.9 post-reg", "10.5281/zenodo.24527398", "Background-Focused Diagnostics results"),
    ("v2.8 post-reg", "10.5281/zenodo.24437855", "Trimmed Tag Estimator results"),
]
S.append(make_table(H(["Version", "DOI", "Description"]),
                    [[P(a, sTDB if a.startswith('<b>') else sTD), P(b, sTD), P(c, sTDL)]
                     for a, b, c in chain], [30*mm, 55*mm, 75*mm]))
S.append(P("Earlier versions (v2.0–v2.7) are listed in the v3.1 pre-registration DOI chain.",
           sCaption))

# ── 10. References ──
S.append(P("10. References", sH1))
S.append(P("10.1 External References", sH2))
for r in [
    "[E1] J. Alimena et al., arXiv:2610.38932 [hep-ph] (2026).",
    "[E3] A. L. Read, J. Phys. G 28 (2002) 2693.",
    "[E5] NumPy v1.26, numpy.org.",
    "[E6] ReportLab v5.0.1, reportlab.com.",
    "[E7] SciPy v1.14, scipy.org.",
    "[E9] M. Alexander et al., JINST 13 (2018) P06008 [arXiv:1803.07466].",
    "[E10] CMS Collaboration, The Phase-2 Upgrade of the CMS Tracker, CERN-LHCC-2017-009, "
    "CMS-TDR-014 (2017).",
]:
    S.append(P(r))
S.append(P("10.2 Internal References (ALP-ttbar Toy MC Series)", sH2))
for r in [
    "[I1] W. S. Paik, v3.1 post-reg, DOI: 10.5281/zenodo.24627125 (A3 R<sub>UL</sub> = 1.0374; "
    "§7.8 pile-up proposal — motivates this study).",
    "[I2] W. S. Paik, v3.1 prereg, DOI: 10.5281/zenodo.24614000.",
    "[I3] W. S. Paik, v3.0 post-reg, DOI: 10.5281/zenodo.24581149.",
]:
    S.append(P(r))

S.append(Spacer(1, 6*mm))
S.append(HRFlowable(width="100%", thickness=0.5, color=GREY))
S.append(P(
    "Generated from frozen simulation modules archived in DOI 10.5281/zenodo.24437855 (identical "
    f"to v3.0/v3.1). Pre-registration: DOI {PREREG_DOI}. Predecessor: DOI 10.5281/zenodo.24627125 "
    "(v3.1 post-registration).", sFooter))

doc.build(S)
print(f"Done. Output: {OUT_PDF}")
