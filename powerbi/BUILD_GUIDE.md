# Power BI Build Guide (≈ 2–3 hours)

This guide turns the prepared data and DAX in this folder into a finished 2-page dashboard.
**Power BI Desktop is Windows-only** (free from the Microsoft Store). Mac users: use a Windows VM, or Power BI Service (browser) for a lighter version.

Files you need (all in this folder):

| File | Purpose |
|---|---|
| `data/fact_sales.csv` | Fact table – one row per order line (16,064 rows) |
| `data/dim_customer.csv` | Customer dimension (1,200 rows) |
| `data/dim_product.csv` | Product dimension (32 rows) |
| `measures.dax` | Calendar table, calculated columns, all measures |
| `retail_theme.json` | Colour theme (View → Themes → Browse for themes) |

> **Option B – live from MySQL:** Get Data → MySQL database → server `localhost`, database `retail_analytics` → load `vw_sales`, `customers`, `products`. (You'll need the MySQL connector installed. The CSV route above is simpler and gives identical numbers.)

---

## Step 1 – Load the data (15 min)

1. Home → **Get Data → Text/CSV** → load all three CSVs. Click **Transform Data** (Power Query) before loading.
2. In Power Query, check data types:
   - `fact_sales[order_date]`, `[ship_date]` → **Date**
   - `fact_sales[sales]`, `[cost]`, `[profit]`, `[discount]` → **Decimal number**
   - `fact_sales[quantity]` → **Whole number**
   - `dim_customer[signup_date]` → **Date**
3. **Close & Apply.**

*Interview talking point:* Power Query is the ETL layer; every step is recorded and replayable.

## Step 2 – Build the data model (20 min)

1. Create the calendar: Modeling → **New table** → paste `dim_date` from `measures.dax`. Then Table tools → **Mark as date table** → column `Date`. Sort `Month` by `Month No`.
2. Open **Model view** and create these relationships (drag column to column). All should be **many-to-one, single direction**:

```
dim_customer[customer_id] 1 ───< * fact_sales[customer_id]
dim_product[product_id]   1 ───< * fact_sales[product_id]
dim_date[Date]            1 ───< * fact_sales[order_date]
```

   This layout is called a **star schema**: one central fact table surrounded by dimension tables.
3. Add the calculated columns `Discount Band` and `Discount Band Sort` to `fact_sales`; set *Sort by column* on `Discount Band`.
4. Hide the key columns in the report view (`customer_id`, `product_id` in the fact table) so users only see clean fields.

## Step 3 – Create the measures (20 min)

Create a blank table (`Home → Enter data`, name it `_Measures`) and add each measure from `measures.dax` via **New measure**.
Paste them **one at a time** (Power BI accepts one definition per box).

Format them: `Total Sales/Profit/Cost` → Currency (₹, 0 decimals) · `Profit Margin %`, `Sales YoY %`, `Avg Discount %` → Percentage (1 decimal).

## Step 4 – Page 1: "Executive Overview" (45 min)

Import the theme first (View → Themes → Browse for themes → `retail_theme.json`). Canvas 16:9.

```
┌────────────────────────────────────────────────────────────────────┐
│  Retail Sales – Executive Overview                    [Year slicer]│
├────────┬────────┬────────┬────────┬─────────────────────────────────┤
│ Sales  │ Profit │ Margin │ Orders │  [Region slicer]  [Category]    │
│ card   │ card   │ card   │ card   │                                 │
├────────┴────────┴────────┴────────┴─────────────────────────────────┤
│  Line: Total Sales + Sales LY by Month (dim_date[Year-Month])        │
├──────────────────────────────┬───────────────────────────────────────┤
│ Bar: Sales by Region         │ Clustered bar: Profit Margin % by     │
│ (colour by Category)         │ Sub-category (sorted ascending)       │
└──────────────────────────────┴───────────────────────────────────────┘
```

| Visual | Fields |
|---|---|
| 4 KPI **cards** | `Total Sales`, `Total Profit`, `Profit Margin %`, `Total Orders` |
| **Line chart** | X: `dim_date[Year-Month]` · Y: `Total Sales`, `Sales LY` |
| **Stacked column** | X: `dim_customer[region]` · Y: `Total Sales` · Legend: `dim_product[category]` |
| **Bar chart** | Y: `dim_product[sub_category]` · X: `Profit Margin %` (sort ascending) |
| **Slicers** | `dim_date[Year]` (tile style), `dim_customer[region]`, `dim_product[category]` |

Tips: turn on **Edit interactions** so slicers don't filter the cards you want fixed; use **Format → Cell elements → Data bars** in any table.

## Step 5 – Page 2: "Profit & Discount Analysis" (40 min)

| Visual | Fields | What it shows |
|---|---|---|
| **Column chart** | X: `Discount Band` · Y: `Profit Margin %` | Margin collapses as discounts deepen (the key insight) |
| **Table** | `product_name`, `category`, `Total Sales`, `Profit Margin %`, `Avg Discount %`, `Product Sales Rank` | Add conditional formatting on margin using `Margin Colour` (Font color → Format style: Field value) |
| **Scatter chart** | X: `Avg Discount %` · Y: `Profit Margin %` · Details: `product_name` · Size: `Total Sales` | Shows which products are over-discounted |
| **Decomposition tree** | Analyze: `Total Profit` · Explain by: `category`, `sub_category`, `region` | Interactive drill-down |
| **Slicers** | `dim_date[Year]`, `dim_customer[segment]` | |

Add a **text box** headline: *"Discounts of 25%+ turn profit negative"* — dashboards should state the takeaway.

Optional Page 3 ("Customers"): `Active Customers`, `Repeat Customer %`, a top-10 customers bar (Top N filter on `customer_name` by `Total Sales`), and a map of `state`.

## Step 6 – Polish and publish (20 min)

- Consistent alignment (Format → Align), titles on every visual, no default chart titles like "Sum of sales by…".
- Add a **bookmark + button** to switch between pages, and a **Tooltip** page if time allows.
- Save as `Retail_Sales_Dashboard.pbix` in this folder.
- Take screenshots of both pages → save as `docs/dashboard_page1.png` and `docs/dashboard_page2.png` (the README links to them).
- Optional: **Publish to web** only works with a work/school account; screenshots are enough for GitHub.

---

## ✅ Validation checklist – your numbers must match

If your visuals show different values, a relationship or data type is wrong. These values were computed independently in SQL and Excel.

| Check (no slicers applied) | Expected |
|---|---|
| Total Sales | ₹71,828,092 (≈ 71.83 M) |
| Total Profit | ₹17,398,815 (≈ 17.40 M) |
| Profit Margin % | 24.2% |
| Total Orders / Active Customers | 9,000 / 1,185 |
| Avg Order Value | ₹7,981 |
| Sales by year | 2023: 19.64 M · 2024: 24.58 M · 2025: 27.61 M |
| Sales YoY % | 2024: 25.1% · 2025: 12.4% |
| Sales by region | South 24.34 M · West 20.73 M · North 16.68 M · East 10.07 M |
| Sales / Profit by category | Technology 33.18 M / 7.58 M · Furniture 25.32 M / 4.50 M · Office Supplies 13.32 M / 5.31 M |
| Margin by discount band | 0%: 30.4% · 5-10%: 23.4% · 15-20%: 9.6% · 25%+: −3.9% |
| Sales Rolling 3M (Year = All, last month Dec-2025) | ≈ 8.73 M |
| Sales YTD (Dec-2025) | ≈ 27.61 M |
| Product Sales Rank #1 | Laptop Ultrabook |

## Common problems

| Symptom | Likely cause |
|---|---|
| `Sales LY` / YTD show blanks | `dim_date` isn't marked as a date table, or the relationship uses a text column |
| Totals too high | A relationship is many-to-many or bi-directional; set to single-direction one-to-many |
| Months sort alphabetically | Set *Sort by column* → `Month No` |
| Dates imported as text | Change type in Power Query, not just in the report view |
