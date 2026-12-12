# Quick-Commerce Delivery SLA Diagnostic

## A1
- **Problem Statement:** Diagnose why 10-minute delivery SLA compliance on delivered orders (`delivery_minutes <= 10`) is below target across Mumbai and Bengaluru, and quantify key time, location, category, and weekly bottlenecks.
- **Scope & Definitions:** Analysis covers deduplicated, non-test orders from `orders_clean.csv` / `qc.db`. Primary SLA compliance is measured on `status = 'delivered'` orders using `delivery_minutes <= 10`; late orders are defined as `delivery_minutes > 10`.
- **Files in Repository:** `make_data.py`, `clean.py`, `analysis.py`, `pipeline.py`, `sql/*.sql`, `dashboard_spec.md`, `README.md`.

## A2
Data cleaning (`clean.py`) reconciliation output:

```text
=== DATA RECONCILIATION SUMMARY ===
Raw rows:               20702
Exact duplicates drop: -240
Test rows drop:        -30
Clean rows:             20432
----------------------------------
Cancelled orders:       660
Delivered orders:       19772
Total (Canc + Deliv):   20432
```

- City spelling variations (`Mumbai `, `Bangalore`, `bengaluru`, etc.) are standardized via `left join` with `dark_stores.csv` on `store_id`, bringing in canonical `city` and `cluster`.

## A3
Baseline SQL KPIs (`status = 'delivered'`, `n = 19,772`):

- **Overall:** `19,772` delivered orders, `16,659` on-time (`<= 10` min), `3,113` late (`> 10` min), **84.26%** SLA compliance (`15.74%` late rate).
- **By City:**
  - **Mumbai:** `9,947` delivered, `8,316` on-time, `1,631` late, **83.60%** SLA compliance.
  - **Bengaluru:** `9,825` delivered, `8,343` on-time, `1,482` late, **84.92%** SLA compliance.
- **Weekly (`STRFTIME('%W', order_ts)`):**
  - Week `44` (W1): `4,936` delivered, `666` late, **86.51%** SLA compliance.
  - Week `45` (W2): `4,960` delivered, `718` late, **85.52%** SLA compliance.
  - Week `46` (W3): `4,935` delivered, `803` late, **83.73%** SLA compliance.
  - Week `47` (W4): `4,941` delivered, `926` late, **81.26%** SLA compliance.

## A4
Boundary sensitivity check (`<= 10` min vs `< 10` min on delivered orders):

- **Compliance (`<= 10` min):** `84.26%`
- **Compliance (`< 10` min):** `83.38%`
- **Difference:** `0.87` percentage points (`173` orders have `delivery_minutes == 10`).

## B1
Day-part SLA breakdown (`status = 'delivered'`):

| Day-part | Delivered Orders | Late Orders | Late Rate % | SLA Compliance % |
|---|---:|---:|---:|---:|
| Evening | 8,761 | 2,302 | 26.28% | 73.72% |
| Morning | 3,509 | 274 | 7.81% | 92.19% |
| Midday | 2,570 | 192 | 7.47% | 92.53% |
| Night | 1,884 | 134 | 7.11% | 92.89% |
| Afternoon | 3,048 | 211 | 6.92% | 93.08% |

## B2
Cluster ranking within each city (`DENSE_RANK() OVER (PARTITION BY city ORDER BY late_rate DESC)`, 1 = highest late rate):

- **Bengaluru:**
  1. `Whitefield` — `2,478` delivered, `633` late, **25.54%** late rate (`74.46%` SLA)
  2. `Koramangala` — `2,473` delivered, `289` late, **11.69%** late rate (`88.31%` SLA)
  3. `Indiranagar` — `2,399` delivered, `276` late, **11.50%** late rate (`88.50%` SLA)
  4. `HSR Layout` — `2,475` delivered, `284` late, **11.47%** late rate (`88.53%` SLA)
- **Mumbai:**
  1. `Lower Parel` — `2,534` delivered, `420` late, **16.57%** late rate (`83.43%` SLA)
  2. `Andheri West` — `2,466` delivered, `404` late, **16.38%** late rate (`83.62%` SLA)
  3. `Powai` — `2,460` delivered, `402` late, **16.34%** late rate (`83.66%` SLA)
  4. `Bandra` — `2,487` delivered, `405` late, **16.28%** late rate (`83.72%` SLA)

## B3
Category SLA compliance (weakest first):

1. `Fruits & Vegetables` — `80.07%` SLA (`772` late / `3,874` delivered, `19.93%` late rate)
2. `Ice Cream & Frozen` — `83.07%` SLA (`404` late / `2,387` delivered, `16.93%` late rate)
3. `Personal Care & Household` — `84.82%` SLA (`285` late / `1,877` delivered, `15.18%` late rate)
4. `Grocery & Staples` — `85.56%` SLA (`784` late / `5,429` delivered, `14.44%` late rate)
5. `Dairy & Bakery` — `85.95%` SLA (`409` late / `2,912` delivered, `14.05%` SLA)
6. `Snacks & Beverages` — `86.06%` SLA (`459` late / `3,293` delivered, `13.94%` SLA)

**Weakest 2 Split by City × Evening (`is_evening`):**
- **Fruits & Vegetables:** Worst in `Mumbai` during `Evening` (`41.41%` late rate, `58.59%` SLA, `318` late / `768` delivered), followed by `Bengaluru` `Evening` (`26.23%` late rate, `73.77%` SLA). Non-evening is `84.42%` SLA in Mumbai and `93.61%` SLA in Bengaluru.
- **Ice Cream & Frozen:** Evening late rates are `26.84%` in Bengaluru (`73.16%` SLA) and `24.69%` in Mumbai (`75.31%` SLA), whereas non-evening SLA compliance is `94.63%` in Mumbai and `92.21%` in Bengaluru—showing strong evening/peak concentration rather than uniform non-evening failure.

## B4
Top 3 bottlenecks by excess late orders (`delivered * (segment_late_rate - overall_late_rate)`, overall late rate = `15.74%`):

1. **Day-part — Evening:** `922.6` excess late orders (`n = 8,761`, late rate `26.28%`, `+10.53 pp` vs overall).
2. **Cluster — Bengaluru - Whitefield:** `242.9` excess late orders (`n = 2,478`, late rate `25.54%`, `+9.80 pp` vs overall).
3. **City × Category — Mumbai - Fruits & Vegetables:** `195.1` excess late orders (`n = 1,968`, late rate `25.66%`, `+9.92 pp` vs overall).

## B5
95% Confidence Intervals (`diff ± 1.96 * SE`):

- **Evening vs Overall:** `+10.53 pp` (`95% CI: +9.48 pp to +11.58 pp`, `SE = 0.54 pp`)
- **Bengaluru - Whitefield vs Overall:** `+9.80 pp` (`95% CI: +8.01 pp to +11.59 pp`, `SE = 0.91 pp`)
- **Mumbai - Fruits & Vegetables vs Overall:** `+9.92 pp` (`95% CI: +7.92 pp to +11.91 pp`, `SE = 1.02 pp`)
- **Ice Cream & Frozen (`16.93%`, `n = 2,387`) vs Grocery & Staples (`14.44%`, `n = 5,429`):** Gap is `+2.48 pp` (`95% CI: +0.71 pp to +4.26 pp`, `SE = 0.90 pp`). Because the entire 95% CI is strictly above `0`, `Ice Cream & Frozen` has a statistically significant higher late rate than `Grocery & Staples` in this dataset.

## C1
See `dashboard_spec.md` for the full 5-worksheet specification, global `City` filter, `Top-N` parameter (`3–8`), three data-backed annotations, and `1200 × 768` canvas/refresh details.

## D1
You are a senior data analyst auditing a quick-commerce delivery SLA dataset (`orders_clean.csv` joined with `dark_stores.csv`). Work only from the provided schema and query outputs: `order_id`, `customer_id`, `store_id`, `city`, `cluster`, `category`, `order_ts`, `items`, `order_value`, `distance_km`, `delivery_minutes`, and `status` (`delivered` vs `cancelled`). Define SLA compliance strictly as `delivery_minutes <= 10` and late orders as `delivery_minutes > 10` on `status = 'delivered'` rows only (`n = 19,772`). Never invent columns (such as CSAT, weather, or rider counts) or assume causes not supported by the data. Present findings in concise bullet points with exact counts, percentages to two decimal places, and explicit caveats whenever a claim lacks direct columns or statistical testing.

## D2
Eight errors in the unverified AI draft and why each is wrong:

1. **Mumbai delivered orders count:** Draft claims `10,120` delivered orders in Mumbai; actual `status = 'delivered'` count in Mumbai is `9,947` (`8,316` on-time, `1,631` late).
2. **Non-existent `csat_score` column:** Draft cites a `0.42` correlation with `csat_score`, which does not exist in `orders_raw.csv`, `orders_clean.csv`, or `dark_stores.csv`.
3. **Week 1 to Week 4 drop:** Draft claims a `12.4 percentage-point` drop from Week 1 to Week 4; actual weekly SLA compliance moves from `86.51%` (Week 44) to `81.26%` (Week 47), a drop of `5.25` percentage points.
4. **Rider shortage claim:** Draft attributes evening delays to a rider shortage, but the dataset contains no rider shift, availability, or headcount columns.
5. **Rain / weather claim:** Draft blames Mumbai evening delays on heavy rain, but no weather or rainfall column exists in the data.
6. **Worst cluster in Bengaluru:** Draft names `Koramangala` as Bengaluru's worst cluster; `DENSE_RANK()` shows `Whitefield` is rank 1 worst (`25.54%` late rate, `633` late orders) while `Koramangala` is rank 2 (`11.69%` late rate).
7. **Highest late-rate category:** Draft states `Snacks & Beverages` has the highest late rate; it actually has the lowest late rate (`13.94%`, `86.06%` SLA), whereas `Fruits & Vegetables` has the highest (`19.93%`, `80.07%` SLA).
8. **Boundary rule (`< 10` vs `<= 10`):** Draft treats `< 10` minutes as the SLA rule; SLA compliance is `delivery_minutes <= 10` (`84.26%` vs `83.38%` for `< 10`, a `0.87 pp` difference from `173` orders at exactly `10` minutes).

## D3
Implemented in `pipeline.py` with `clean()`, `check()` (assertions on row counts, exclusions, joins, and delivery minutes), and `summarize()`.

## E1
**Decision Memo — SLA Recovery Plan**

Overall SLA compliance stands at `84.26%` (`3,113` late out of `19,772` delivered orders), with a steady slide from `86.51%` in Week 44 to `81.26%` in Week 47. Three concentrated bottlenecks drive most of the excess lateness: `Evening` (`922.6` excess late orders; `26.28%` late rate), `Bengaluru - Whitefield` (`242.9` excess late orders; `25.54%` late rate), and `Mumbai - Fruits & Vegetables` (`195.1` excess late orders; `25.66%` late rate overall, reaching `41.41%` late in Mumbai evenings).

**Recommendations:**
1. **Evening Peak Prep & Dispatch Wave (18:00–21:59):** Pre-stage high-velocity SKUs and add dedicated evening picking/dispatch capacity during the 18:00–21:59 window. Because evening accounts for `2,302` of the `3,113` late orders (`922.6` above baseline), cutting evening excess late orders by `30%` would eliminate roughly `~277` late orders across the 4-week window.
2. **Bengaluru Whitefield Operational Intervention:** Audit fulfillment and routing in `Whitefield` (`25.54%` late rate vs `11.47%–11.69%` in other Bengaluru clusters). Reducing Whitefield's excess late orders (`242.9`) by `35%` would remove roughly `~85` late orders.
3. **Mumbai Evening Produce Prep Workflow:** Shift `Fruits & Vegetables` sorting, weighing, and pre-packing earlier before `18:00` in Mumbai dark stores to reduce evening prep bottlenecks (`41.41%` late rate in Mumbai evening). Trimming `35%` of `Mumbai - Fruits & Vegetables` excess late orders (`195.1`) would save roughly `~68` late orders.

Combined, these targeted actions address `~430` excess late orders (`~13.8%` of all `3,113` late orders) without overhauling low-latency periods like `Afternoon` (`6.92%` late rate).

## E2
**Store Manager Note: Why Evenings & Produce Get Delayed**

Across all delivered orders, about `84` out of `100` orders reach customers in `10` minutes or less, and `16` run late. However, during the `Evening` rush (`18:00–21:59`), roughly `1 in 4` orders (`26.3%`) goes past `10` minutes, making evenings your toughest window.

Two specific spots need extra attention right now. First, in `Bengaluru - Whitefield`, about `1 in 4` deliveries (`25.5%`) is late—much higher than nearby Bengaluru areas (`~11.5%`). Second, `Fruits & Vegetables` takes longer during busy hours, especially in `Mumbai` evenings where over `4 in 10` orders (`41.4%`) run late.

For your daily shift: get `Fruits & Vegetables` pre-packed before the evening rush starts, keep fast-moving items easy to reach at the front of the dark store, and prioritize evening orders that are close to the `10`-minute mark so fewer cross the line late.

## E3
**Extension X1 — Distance Buckets on Delivered Orders:**

| Distance Bucket (`distance_km`) | Delivered Orders | Late Orders (`> 10m`) | Late Rate % | SLA Compliance % |
|---|---:|---:|---:|---:|
| `<= 1.0 km` | 12,188 | 1,563 | 12.82% | 87.18% |
| `1.0 – 2.0 km` | 5,112 | 946 | 18.51% | 81.49% |
| `> 2.0 km` | 2,472 | 604 | 24.43% | 75.57% |

Late rate rises monotonically with distance (`12.82%` within `1.0 km` to `24.43%` above `2.0 km`), showing longer travel distances compound prep delays.

## E4
**AI-Use Log & Validation Note**

| Task | AI Role | Verification / Edit Made |
|---|---|---|
| A2–B5 & D3 | Generated starter Python/SQL structure | Executed all scripts against `qc.db`/`orders_clean.csv`; verified exact counts (`20,432` clean, `19,772` delivered) and fixed path/formatting issues |
| C1, D1–D2, E1–E3 | Drafted specs, audit points, memos, and X1 table | Cross-checked every figure against `analysis.py` output and removed unsupported claims from the unverified draft |

All numerical claims in this repository were verified directly from local execution of `make_data.py`, `clean.py`, `sql/*.sql`, `analysis.py`, and `pipeline.py`; no external data or unverified AI claims were accepted at face value.