# Dashboard Specification — Quick-Commerce Delivery SLA Diagnostic

## Canvas & Refresh Cadence
- **Canvas Size:** 1200 × 768 px (Desktop dashboard layout)
- **Data Scope:** Delivered orders (`status = 'delivered'`, n = 19,772) where SLA compliance = `delivery_minutes <= 10` and late order = `delivery_minutes > 10`
- **Refresh Frequency:** Daily batch refresh (after daily order/dark-store ETL completes)

## Global Controls & Parameters
- **City Filter (Global):** All | Mumbai | Bengaluru
- **Top-N Parameter:** Integer slider/input from `3` to `8` (default: `5`) controlling top ranked bottleneck segments shown in ranked/filtered views

## Worksheets Specification

### 1. KPI Summary Cards
- **Columns:** Measure Names (Delivered Orders, On-Time Orders, Late Orders, SLA Compliance %)
- **Rows:** KPI Cards (single-row / card grid)
- **Marks:** Text / Big Number KPIs
- **Filters:** Global City Filter
- **Baseline Values (All Cities):**
  - Delivered Orders: `19,772`
  - On-Time Orders (`<= 10 min`): `16,659`
  - Late Orders (`> 10 min`): `3,113`
  - SLA Compliance: `84.26%` (Late Rate: `15.74%`)

### 2. Weekly SLA Compliance Trend
- **Columns:** Week (`STRFTIME('%W', order_ts)`, Weeks 44–47 / assignment Weeks 1–4)
- **Rows:** SLA Compliance % (`<= 10 min`)
- **Marks:** Line with markers + data labels
- **Filters:** Global City Filter
- **Observed Values (All Cities):**
  - Week 44 (W1): `86.51%` (666 late / 4,936 delivered)
  - Week 45 (W2): `85.52%` (718 late / 4,960 delivered)
  - Week 46 (W3): `83.73%` (803 late / 4,935 delivered)
  - Week 47 (W4): `81.26%` (926 late / 4,941 delivered)

### 3. Day-part × City SLA / Late Comparison
- **Columns:** Day-part (`Morning`, `Midday`, `Afternoon`, `Evening`, `Night`)
- **Rows:** SLA Compliance % / Late Rate %
- **Marks:** Grouped / Stacked Bar chart colored by City (`Mumbai` vs `Bengaluru`)
- **Filters:** Global City Filter

### 4. Cluster Worst-to-Best Rank Table
- **Columns:** City, Cluster, Delivered Orders, Late Orders, Late Rate %, SLA Compliance %, Worst-to-Best Rank (`DENSE_RANK() OVER (PARTITION BY city ORDER BY late_rate DESC)`)
- **Rows:** Ranked clusters (filtered/capped by Top-N parameter `3–8` when viewing top bottlenecks, or all 8 clusters when viewing full table)
- **Marks:** Table / Highlighted bar table sorted by `worst_to_best_rank ASC`
- **Filters:** Global City Filter, Top-N Parameter (`3–8`)

### 5. Category × Evening Heatmap
- **Columns:** Evening Flag (`Evening` 18:00–21:59 vs `Non-Evening`)
- **Rows:** Product Category (`category`)
- **Marks:** Square Heatmap colored by Late Rate % / SLA Compliance % with numeric text labels
- **Filters:** Global City Filter

## Data-Backed Annotations
1. **Weekly Degradation (-5.25 pp):** Overall SLA compliance falls steadily from `86.51%` in Week 44 to `81.26%` in Week 47 as late orders rise from `666` to `926`.
2. **City Gap (Mumbai vs Bengaluru):** Mumbai (`83.60%` compliance, `1,631` late orders) trails Bengaluru (`84.92%` compliance, `1,482` late orders) by `1.32 pp`.
3. **10-Minute Boundary Sensitivity:** Using `< 10` minutes instead of `<= 10` minutes changes compliance because exact `10`-minute deliveries count as on-time under the SLA definition (`<= 10` min).