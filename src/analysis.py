"""Load the CSVs into SQLite, run the SQL analysis, draw charts, write reports/insights.md."""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA, IMG, REPORTS = ROOT / "data", ROOT / "images", ROOT / "reports"
DB = DATA / "retail.db"

# Categorical palette (validated default, fixed order) and neutral text tokens
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.dpi": 100, "savefig.dpi": 160, "savefig.bbox": "tight",
})

REV = "oi.quantity * p.unit_price * (1 - oi.discount)"
PROFIT = "oi.quantity * (p.unit_price * (1 - oi.discount) - p.unit_cost)"
FROM = """FROM orders o JOIN customers c ON c.customer_id = o.customer_id
          JOIN order_items oi ON oi.order_id = o.order_id
          JOIN products p ON p.product_id = oi.product_id"""


def build_db():
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    for t in ["customers", "products", "orders", "order_items"]:
        pd.read_csv(DATA / f"{t}.csv").to_sql(t, con, index=False)
    return con


def lakh(x, _=None):
    return f"₹{x / 1e5:,.0f}L"   # ₹ in lakhs


def title(ax, head, sub):
    ax.set_title(head, loc="left", fontsize=13, fontweight="bold", color=INK, pad=26)
    ax.text(0, 1.03, sub, transform=ax.transAxes, fontsize=9, color=MUTED)


def chart_monthly(con):
    df = pd.read_sql(f"SELECT strftime('%Y-%m', o.order_date) m, SUM({REV}) rev {FROM} GROUP BY m", con)
    df["year"], df["mon"] = df["m"].str[:4], df["m"].str[5:].astype(int)
    fig, ax = plt.subplots(figsize=(9, 4.6))
    for yr, color in [("2024", BLUE), ("2025", ORANGE)]:
        d = df[df.year == yr]
        ax.plot(d.mon, d.rev, color=color, lw=2, marker="o", ms=5, mfc=color, mec="white", mew=1.5)
        ax.text(12.15, d.rev.iloc[-1], yr, color=INK, fontsize=10, va="center", fontweight="bold")
    ax.set_xticks(range(1, 13), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lakh))
    ax.set_xlim(0.7, 12.9)
    ax.grid(axis="x", visible=False)
    title(ax, "Revenue peaks every Oct–Nov (festive season)", "Monthly revenue, 2024 vs 2025 (₹ lakh)")
    fig.savefig(IMG / "01_monthly_revenue.png")
    plt.close(fig)
    return df


def chart_category(con):
    df = pd.read_sql(f"SELECT p.category, SUM({REV}) rev, SUM({PROFIT}) profit {FROM} GROUP BY p.category", con)
    df["margin"] = 100 * df.profit / df.rev
    df = df.sort_values("profit")
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.barh(df.category, df.profit, color=BLUE, height=0.55)
    for y, (p, m) in enumerate(zip(df.profit, df.margin)):
        ax.text(p + df.profit.max() * 0.01, y, f"{lakh(p)}  ({m:.0f}% margin)", va="center", fontsize=9, color=INK)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lakh))
    ax.set_xlim(0, df.profit.max() * 1.3)
    ax.grid(axis="y", visible=False)
    title(ax, "Which categories earn the most profit", "Total profit by category (₹ lakh), margin in brackets")
    fig.savefig(IMG / "02_category_profit.png")
    plt.close(fig)
    return df.sort_values("profit", ascending=False)


def chart_region_segment(con):
    df = pd.read_sql(f"SELECT c.region, c.segment, SUM({REV}) rev {FROM} GROUP BY 1, 2", con)
    pv = df.pivot(index="region", columns="segment", values="rev")
    pv = pv.loc[pv.sum(axis=1).sort_values(ascending=False).index]
    fig, ax = plt.subplots(figsize=(9, 4.4))
    bottom = pd.Series(0.0, index=pv.index)
    for seg, color in zip(["Consumer", "Corporate", "Home Office"], [BLUE, ORANGE, AQUA]):
        ax.bar(pv.index, pv[seg], bottom=bottom, color=color, width=0.55,
               edgecolor="white", linewidth=2, label=seg)
        bottom += pv[seg]
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lakh))
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, ncol=3, loc="upper right", fontsize=9)
    title(ax, "Revenue by region and customer segment", "Stacked revenue (₹ lakh)")
    fig.savefig(IMG / "03_region_segment.png")
    plt.close(fig)
    return pv


def chart_discount(con):
    df = pd.read_sql(f"""SELECT ROUND(oi.discount*100) d, 100.0*SUM({PROFIT})/SUM({REV}) margin
                         FROM order_items oi JOIN products p ON p.product_id = oi.product_id
                         GROUP BY oi.discount ORDER BY oi.discount""", con)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.bar(df.d.astype(int).astype(str) + "%", df.margin, color=BLUE, width=0.55)
    for x, m in enumerate(df.margin):
        ax.text(x, m + 0.6 if m >= 0 else m - 2.2, f"{m:.1f}%", ha="center", fontsize=9, color=INK)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_xlabel("Discount given")
    ax.grid(axis="x", visible=False)
    title(ax, "Deeper discounts erode profit margin", "Profit margin by discount level")
    fig.savefig(IMG / "04_discount_vs_margin.png")
    plt.close(fig)
    return df


def rfm(con):
    """Simple RFM segmentation. Recency measured against the day after the last order."""
    df = pd.read_sql(f"""SELECT o.customer_id, o.order_id, o.order_date, SUM({REV}) rev {FROM}
                         GROUP BY o.order_id""", con, parse_dates=["order_date"])
    snap = df.order_date.max() + pd.Timedelta(days=1)
    r = df.groupby("customer_id").agg(recency=("order_date", lambda s: (snap - s.max()).days),
                                      frequency=("order_id", "nunique"), monetary=("rev", "sum"))
    r["R"] = pd.qcut(r.recency, 4, labels=[4, 3, 2, 1]).astype(int)
    r["F"] = pd.qcut(r.frequency.rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
    r["M"] = pd.qcut(r.monetary.rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
    r["score"] = r.R + r.F + r.M

    def label(s):
        return "Champions" if s >= 10 else "Loyal" if s >= 8 else "Potential" if s >= 6 else "At risk"
    r["segment"] = r.score.map(label)
    r.to_csv(REPORTS / "customer_rfm_segments.csv")
    return r


def main():
    IMG.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    con = build_db()

    kpi = pd.read_sql(f"""SELECT COUNT(DISTINCT o.order_id) orders, COUNT(DISTINCT o.customer_id) customers,
                          SUM({REV}) rev, SUM({PROFIT}) profit {FROM}""", con).iloc[0]
    monthly = chart_monthly(con)
    cat = chart_category(con)
    regseg = chart_region_segment(con)
    disc = chart_discount(con)
    r = rfm(con)

    yr = monthly.groupby("year").rev.sum()
    growth = 100 * (yr["2025"] / yr["2024"] - 1)
    top_month = monthly.groupby("mon").rev.sum().idxmax()
    festive = monthly[monthly.mon.isin([10, 11])].rev.sum() / monthly.rev.sum() * 100
    seg_share = r.groupby("segment").monetary.sum() / r.monetary.sum() * 100
    champ_pct = 100 * (r.segment == "Champions").mean()
    best_region = regseg.sum(axis=1).idxmax()
    repeat = 100 * (r.frequency > 1).mean()

    md = f"""# Key Insights (auto-generated by `src/analysis.py`)

> Data is synthetic (see README). Numbers below are reproducible with seed 42.

| KPI | Value |
|---|---|
| Orders | {int(kpi.orders):,} |
| Active customers | {int(kpi.customers):,} |
| Revenue | ₹{kpi.rev / 1e7:,.2f} crore |
| Profit | ₹{kpi.profit / 1e7:,.2f} crore ({100 * kpi.profit / kpi.rev:.1f}% margin) |
| Revenue growth 2025 vs 2024 | {growth:+.1f}% |
| Repeat-customer rate | {repeat:.1f}% |

## Findings
1. **Seasonality:** Oct and Nov generate {festive:.0f}% of total revenue across the two years (month {top_month} is the single biggest). Stock and marketing should be planned ahead of September.
2. **Category mix:** `{cat.iloc[0].category}` is the most profitable category (₹{cat.iloc[0].profit / 1e5:,.0f} lakh, {cat.iloc[0].margin:.0f}% margin); `{cat.iloc[-1].category}` earns the least profit.
3. **Geography:** `{best_region}` is the top revenue region.
4. **Discounting:** margin falls from {disc.margin.iloc[0]:.1f}% at 0% discount to {disc.margin.iloc[-1]:.1f}% at 30% discount{" (a loss)" if disc.margin.iloc[-1] < 0 else ""}. Heavy discounts should be limited to clearance items.
5. **Customers (RFM):** {champ_pct:.0f}% of customers are *Champions* and they bring {seg_share.get('Champions', 0):.0f}% of revenue. The *At risk* group ({100 * (r.segment == 'At risk').mean():.0f}% of customers) is a win-back target.

## Recommendations
- Build inventory and run campaigns before the Oct–Nov peak.
- Cap discounts at 10% except for clearance.
- Reward Champions with loyalty offers; send win-back emails to At-risk customers.
"""
    (REPORTS / "insights.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
