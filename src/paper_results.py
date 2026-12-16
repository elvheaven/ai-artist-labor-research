"""Regenerate every table and figure of the paper from ``data/extracted/``.

Run from the repository root::

    python src/paper_results.py

Outputs
-------
reports/paper/table2_verification.csv   Table II  rows by verification status
reports/paper/table1_library.csv        Table I   the 14-source library with tiers
reports/paper/table3_effects.csv        Table III selected effects, re-expressed (Eq. 2-3)
reports/paper/table5_pooling.csv        Table V   naive pooling baseline vs adopted protocol
reports/paper/pooling_rows.csv          the exact k rows used in Table V
reports/paper/study_directions.csv      study-level effect directions (harvest / SWiM)
reports/paper/survey_items_wilson.csv   every survey share in Fig. 2 with its Wilson interval
reports/paper/paper_numbers.json        every other number quoted in the text
paper/fig_forest.pdf                    Fig. 1
paper/fig_survey.pdf                    Fig. 2

Nothing here is a new causal estimate. The pooling block exists only to show
why pooling is not used (Sec. III-C of the paper).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXTRACTED = ROOT / "data" / "extracted"
OUT = ROOT / "reports" / "paper"
FIG_DIR = ROOT / "paper"
Z = 1.959963984540054

STATUSES = ["fulltext_cross_checked", "fulltext_single_read", "abstract_or_secondary", "not_retrieved"]

# Pooling baseline (Sec. III-D). Inclusion rule, stated in the paper:
# rows with a reported SE, a log-type outcome, the latest post-period window, and a
# human-side volume outcome of image-related paid work or human-made assets
# (no interaction terms, no conditional margins, no all-asset totals, no text-skill clusters).
POOL_IDS = ["HUI-01", "HUI-02", "GL-01", "GL-04", "GL-05"]

# Table III rows, in print order.
TABLE3_IDS = ["HUI-01", "HUI-02", "DEM-01", "DEM-03", "MAK-01", "GL-01", "GL-04", "GL-05", "GL-10", "TEU-01"]

# Fig. 1 rows (everything in Table III plus the novice-cluster context row).
FOREST_IDS = TABLE3_IDS + ["TEU-05"]

# Fig. 2 selection rule: every item on experienced loss of work or income (RQ1) and every
# RQ3 control proxy, excluding subgroup splits (AOI-08/09), the prior-year edition (AOI-02)
# and the conditional loss-size item (AOI-04).
LOSS_CONSTRUCTS = ["lost_work_prevalence", "income", "income_change", "income_opportunities",
                   "job_security", "disruption"]
PROXY_ITEMS = ["JIA-15", "JIA-16", "AOI-06", "LOV-Q1"]
SURVEY_EXCLUDE = ["AOI-02", "AOI-04", "AOI-08", "AOI-09"]

SHORT = {
    "huiShortTermEffectsGenerative2024": "Hui",
    "demirciWhoAIReplacing2025": "Demirci",
    "goldbergGenerativeAiEquilibrium2025": "Goldberg-Lam",
    "LaborMarketEffect": "Makridis",
    "teutloffWinnersLosersGenerative2025": "Teutloff",
    "zhouGenerativeArtificialIntelligence2024": "Zhou-Lee",
    "jiangHowProfessionalVisual2026": "Jiang",
    "lovatoForegroundingArtistOpinions2024": "Lovato",
    "aoiAIFutureIllustration2026": "AOI",
    "societyAuthorsAISurvey2024": "SoA",
}

LABELS = {
    "HUI-01": "Hui: jobs/month",
    "HUI-02": "Hui: income/month",
    "DEM-01": "Demirci: image-related posts",
    "DEM-03": "Demirci: graphic-design posts",
    "MAK-01": "Makridis: artists' earnings",
    "GL-01": "Goldberg–Lam: human sales",
    "GL-04": "Goldberg–Lam: human images",
    "GL-05": "Goldberg–Lam: human authors",
    "GL-10": "Goldberg–Lam: all sales",
    "TEU-01": "Teutloff: text-skill posts",
    "TEU-05": "Teutloff: novices, compl. skills",
}

SURVEY_LABELS = {
    "AOI-01": "Client chose AI over me",
    "AOI-03": "Income more than halved",
    "SOA-01": "Already lost work",
    "JIA-08": "Income diminished",
    "JIA-09": "Job security diminished",
    "JIA-10": "Income opport. diminished",
    "JIA-14": "Work/business disrupted",
    "JIA-15": "Own negotiation power down",
    "JIA-16": "Collective power down",
    "AOI-06": "Asked to redraw AI images",
    "LOV-Q1": "AI threatens art workers",
}
SURVEY_ABBR = {"Jiang": "J", "AOI": "AOI", "SoA": "SoA", "Lovato": "L"}


# --------------------------------------------------------------------------- helpers
def pct(b):
    """Eq. (2): percentage re-expression of a log-type coefficient."""
    return 100.0 * (np.exp(b) - 1.0)


def wilson(p: float, n: float, z: float = Z):
    """Eq. (4): Wilson score interval for a proportion p in [0, 1]."""
    if n is None or not np.isfinite(n) or n <= 0:
        return (np.nan, np.nan)
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (centre - half, centre + half)


def fixed_effect(b, se):
    w = 1.0 / se ** 2
    mu = float(np.sum(w * b) / np.sum(w))
    se_mu = float(math.sqrt(1.0 / np.sum(w)))
    q = float(np.sum(w * (b - mu) ** 2))
    k = len(b)
    i2 = max(0.0, (q - (k - 1)) / q) * 100.0 if q > 0 else 0.0
    return {"mu": mu, "se": se_mu, "Q": q, "I2_pct": i2, "weights": w / np.sum(w)}


def dersimonian_laird(b, se):
    """Random-effects mean (DerSimonian-Laird) with a 95% prediction interval (Riley et al. 2011)."""
    fe = fixed_effect(b, se)
    w = 1.0 / se ** 2
    k = len(b)
    c = float(np.sum(w) - np.sum(w ** 2) / np.sum(w))
    tau2 = max(0.0, (fe["Q"] - (k - 1)) / c)
    ws = 1.0 / (se ** 2 + tau2)
    mu = float(np.sum(ws * b) / np.sum(ws))
    se_mu = float(math.sqrt(1.0 / np.sum(ws)))
    t = float(stats.t.ppf(0.975, k - 2)) if k > 2 else float("nan")
    half = t * math.sqrt(tau2 + se_mu ** 2)
    return {"mu": mu, "se": se_mu, "tau2": tau2, "pi": (mu - half, mu + half)}


def fmt_ci(lo, hi, nd=1):
    return f"[{lo:.{nd}f}, {hi:.{nd}f}]"


# --------------------------------------------------------------------------- loaders
def load():
    eff = pd.read_csv(EXTRACTED / "effect_estimates.csv")
    sur = pd.read_csv(EXTRACTED / "survey_items.csv")
    thm = pd.read_csv(EXTRACTED / "qualitative_themes.csv")
    lib = pd.read_csv(EXTRACTED / "library.csv", keep_default_na=False)
    eff["se"] = pd.to_numeric(eff["se"], errors="coerce")
    eff["estimate"] = pd.to_numeric(eff["estimate"], errors="coerce")
    eff["is_log"] = eff["estimate_unit"].astype(str).str.contains("log points|IHS", case=False, regex=True)
    return eff, sur, thm, lib


# --------------------------------------------------------------------------- tables
def table1(eff, sur, thm):
    rows = []
    for name, df in (("Effect estimates", eff), ("Survey rows", sur), ("Qualitative themes", thm)):
        counts = df["verification_status"].value_counts()
        row = {"table": name}
        row.update({s: int(counts.get(s, 0)) for s in STATUSES})
        row["total"] = int(len(df))
        rows.append(row)
    return pd.DataFrame(rows)


def table2(lib, eff, sur, thm):
    n_rows = pd.concat([eff["bib_key"], sur["bib_key"], thm["bib_key"]]).value_counts()
    out = lib.copy()
    out["extracted_rows"] = out["bib_key"].map(n_rows).fillna(0).astype(int)
    return out


def table3(eff):
    t = eff.set_index("effect_id").loc[TABLE3_IDS].reset_index()
    t["source"] = t["bib_key"].map(SHORT)
    t["label"] = t["effect_id"].map(LABELS)
    t["delta_pct"] = np.where(t["is_log"], pct(t["estimate"]), np.where(
        t["estimate_unit"].str.startswith("percent"), t["estimate"], np.nan))
    t["ci_lo"] = np.where(t["is_log"] & t["se"].notna(), pct(t["estimate"] - Z * t["se"]), np.nan)
    t["ci_hi"] = np.where(t["is_log"] & t["se"].notna(), pct(t["estimate"] + Z * t["se"]), np.nan)
    keep = ["effect_id", "source", "label", "rq", "estimate_unit", "window", "comparison_group", "estimate", "se",
            "delta_pct", "ci_lo", "ci_hi", "reported_pct", "direction", "verification_status"]
    return t[keep]


def pooling(eff):
    rows = eff.set_index("effect_id").loc[POOL_IDS].reset_index()
    b = rows["estimate"].to_numpy(float)
    se = rows["se"].to_numpy(float)
    fe = fixed_effect(b, se)
    re_ = dersimonian_laird(b, se)
    rows = rows.assign(delta_pct=pct(b), weight_fe=fe["weights"], study=rows["bib_key"].map(SHORT))

    out = {"k_rows": int(len(b)), "k_studies": int(rows["bib_key"].nunique()),
           "mean_delta_pct": float(np.mean(pct(b))),
           "range_delta_pct": [float(pct(b).min()), float(pct(b).max())],
           "fe_pct": float(pct(fe["mu"])),
           "fe_ci_pct": [float(pct(fe["mu"] - Z * fe["se"])), float(pct(fe["mu"] + Z * fe["se"]))],
           "fe_log_points": fe["mu"],
           "max_weight_row": rows.loc[rows["weight_fe"].idxmax(), "effect_id"],
           "max_weight_share_pct": float(rows["weight_fe"].max() * 100),
           "Q": fe["Q"], "df": int(len(b) - 1), "I2_pct": fe["I2_pct"],
           "re_pct": float(pct(re_["mu"])),
           "re_ci_pct": [float(pct(re_["mu"] - Z * re_["se"])), float(pct(re_["mu"] + Z * re_["se"]))],
           "re_log_points": re_["mu"], "tau2": re_["tau2"],
           "re_pi_pct": [float(pct(re_["pi"][0])), float(pct(re_["pi"][1]))]}
    # leave-one-study-out
    loso = {}
    for key, grp in rows.groupby("study"):
        keep = rows[rows["study"] != key]
        bb, ss = keep["estimate"].to_numpy(float), keep["se"].to_numpy(float)
        f = fixed_effect(bb, ss)
        r = dersimonian_laird(bb, ss)
        loso[f"without_{key}"] = {"k": int(len(bb)), "fe_pct": float(pct(f["mu"])), "re_pct": float(pct(r["mu"]))}
    out["leave_one_study_out"] = loso
    # sensitivity: cross-checked rows only
    cc = rows[rows["verification_status"] == "fulltext_cross_checked"]
    f = fixed_effect(cc["estimate"].to_numpy(float), cc["se"].to_numpy(float))
    r = dersimonian_laird(cc["estimate"].to_numpy(float), cc["se"].to_numpy(float))
    out["cross_checked_only"] = {"ids": list(cc["effect_id"]), "fe_pct": float(pct(f["mu"])),
                                 "re_pct": float(pct(r["mu"])), "I2_pct": f["I2_pct"]}
    return rows, out


def study_directions(eff):
    """Study-level direction of human-side outcomes (SWiM effect-direction / harvest plot)."""
    plan = [
        ("huiShortTermEffectsGenerative2024", "RQ1", "jobs, income", "decline", "SE reported"),
        ("demirciWhoAIReplacing2025", "RQ1", "image-related job posts", "decline", "no SE (abstract)"),
        ("LaborMarketEffect", "RQ1", "artists' earnings", "no clear change", "no magnitude (summaries)"),
        ("goldbergGenerativeAiEquilibrium2025", "RQ2", "human-made sales, images, authors", "decline",
         "SE reported; all-asset sales rise"),
        ("teutloffWinnersLosersGenerative2025", "context", "text-skill postings", "decline",
         "adjacent: graphic design is a control"),
    ]
    rows = []
    for key, rq, outcome, direction, note in plan:
        sub = eff[eff["bib_key"] == key]
        rows.append({"study": SHORT[key], "rq": rq, "human_side_outcome": outcome, "direction": direction,
                     "rows_in_data": int(len(sub)), "rows_with_se": int(sub["se"].notna().sum()), "note": note})
    df = pd.DataFrame(rows)
    core = df[df["rq"].isin(["RQ1", "RQ2"])]
    return df, {"core_studies": int(len(core)), "core_declines": int((core["direction"] == "decline").sum())}


def survey_table(sur):
    items = sur[~sur["item_id"].isin(SURVEY_EXCLUDE)]
    loss = items[items["construct"].isin(LOSS_CONSTRUCTS) & items["rq"].eq("RQ1")]
    lov = sur[sur["item_id"] == "LOV-Q1"]
    lov_agree = lov[lov["response_category"].str.lower().isin(["agree", "strongly agree"])]
    proxy = items[items["item_id"].isin([i for i in PROXY_ITEMS if i != "LOV-Q1"])]
    rows = []
    for group, frame in (("Loss of work or income (RQ1)", loss), ("Control proxies (RQ3)", proxy)):
        for _, r in frame.iterrows():
            rows.append({"group": group, "item_id": r["item_id"], "source": SHORT[r["bib_key"]],
                         "label": SURVEY_LABELS[r["item_id"]], "value_pct": float(r["value_pct"]),
                         "n": r["n_total"], "status": r["verification_status"]})
    rows.append({"group": "Control proxies (RQ3)", "item_id": "LOV-Q1", "source": "Lovato",
                 "label": SURVEY_LABELS["LOV-Q1"], "value_pct": float(lov_agree["value_pct"].sum()),
                 "n": float(lov["n_total"].iloc[0]), "status": lov["verification_status"].iloc[0]})
    df = pd.DataFrame(rows)
    # SoA: 787 is the number of ALL responses; the illustrator denominator is not stated.
    df.loc[df["item_id"] == "SOA-01", "n"] = np.nan
    ci = [wilson(v / 100, n) for v, n in zip(df["value_pct"], df["n"])]
    df["wilson_lo"] = [100 * c[0] for c in ci]
    df["wilson_hi"] = [100 * c[1] for c in ci]
    return df


# --------------------------------------------------------------------------- figures
def _style():
    plt.rcParams.update({"font.size": 8, "font.family": "serif", "axes.linewidth": 0.6,
                         "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42,
                         "svg.hashsalt": "fixed", "path.simplify": False})


def forest(eff, path):
    _style()
    t = eff.set_index("effect_id").loc[FOREST_IDS].reset_index()
    t["delta"] = np.where(t["is_log"], pct(t["estimate"]), t["estimate"])
    pool = set(POOL_IDS)
    fig, ax = plt.subplots(figsize=(3.45, 2.3))
    y = np.arange(len(t))[::-1]
    for yi, (_, r) in zip(y, t.iterrows()):
        if pd.isna(r["delta"]):  # Makridis: direction only, no magnitude
            ax.plot(0, yi, marker="o", mfc="white", mec="0.35", ms=4.5, ls="none")
            ax.annotate("no magnitude", (4, yi), va="center", fontsize=6.3, color="0.35")
            continue
        if r["effect_id"] in pool:
            colour, marker, mfc = "#1f4e79", "s", "#1f4e79"
        elif pd.notna(r["se"]):
            colour, marker, mfc = "#b35900", "s", "#b35900"
        else:
            colour, marker, mfc = "0.35", "D", "white"
        if pd.notna(r["se"]) and r["is_log"]:
            lo, hi = pct(r["estimate"] - Z * r["se"]), pct(r["estimate"] + Z * r["se"])
            ax.plot([lo, hi], [yi, yi], color=colour, lw=1)
        ax.plot(r["delta"], yi, marker=marker, color=colour, mfc=mfc, ms=4, ls="none")
    ax.axvline(0, color="0.2", lw=0.7)
    ax.set_yticks(y)
    ax.set_yticklabels(t["effect_id"].map(LABELS), fontsize=6.8)
    ax.set_xlim(-45, 75)
    ax.set_xticks([-40, -20, 0, 20, 40, 60])
    ax.set_xlabel("Change vs. comparison group (%)", fontsize=7.5)
    ax.grid(axis="x", color="0.9", lw=0.5)
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], color="#1f4e79", marker="s", ls="-", ms=3.5, lw=1, label="in Table V (k=5)"),
               Line2D([], [], color="#b35900", marker="s", ls="-", ms=3.5, lw=1, label="SE, not pooled"),
               Line2D([], [], color="0.35", marker="D", mfc="white", ls="none", ms=3.5, label="no SE")]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=6.3, frameon=False,
               bbox_to_anchor=(0.55, -0.005), handlelength=1.5, columnspacing=1)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(path, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


def survey_fig(df, path):
    _style()
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    df = df.reset_index(drop=True)
    y = np.arange(len(df))[::-1].astype(float)
    # a gap between the two groups
    split = int((df["group"] == df["group"].iloc[0]).sum())
    y[split:] -= 0.7
    for yi, (_, r) in zip(y, df.iterrows()):
        colour = "#1f4e79" if r["group"].startswith("Loss") else "#6b3e99"
        if np.isfinite(r["wilson_lo"]):
            ax.plot([r["wilson_lo"], r["wilson_hi"]], [yi, yi], color=colour, lw=2.2, alpha=0.45,
                    solid_capstyle="butt")
            ax.plot(r["value_pct"], yi, "o", color=colour, ms=3.2)
        else:
            ax.plot(r["value_pct"], yi, "o", mfc="white", mec=colour, ms=3.2)
        ax.annotate(f"{r['value_pct']:.0f}", (r["value_pct"] + 3.5, yi), va="center", fontsize=6.3)
    n_txt = df["n"].map(lambda n: f"{int(n)}" if np.isfinite(n) else "n/r")
    ax.set_yticks(y)
    ax.set_yticklabels([f"{lab} ({SURVEY_ABBR[s]}, {n})" for s, lab, n in zip(df["source"], df["label"], n_txt)],
                       fontsize=6.6)
    ax.set_xlim(0, 100)
    ax.set_xticks(range(0, 101, 20))
    ax.set_xlabel("Respondents, %")
    ax.grid(axis="x", color="0.9", lw=0.5)
    ax.text(1, y[0] + 0.85, "Loss (RQ1)", fontsize=6.3, ha="left", color="#1f4e79")
    ax.text(1, y[split] + 0.85, "Proxies (RQ3)", fontsize=6.3, ha="left", color="#6b3e99")
    ax.set_ylim(y.min() - 0.7, y.max() + 1.5)
    fig.tight_layout()
    fig.savefig(path, metadata={"CreationDate": None, "ModDate": None})
    plt.close(fig)


# --------------------------------------------------------------------------- main
def main() -> int:
    eff, sur, thm, lib = load()
    OUT.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    t1 = table1(eff, sur, thm)
    t2 = table2(lib, eff, sur, thm)
    t3 = table3(eff)
    pool_rows, pool = pooling(eff)
    dirs, dir_summary = study_directions(eff)
    sv = survey_table(sur)

    t1.to_csv(OUT / "table2_verification.csv", index=False)
    t2.to_csv(OUT / "table1_library.csv", index=False)
    t3.round(4).to_csv(OUT / "table3_effects.csv", index=False)
    pool_rows[["effect_id", "study", "outcome", "estimate", "se", "delta_pct", "weight_fe",
               "verification_status"]].round(4).to_csv(OUT / "pooling_rows.csv", index=False)
    dirs.to_csv(OUT / "study_directions.csv", index=False)
    sv.round(2).to_csv(OUT / "survey_items_wilson.csv", index=False)

    t5 = pd.DataFrame([
        {"summary": "Mean of Delta (rows)", "result": f"{pool['mean_delta_pct']:.1f}%",
         "problem": f"range {pool['range_delta_pct'][0]:.1f} to {pool['range_delta_pct'][1]:.1f} hidden"},
        {"summary": "Fixed effect (Eq. 5)",
         "result": f"{pool['fe_pct']:.1f}% {fmt_ci(*pool['fe_ci_pct'])}",
         "problem": f"{pool['max_weight_share_pct']:.0f}% of weight on {pool['max_weight_row']}"},
        {"summary": "Random effects (DL)",
         "result": f"{pool['re_pct']:.1f}% {fmt_ci(*pool['re_ci_pct'])}",
         "problem": f"tau2={pool['tau2']:.4f}; 95% PI {fmt_ci(*pool['re_pi_pct'])}"},
        {"summary": "Heterogeneity", "result": f"Q={pool['Q']:.1f} (df={pool['df']}), I2={pool['I2_pct']:.0f}%",
         "problem": "no common effect"},
    ] + [
        {"summary": f"Leave out {k.replace('without_', '')}", "result": f"FE {v['fe_pct']:.1f}%, RE {v['re_pct']:.1f}%",
         "problem": "magnitude set by one study"} for k, v in pool["leave_one_study_out"].items()
    ] + [
        {"summary": "Adopted protocol", "result": f"{dir_summary['core_declines']} of {dir_summary['core_studies']} studies decline",
         "problem": "no magnitude summary"},
    ])
    t5.to_csv(OUT / "table5_pooling.csv", index=False)

    numbers = {
        "library_records": int(len(lib)),
        "library_by_tier": {k: int(v) for k, v in lib["tier"].value_counts().sort_index().items()},
        "library_peer_reviewed": int(lib["review_status"].str.startswith("peer-reviewed").sum()),
        "effect_rows": int(len(eff)), "survey_rows": int(len(sur)), "themes": int(len(thm)),
        "effect_rows_with_se": int(eff["se"].notna().sum()),
        "verification": t1.set_index("table").to_dict(orient="index"),
        "pooling": pool,
        "study_directions": dir_summary,
        "survey_loss_range_pct": [float(sv.loc[sv["group"].str.startswith("Loss"), "value_pct"].min()),
                                  float(sv.loc[sv["group"].str.startswith("Loss"), "value_pct"].max())],
        "survey_items_in_fig3": int(len(sv)),
        "wilson_width_pp": [float((sv["wilson_hi"] - sv["wilson_lo"]).min()),
                            float((sv["wilson_hi"] - sv["wilson_lo"]).max())],
        "lovato_likert_row_sums": {k: round(float(v), 2) for k, v in
                                   sur[sur["item_id"].str.startswith("LOV-Q")].groupby("item_id")["value_pct"].sum().items()},
        "rows_with_flagged_source_inconsistency": {
            "effects": list(eff.loc[eff["caveat"].fillna("").str.contains("inconsisten|conflict", case=False), "effect_id"]),
        },
        "gl10_authors_print_pct": 39.0, "gl10_eq2_pct": float(pct(0.390)),
    }
    with open(OUT / "paper_numbers.json", "w", encoding="utf-8") as fh:
        json.dump(numbers, fh, indent=2, default=float)

    forest(eff, FIG_DIR / "fig_forest.pdf")
    survey_fig(sv, FIG_DIR / "fig_survey.pdf")

    print("Table I (library):\n" + t2[["short_name", "tier", "access", "extracted_rows"]].to_string(index=False))
    print("\nTable II (verification):\n" + t1.to_string(index=False))
    print("\nTable III (effects):\n" + t3[["effect_id", "label", "estimate", "se", "delta_pct", "reported_pct"]]
          .round(3).to_string(index=False))
    print("\nTable V (pooling baseline, k rows = " + ", ".join(POOL_IDS) + "):\n" + t5.to_string(index=False))
    print("\nStudy-level directions:\n" + dirs.to_string(index=False))
    print("\nFig. 2 survey items:\n" + sv[["source", "label", "value_pct", "n", "wilson_lo", "wilson_hi"]]
          .round(1).to_string(index=False))
    print(f"\n[OK] wrote tables to {OUT.relative_to(ROOT)}/ and figures to {FIG_DIR.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
