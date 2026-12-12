import math
import sqlite3
import pandas as pd


def ci_95_diff(rate_a: float, n_a: int, rate_b: float, n_b: int):
    diff = rate_a - rate_b
    se = math.sqrt((rate_a * (1.0 - rate_a)) / n_a + (rate_b * (1.0 - rate_b)) / n_b)
    margin = 1.96 * se
    return diff, diff - margin, diff + margin, se


def main():
    conn = sqlite3.connect("qc.db")

    # A3, B1, B2: SQL queries run karein
    sql_files = [
        "sql/a3_overall_kpi.sql",
        "sql/a3_city_kpi.sql",
        "sql/a3_weekly_kpi.sql",
        "sql/b1_daypart.sql",
        "sql/b2_cluster_rank.sql",
    ]
    for path in sql_files:
        with open(path, "r", encoding="utf-8") as f:
            query = f.read()
        print(f"\n--- {path} ---")
        print(pd.read_sql_query(query, conn).to_string(index=False))

    # Delivered orders load karein
    df = pd.read_sql_query("SELECT * FROM orders WHERE status = 'delivered'", conn)
    conn.close()

    df["is_late"] = (df["delivery_minutes"] > 10).astype(int)
    df["on_time"] = (df["delivery_minutes"] <= 10).astype(int)
    hour = pd.to_datetime(df["order_ts"]).dt.hour

    def map_daypart(h):
        if 6 <= h <= 10:
            return "Morning"
        if 11 <= h <= 13:
            return "Midday"
        if 14 <= h <= 17:
            return "Afternoon"
        if 18 <= h <= 21:
            return "Evening"
        return "Night"

    df["daypart"] = hour.apply(map_daypart)
    df["is_evening"] = df["daypart"] == "Evening"

    # A4: <= 10 vs < 10
    le_10 = (df["delivery_minutes"] <= 10).mean() * 100
    lt_10 = (df["delivery_minutes"] < 10).mean() * 100
    exactly_10 = (df["delivery_minutes"] == 10).sum()
    print("\n--- A4: <= 10 vs < 10 check ---")
    print(f"Compliance (<= 10 min): {le_10:.2f}%")
    print(f"Compliance (<  10 min): {lt_10:.2f}%")
    print(f"Difference (pp):        {le_10 - lt_10:.2f}")
    print(f"Orders with exact 10m:  {exactly_10}")

    # B3: Category-wise compliance & weakest 2 split by City x Evening
    cat_tbl = (
        df.groupby("category", as_index=False)
        .agg(
            delivered=("order_id", "count"),
            late=("is_late", "sum"),
            late_rate=("is_late", "mean"),
            sla_pct=("on_time", lambda s: s.mean() * 100),
        )
        .sort_values("sla_pct", ascending=True)
    )
    print("\n--- B3: Category SLA Compliance (Weakest first) ---")
    print(cat_tbl.to_string(index=False))

    weakest_2 = cat_tbl.head(2)["category"].tolist()
    split_tbl = (
        df[df["category"].isin(weakest_2)]
        .groupby(["category", "city", "is_evening"], as_index=False)
        .agg(
            delivered=("order_id", "count"),
            late=("is_late", "sum"),
            late_rate=("is_late", "mean"),
            sla_pct=("on_time", lambda s: s.mean() * 100),
        )
    )
    print(f"\n--- B3: Weakest 2 ({weakest_2}) split by City & Evening ---")
    print(split_tbl.to_string(index=False))

    # B4 & B5: Excess late orders & 95% CI
    overall_late_rate = df["is_late"].mean()
    n_all = len(df)
    print(f"\nOverall delivered late rate: {overall_late_rate:.4f} ({overall_late_rate*100:.2f}%)")

    dp_tbl = (
        df.groupby("daypart", as_index=False)
        .agg(n=("is_late", "count"), rate=("is_late", "mean"))
    )
    dp_tbl["excess_late"] = dp_tbl["n"] * (dp_tbl["rate"] - overall_late_rate)
    dp_tbl = dp_tbl.sort_values("excess_late", ascending=False)

    cl_tbl = (
        df.groupby(["city", "cluster"], as_index=False)
        .agg(n=("is_late", "count"), rate=("is_late", "mean"))
    )
    cl_tbl["excess_late"] = cl_tbl["n"] * (cl_tbl["rate"] - overall_late_rate)
    cl_tbl = cl_tbl.sort_values("excess_late", ascending=False)

    cc_tbl = (
        df.groupby(["city", "category"], as_index=False)
        .agg(n=("is_late", "count"), rate=("is_late", "mean"))
    )
    cc_tbl["excess_late"] = cc_tbl["n"] * (cc_tbl["rate"] - overall_late_rate)
    cc_tbl = cc_tbl.sort_values("excess_late", ascending=False)

    top_dp = dp_tbl.iloc[0]
    top_cl = cl_tbl.iloc[0]
    top_cc = cc_tbl.iloc[0]

    print("\n--- B4 & B5: Top 3 Bottlenecks (1 per type) + 95% CI vs Overall ---")
    for label, name, n_s, r_s, ex in [
        ("Day-part", str(top_dp["daypart"]), int(top_dp["n"]), float(top_dp["rate"]), float(top_dp["excess_late"])),
        ("Cluster", f"{top_cl['city']} - {top_cl['cluster']}", int(top_cl["n"]), float(top_cl["rate"]), float(top_cl["excess_late"])),
        ("City x Category", f"{top_cc['city']} - {top_cc['category']}", int(top_cc["n"]), float(top_cc["rate"]), float(top_cc["excess_late"])),
    ]:
        diff, lo, hi, se = ci_95_diff(r_s, n_s, overall_late_rate, n_all)
        print(
            f"[{label}] {name}: n={n_s}, late_rate={r_s*100:.2f}%, "
            f"excess_late={ex:.1f}, diff_vs_overall={diff*100:+.2f} pp "
            f"(95% CI: {lo*100:+.2f} pp to {hi*100:+.2f} pp, SE={se*100:.2f} pp)"
        )

    # B5 Extra: Ice Cream & Frozen vs Grocery & Staples
    ic = df[df["category"] == "Ice Cream & Frozen"]["is_late"]
    gr = df[df["category"] == "Grocery & Staples"]["is_late"]
    diff_ig, lo_ig, hi_ig, se_ig = ci_95_diff(float(ic.mean()), len(ic), float(gr.mean()), len(gr))
    print("\n--- B5: Ice Cream & Frozen vs Grocery & Staples ---")
    print(f"Ice Cream & Frozen late rate: {ic.mean()*100:.2f}% (n={len(ic)})")
    print(f"Grocery & Staples  late rate: {gr.mean()*100:.2f}% (n={len(gr)})")
    print(
        f"Gap (Ice Cream - Grocery):    {diff_ig*100:+.2f} pp "
        f"(95% CI: {lo_ig*100:+.2f} pp to {hi_ig*100:+.2f} pp, SE={se_ig*100:.2f} pp)"
    )


if __name__ == "__main__":
    main()