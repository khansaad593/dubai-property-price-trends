"""Dubai flat prices, first half of 2023: did prices rise, or did the mix of sales change?

Usage: python analyze.py
"""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).parent
COLUMNS = {"Transaction Number": "id", "Transaction Date": "date", "Transaction Type": "type",
           "Transaction sub type": "subtype", "Registration type": "registration", "Usage": "usage",
           "Area": "area", "Property Type": "property_type", "Property Sub Type": "property_subtype",
           "Amount": "amount", "Property Size (sq.m)": "size_sqm", "Room(s)": "rooms", "Project": "project"}


def load():
    raw = pd.read_csv(ROOT / "data/dld_transactions_2023_h1.csv.gz", encoding="utf-8-sig")
    db = sqlite3.connect(":memory:")
    raw.rename(columns=COLUMNS).to_sql("raw", db, index=False)
    db.executescript((ROOT / "sql/01_clean.sql").read_text())
    return db


def query(db, name):
    return pd.read_sql((ROOT / "sql" / name).read_text(), db)


def summarise(db, like):
    flats = pd.read_sql("SELECT quarter, registration, area, price_sqm, amount FROM flats", db)
    med = flats.groupby("quarter").price_sqm.median()
    by_reg = flats.groupby(["registration", "quarter"]).price_sqm.median().unstack()
    share = flats.registration.eq("Off-Plan").groupby(flats.quarter).mean()
    w = like.sales_q1 + like.sales_q2

    def typical(d):  # sales-weighted median of the group changes, so a few launches cannot dominate
        d = d.assign(w=d.sales_q1 + d.sales_q2).sort_values("change")
        return d.change[d.w.cumsum() >= d.w.sum() / 2].iloc[0]

    average = (like.change * w).sum() / w.sum()
    s = {"flats_analysed": len(flats), "value_aed_bn": flats.amount.sum() / 1e9,
         "median_q1": med.Q1, "median_q2": med.Q2, "headline_change": med.Q2 / med.Q1 - 1,
         "like_for_like_change": typical(like), "like_for_like_average": average, "groups_compared": len(like), "coverage": w.sum() / len(flats),
         "groups_with_a_rise": (like.change > 0).mean(),
         "off_plan_share_q1": share.Q1, "off_plan_share_q2": share.Q2}
    for r in ("Off-Plan", "Ready"):
        s[f"headline_{r}"] = by_reg.loc[r, "Q2"] / by_reg.loc[r, "Q1"] - 1
        s[f"like_for_like_{r}"] = typical(like[like.registration == r])
    return pd.Series(s, name="value")


def area_table(like):
    d = like.assign(sales=like.sales_q1 + like.sales_q2)
    d["w"] = d.change * d.sales
    g = d.groupby("area").agg(sales=("sales", "sum"), w=("w", "sum"))
    g["average_change"] = (g.pop("w") / g.sales).round(4)
    return g.sort_values("sales", ascending=False).reset_index()


def charts(monthly, s, areas):
    navy, teal, grey = "#1F3A5F", "#2A9D8F", "#667085"
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.4))
    p = monthly.pivot(index="month", columns="registration", values="median_price_sqm")
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    for c, col in (("Off-Plan", navy), ("Ready", teal)):
        ax[0].plot(names, p[c] / 1000, color=col, marker="o", lw=2)
        ax[0].annotate(c, (5, p[c].iloc[-1] / 1000), xytext=(8, 0), textcoords="offset points", color=col, va="center")
    ax[0].set_ylim(0), ax[0].set_xlim(-0.2, 5.9)
    ax[0].set_title("Median price per sqm by month (AED thousand)", loc="left", fontweight="bold")
    labels = ["All flats", "Off-plan", "Ready"]
    a = [s["headline_change"], s["headline_Off-Plan"], s["headline_Ready"]]
    b = [s["like_for_like_change"], s["like_for_like_Off-Plan"], s["like_for_like_Ready"]]
    for off, v, col, n in ((-0.19, a, "#B8C4D6", "Simple median"), (0.19, b, navy, "Like for like")):
        bars = ax[1].bar([i + off for i in range(3)], [x * 100 for x in v], 0.36, color=col, label=n)
        ax[1].bar_label(bars, fmt="%+.1f%%", padding=3)
    ax[1].axhline(0, color=grey, lw=0.8), ax[1].set_xticks(range(3), labels), ax[1].set_yticks([])
    ax[1].spines["left"].set_visible(False), ax[1].margins(y=0.2), ax[1].legend(frameon=False, loc="best")
    ax[1].set_title("Price change, Q1 to Q2 2023", loc="left", fontweight="bold")
    fig.tight_layout(), fig.savefig(ROOT / "results/price_trends.png", dpi=150), plt.close(fig)
    t = areas.head(12).sort_values("average_change")
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.barh(t.area.str.title(), t.average_change * 100, color=navy)
    ax.bar_label(bars, fmt="%+.1f%%", padding=3), ax.set_xticks([]), ax.margins(x=0.15)
    ax.spines["bottom"].set_visible(False), ax.axvline(0, color=grey, lw=0.8)
    ax.set_title("Average like-for-like change, Q1 to Q2 2023, 12 busiest areas", loc="left", fontweight="bold")
    fig.tight_layout(), fig.savefig(ROOT / "results/areas.png", dpi=150), plt.close(fig)


def main():
    db = load()
    log = pd.read_sql("SELECT * FROM cleaning_log", db)
    monthly, like = query(db, "02_monthly.sql"), query(db, "03_like_for_like.sql")
    s, areas = summarise(db, like), area_table(like)
    for name, t in (("cleaning_log", log), ("monthly", monthly), ("like_for_like", like), ("areas", areas)):
        t.to_csv(ROOT / f"results/{name}.csv", index=False)
    s.round(4).to_csv(ROOT / "results/summary.csv", index_label="measure")
    charts(monthly, s, areas)
    print(log.to_string(index=False), monthly.to_string(index=False), s.to_string(), areas.head(14).to_string(index=False), sep="\n\n")


if __name__ == "__main__":
    main()
