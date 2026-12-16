# Interview Prep: owning this project

A project only helps if you can explain it. This guide walks through every piece in plain English, lists the questions interviewers actually ask, and gives you a 7-day plan to go from "I have the files" to "I can rebuild this from scratch."

## 0. The 60-second pitch (memorise and adapt)

> "I built a retail analytics project end to end. I designed a four-table MySQL database, found and fixed data-quality problems like duplicate order lines and inconsistent customer names, and wrote 12 queries using joins, CTEs and window functions to answer business questions. I summarised the results in a formula-driven Excel workbook that reconciles to the SQL totals, and built a Power BI dashboard on a star schema with DAX measures for year-over-year growth and rolling averages. The main finding was that discounts above 25% turn profit negative, which is concentrated in Furniture tables and Laptops, so I recommended a discount cap on those categories."

## 1. SQL: what each query does and the concept behind it

| Query | Plain-English question | Concept to be able to explain |
|---|---|---|
| Cleaning: duplicates | "Which order lines appear twice?" | `GROUP BY … HAVING COUNT(*) > 1` to find; self-join `DELETE` to remove while keeping the lowest id |
| Cleaning: names | "Fix `  ANIL NAIR ` → `Anil Nair`" | `TRIM`, `SUBSTRING_INDEX`, `UPPER/LOWER`. **Gotcha:** MySQL's default collation is case-*insensitive*, so `name = UPPER(name)` is always true; use `COLLATE utf8mb4_bin` |
| `vw_sales` view | "One clean table for reporting" | Why use a view (reuse, one definition of sales/profit); JOINs across 4 tables |
| Q1 | Headline KPIs | `COUNT(DISTINCT …)`, aggregation |
| Q2 | Year-over-year growth | CTE + `LAG()` window function: compares a row to the previous row without a self-join |
| Q3 | Monthly growth + running total | `SUM() OVER (ORDER BY …)` running total |
| Q4 | Seasonality | Share of total with `SUM(SUM(x)) OVER ()` |
| Q5 | Margin by sub-category | Multi-column `GROUP BY`, margin = profit ÷ sales |
| Q6 | Top 3 products per category | `RANK() OVER (PARTITION BY category …)` |
| Q7 | State ranking | Window `RANK()` after `GROUP BY` |
| Q8 | Does discounting hurt profit? | `CASE` to bucket a numeric column into bands |
| Q9 | Loss-making products at high discount | `WHERE` (filters rows *before* grouping) vs `HAVING` (filters groups *after*) |
| Q10 | Customer segments (RFM) | Multiple CTEs, `NTILE(4)` to score into quartiles |
| Q11 | Pareto (top 20% of customers) | Cumulative window sum, `ROW_NUMBER` |
| Q12 | Repeat rate, shipping speed | Subquery in `FROM`; boolean arithmetic `SUM(x > 1)` |

**Be ready to answer:**
- *WHERE vs HAVING?* WHERE filters rows before aggregation; HAVING filters after.
- *INNER vs LEFT JOIN?* INNER keeps only matches; LEFT keeps all left rows (used in the orphan-key check).
- *RANK vs DENSE_RANK vs ROW_NUMBER?* RANK leaves gaps after ties (1,2,2,4); DENSE_RANK doesn't (1,2,2,3); ROW_NUMBER never ties.
- *CTE vs subquery?* Same result; CTEs are more readable and reusable within a query.
- *Why index `order_date`?* Speeds date-range filters and month grouping.
- *How would you speed up a slow query?* Check `EXPLAIN`, add indexes on join/filter columns, avoid `SELECT *`, filter early.

## 2. Excel: what to explain

- **Everything is a formula**: change `Data` and every sheet updates. `SUMIFS` = sum with multiple conditions; `COUNTIFS`, `AVERAGEIFS` work the same way.
- **Product lookup** uses `INDEX/MATCH`. In current Excel you could use `XLOOKUP`; `INDEX/MATCH` works in every version and can look left.
- **New-order flag** (`=IF(A2<>A1,1,0)`) counts distinct orders cheaply because rows are sorted by order. Counting uniques with `COUNTIF` over 16,000 rows would be very slow.
- **Reconciliation**: the Read Me sheet compares Excel totals with the SQL totals (difference = 0). Mention this: it shows you verify your work.
- *Pivot table question:* "How would you build this as a PivotTable?" → Insert → PivotTable, category in Rows, year in Columns, sum of profit in Values.
- *Absolute vs relative references?* `$A$1` stays fixed when copied; `A1` shifts. Used throughout (e.g. `$E$5:$E$36` in `RANK`).

## 3. Power BI / DAX: what to explain

- **Star schema**: one fact table (sales events) and dimension tables (who/what/when). Relationships are one-to-many, single direction. Faster and less error-prone than one giant flat table.
- **Calculated column vs measure**: a column is computed per row and stored (e.g. `Discount Band`); a measure is computed on the fly for whatever is on screen (e.g. `Total Sales`).
- **Filter context**: the same `Total Sales` measure shows a different number in each bar of a chart because each bar applies a different filter.
- **`CALCULATE`**: changes the filter context. `Sales LY` = `CALCULATE([Total Sales], SAMEPERIODLASTYEAR(...))`.
- **`ALL`**: removes filters; used as the denominator in `Sales % of Total`.
- **Why a separate date table?** Time-intelligence functions need a continuous, marked date table.
- **Power Query vs DAX**: Power Query shapes the data *before* it loads (ETL); DAX calculates *after* it is loaded.
- **Import vs DirectQuery**: Import copies data into Power BI (fast); DirectQuery queries the source live (fresh but slower).

## 4. Business questions interviewers ask about the *results*

- *What is the one thing you'd tell management?* Cap discounts at ~20% on big-ticket Furniture and Laptops; above that they lose money.
- *How reliable is this?* Be upfront: "The data is synthetic, so I used the project to demonstrate method. The same approach applies to a real data set."
- *What would you do next?* Predict churn for the "at risk" RFM segment; add stored procedures; row-level security by region.
- *What was the hardest part / what went wrong?* A good true answer from this project: the name-cleaning check flagged every row at first, because MySQL's default comparison ignores case. Fixing it with `COLLATE utf8mb4_bin` is a real debugging story.

## 5. Being straightforward about how the project came together

Say plainly what you did yourself: you studied it, rebuilt the queries, built the Power BI dashboard yourself, and you can modify it live. If asked whether you used AI assistance, answer honestly; interviewers increasingly expect it and care far more that you understand the result. The safest standard is: **never claim a skill in an interview that you can't demonstrate on the spot.** The plan below is how you make every line of your resume true.

## 6. Seven-day plan: from files to fluency

| Day | Focus | Do this |
|---|---|---|
| 1 | SQL basics | Install MySQL + Workbench. Run `01_schema_and_load.sql`. Practise `SELECT`, `WHERE`, `ORDER BY`, `GROUP BY` on the tables (30 extra queries of your own). |
| 2 | Joins & cleaning | Re-write the `vw_sales` view from memory. Repeat the duplicate and name-cleaning steps. Practise INNER/LEFT JOIN on `orders` ↔ `customers`. |
| 3 | Window functions | Rewrite Q2, Q3, Q6 without looking. Then change them (e.g. top 5 instead of top 3; quarterly instead of monthly). |
| 4 | CTEs & advanced | Q10 (RFM) and Q11 (Pareto): explain every line aloud. Do 10 SQL interview problems on window functions (LeetCode / HackerRank). |
| 5 | Excel | Rebuild one sheet (e.g. Category Analysis) from scratch with `SUMIFS`. Build a PivotTable on `Data` and match the totals. |
| 6 | Power BI | Follow `powerbi/BUILD_GUIDE.md` and build the dashboard yourself. Check your numbers against the validation table. |
| 7 | Rehearse | Record yourself giving the 60-second pitch and walking through one query, one DAX measure, and one chart. Update the README screenshots. Fix anything you couldn't explain. |

When the plan is done, you will have built this project, not just downloaded it, and you can say so honestly.
