"""
Builds excel/Retail_Sales_Analysis.xlsx from data/clean/sales_flat.csv
(the cleaned output of the MySQL view vw_sales).

Everything on the analysis sheets is a live formula (SUMIFS, COUNTIFS, AVERAGEIFS,
INDEX/MATCH, RANK) pointing at the 'Data' sheet, so the workbook recalculates if the data changes.
"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

df = pd.read_csv("data/clean/sales_flat.csv", parse_dates=["order_date"])
products = pd.read_csv("data/clean/products_clean.csv")
N = len(df)
LAST = N + 1  # last data row on Data sheet

# ------------------------------------------------------------------ styles
FONT = "Arial"
f_base = Font(name=FONT, size=10)
f_bold = Font(name=FONT, size=10, bold=True)
f_title = Font(name=FONT, size=16, bold=True, color="1F3864")
f_sub = Font(name=FONT, size=9, italic=True, color="595959")
f_hdr = Font(name=FONT, size=10, bold=True, color="FFFFFF")
f_input = Font(name=FONT, size=10, color="0000FF")          # blue = hard-coded input
f_link = Font(name=FONT, size=10, color="008000")           # green = link to another sheet
fill_hdr = PatternFill("solid", fgColor="1F3864")
fill_kpi = PatternFill("solid", fgColor="DDEBF7")
fill_key = PatternFill("solid", fgColor="FFFF00")           # yellow = cell the user can change
thin = Side(style="thin", color="BFBFBF")
box = Border(left=thin, right=thin, top=thin, bottom=thin)

NUM = '#,##0;(#,##0);"-"'
CUR = '"₹"#,##0;("₹"#,##0);"-"'
PCT = '0.0%;(0.0%);"-"'

wb = Workbook()


def rng(col):
    return f"Data!${col}$2:${col}${LAST}"


R = dict(order_id="A", year="C", month="D", ym="E", segment="G", region="H", state="I", cat="J", sub="K",
         prod="L", qty="M", disc="N", band="O", sales="P", cost="Q", profit="R", flag="S")


def header(ws, row, labels, col=1):
    for i, lab in enumerate(labels):
        c = ws.cell(row=row, column=col + i, value=lab)
        c.font, c.fill, c.border = f_hdr, fill_hdr, box
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def style_range(ws, ref, fmt=None, font=f_base, border=True):
    for row in ws[ref]:
        for c in row:
            c.font = font
            if fmt:
                c.number_format = fmt
            if border:
                c.border = box


def title(ws, text, sub):
    ws["A1"], ws["A1"].font = text, f_title
    ws["A2"], ws["A2"].font = sub, f_sub
    ws.sheet_view.showGridLines = False


def finish_chart(ch, w=16, h=8):
    ch.width, ch.height = w, h
    ch.roundedCorners = False
    if ch.legend is not None:
        ch.legend.overlay = False
    if ch.title is not None:
        ch.title.overlay = False
    ch.x_axis.delete = False
    ch.y_axis.delete = False


# ================================================================== DATA sheet
wsD = wb.active
wsD.title = "Data"
cols = ["order_id", "order_date", "order_year", "order_month", "year_month", "customer_id", "segment", "region",
        "state", "category", "sub_category", "product_name", "quantity", "discount", "discount_band",
        "sales", "cost", "profit", "new_order_flag"]
header(wsD, 1, cols)
out = df[["order_id", "order_date", "order_year", "order_month", "year_month_key", "customer_id", "segment",
          "region", "state", "category", "sub_category", "product_name", "quantity", "discount"]]
for i, rec in enumerate(out.itertuples(index=False), start=2):
    for j, v in enumerate(rec, start=1):
        wsD.cell(row=i, column=j, value=v.to_pydatetime().date() if j == 2 else v)
    # discount band (formula, same bands as the SQL CASE in Q8)
    wsD.cell(row=i, column=15, value=f'=IF(N{i}=0,"0%  (no discount)",IF(N{i}<=0.1,"5-10%",IF(N{i}<=0.2,"15-20%","25%+")))')
    wsD.cell(row=i, column=16, value=float(df.at[i - 2, "sales"]))
    wsD.cell(row=i, column=17, value=float(df.at[i - 2, "cost"]))
    wsD.cell(row=i, column=18, value=f"=P{i}-Q{i}")                       # profit = sales - cost
    wsD.cell(row=i, column=19, value=f"=IF(A{i}<>A{i-1},1,0)")            # 1 on first line of each order (rows are sorted by order)
for r in wsD.iter_rows(min_row=2, max_row=LAST):
    for c in r:
        c.font = f_base
    r[1].number_format = "yyyy-mm-dd"
    r[13].number_format = "0%"
    for k in (15, 16, 17):
        r[k].number_format = "#,##0.00"
for i, w in enumerate([11, 12, 11, 12, 12, 12, 13, 9, 16, 16, 14, 26, 9, 10, 18, 12, 12, 12, 14], start=1):
    wsD.column_dimensions[get_column_letter(i)].width = w
wsD.freeze_panes = "A2"
wsD.auto_filter.ref = f"A1:S{LAST}"

# ================================================================== PRODUCT ANALYSIS
wsP = wb.create_sheet("Product Analysis")
title(wsP, "Product Analysis", "All figures are formulas on the Data sheet. Unit price is an input copied from products.csv (blue).")
header(wsP, 4, ["Product", "Category", "Unit Price (₹)", "Units Sold", "Sales (₹)", "Profit (₹)", "Margin %", "Avg Discount %", "Sales Rank"])
prods = products.sort_values(["category", "product_name"]).reset_index(drop=True)
P0, P1 = 5, 5 + len(prods) - 1
for i, p in prods.iterrows():
    r = P0 + i
    wsP.cell(r, 1, p["product_name"])
    wsP.cell(r, 2, p["category"])
    wsP.cell(r, 3, float(p["unit_price"])).font = f_input
    wsP.cell(r, 4, f'=SUMIFS({rng(R["qty"])},{rng(R["prod"])},$A{r})')
    wsP.cell(r, 5, f'=SUMIFS({rng(R["sales"])},{rng(R["prod"])},$A{r})')
    wsP.cell(r, 6, f'=SUMIFS({rng(R["profit"])},{rng(R["prod"])},$A{r})')
    wsP.cell(r, 7, f"=IFERROR(F{r}/E{r},0)")
    wsP.cell(r, 8, f'=IFERROR(AVERAGEIFS({rng(R["disc"])},{rng(R["prod"])},$A{r}),0)')
    wsP.cell(r, 9, f"=RANK(E{r},$E${P0}:$E${P1})")
tr = P1 + 1
wsP.cell(tr, 1, "Total").font = f_bold
for col in (4, 5, 6):
    L = get_column_letter(col)
    wsP.cell(tr, col, f"=SUM({L}{P0}:{L}{P1})").font = f_bold
wsP.cell(tr, 7, f"=IFERROR(F{tr}/E{tr},0)").font = f_bold
style_range(wsP, f"A{P0}:I{tr}")
for col, fmt in zip("CDEFGH", [CUR, NUM, CUR, CUR, PCT, PCT]):
    for r in range(P0, tr + 1):
        wsP[f"{col}{r}"].number_format = fmt
for r in range(P0, P1 + 1):
    wsP[f"C{r}"].font = f_input
for c in "ABCDEFGHI":
    wsP[f"{c}{tr}"].font = f_bold
wsP.conditional_formatting.add(f"G{P0}:G{P1}", ColorScaleRule(start_type="min", start_color="F8696B", mid_type="percentile", mid_value=50, mid_color="FFEB84", end_type="max", end_color="63BE7B"))
for i, w in enumerate([26, 16, 14, 12, 16, 16, 11, 14, 11], start=1):
    wsP.column_dimensions[get_column_letter(i)].width = w
wsP.freeze_panes = "A5"
wsP.cell(tr + 2, 1, "Margin colour scale: red = lowest margin, green = highest. Avg Discount = simple average across order lines.").font = f_sub

# ================================================================== DASHBOARD
ws = wb.create_sheet("Dashboard", 0)
title(ws, "Retail Sales Analysis – Dashboard", "Source: MySQL view vw_sales (cleaned). Synthetic dataset, Jan 2023 – Dec 2025. Currency: INR (₹).")
years = [2023, 2024, 2025]
header(ws, 4, ["Metric"] + years + ["All Years"])
for c in range(2, 5):
    ws.cell(4, c).number_format = "0"
metrics = [
    ("Total Sales (₹)", lambda L: f'=SUMIFS({rng(R["sales"])},{rng(R["year"])},{L}$4)', CUR),
    ("Total Profit (₹)", lambda L: f'=SUMIFS({rng(R["profit"])},{rng(R["year"])},{L}$4)', CUR),
    ("Profit Margin %", lambda L: f"=IFERROR({L}6/{L}5,0)", PCT),
    ("Orders", lambda L: f'=SUMIFS({rng(R["flag"])},{rng(R["year"])},{L}$4)', NUM),
    ("Avg Order Value (₹)", lambda L: f"=IFERROR({L}5/{L}8,0)", CUR),
    ("Units Sold", lambda L: f'=SUMIFS({rng(R["qty"])},{rng(R["year"])},{L}$4)', NUM),
]
for i, (lab, fn, fmt) in enumerate(metrics):
    r = 5 + i
    ws.cell(r, 1, lab).font = f_bold
    for c in (2, 3, 4):
        ws.cell(r, c, fn(get_column_letter(c))).number_format = fmt
    # All-years column
    if lab in ("Total Sales (₹)", "Total Profit (₹)", "Orders", "Units Sold"):
        ws.cell(r, 5, f"=SUM(B{r}:D{r})")
    else:
        ws.cell(r, 5, fn("E"))
    ws.cell(r, 5).number_format = fmt
ws.cell(11, 1, "Sales Growth YoY %").font = f_bold
ws.cell(11, 2, "n/a")
ws.cell(11, 3, "=IFERROR(C5/B5-1,0)")
ws.cell(11, 4, "=IFERROR(D5/C5-1,0)")
for c in (3, 4):
    ws.cell(11, c).number_format = PCT
style_range(ws, "A5:E11")
for r in range(5, 12):
    ws.cell(r, 1).font = f_bold
    ws.cell(r, 1).fill = fill_kpi
ws["B11"].alignment = Alignment(horizontal="right")

# ---- product lookup (INDEX / MATCH)
ws["A13"], ws["A13"].font = "Product Lookup (pick a product from the yellow cell)", Font(name=FONT, size=11, bold=True, color="1F3864")
ws["A14"], ws["A14"].font = "Select product:", f_bold
ws["B14"] = prods.loc[prods["product_name"] == "Laptop Ultrabook", "product_name"].iloc[0]
ws["B14"].font, ws["B14"].fill, ws["B14"].border = f_input, fill_key, box
ws.merge_cells("B14:C14")
dv = DataValidation(type="list", formula1=f"='Product Analysis'!$A${P0}:$A${P1}", allow_blank=False)
ws.add_data_validation(dv)
dv.add("B14")
look = [("Category", "B", None), ("Unit Price (₹)", "C", CUR), ("Units Sold", "D", NUM), ("Sales (₹)", "E", CUR),
        ("Profit (₹)", "F", CUR), ("Margin %", "G", PCT), ("Avg Discount %", "H", PCT), ("Sales Rank (of 32)", "I", "0")]
for i, (lab, col, fmt) in enumerate(look):
    r = 15 + i
    ws.cell(r, 1, lab).font = f_bold
    c = ws.cell(r, 2, f"=INDEX('Product Analysis'!${col}${P0}:${col}${P1},MATCH($B$14,'Product Analysis'!$A${P0}:$A${P1},0))")
    c.font = f_link
    if fmt:
        c.number_format = fmt
    c.alignment = Alignment(horizontal="right")
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
style_range(ws, "A15:C22", border=True)
for r in range(15, 23):
    ws.cell(r, 1).font = f_bold
    ws.cell(r, 2).font = f_link
    ws.cell(r, 1).fill = fill_kpi

# ---- key findings (static text, reflects this dataset)
ws["A24"], ws["A24"].font = "Key findings (from SQL analysis of this dataset)", Font(name=FONT, size=11, bold=True, color="1F3864")
findings = [
    "1. Sales grew 25.1% in 2024 and 12.4% in 2025; Oct–Dec is the peak (about 32% of annual sales).",
    "2. Discounts of 25%+ push margin to -3.9%, versus 30.4% on undiscounted lines (see Discount Impact sheet).",
    "3. Furniture Tables (10.6%) and Laptops (12.6%) have the thinnest margins; Art supplies lead at 51.7%.",
    "4. The top 20% of customers generate 54% of sales (Pareto analysis, SQL Q11).",
]
for i, t in enumerate(findings):
    ws.cell(25 + i, 1, t).font = f_base

# ---- chart: sales & profit by year
ch = BarChart()
ch.type, ch.title = "col", "Sales and Profit by Year (₹)"
ch.add_data(Reference(ws, min_col=1, max_col=4, min_row=5, max_row=6), from_rows=True, titles_from_data=True)
ch.set_categories(Reference(ws, min_col=2, max_col=4, min_row=4))
ch.y_axis.title, ch.y_axis.numFmt = "₹", '#,##0,,"M"'
finish_chart(ch, 15, 8)
ws.add_chart(ch, "G4")
for i, w in enumerate([30, 16, 16, 16, 16], start=1):
    ws.column_dimensions[get_column_letter(i)].width = w

# ================================================================== MONTHLY TREND
wsM = wb.create_sheet("Monthly Trend")
title(wsM, "Monthly Trend", "SUMIFS on year_month. MoM % and cumulative are formulas (equivalent to SQL Q3's LAG and running SUM).")
header(wsM, 4, ["Month", "Sales (₹)", "Profit (₹)", "MoM Growth %", "Cumulative Sales (₹)"])
months = [f"{y}-{m:02d}" for y in years for m in range(1, 13)]
for i, ym in enumerate(months):
    r = 5 + i
    wsM.cell(r, 1, ym)
    wsM.cell(r, 2, f'=SUMIFS({rng(R["sales"])},{rng(R["ym"])},$A{r})')
    wsM.cell(r, 3, f'=SUMIFS({rng(R["profit"])},{rng(R["ym"])},$A{r})')
    wsM.cell(r, 4, "n/a" if i == 0 else f"=IFERROR(B{r}/B{r-1}-1,0)")
    wsM.cell(r, 5, f"=SUM($B$5:B{r})")
M1 = 5 + len(months) - 1
style_range(wsM, f"A5:E{M1}")
for r in range(5, M1 + 1):
    wsM[f"B{r}"].number_format = CUR
    wsM[f"C{r}"].number_format = CUR
    wsM[f"D{r}"].number_format = PCT
    wsM[f"E{r}"].number_format = CUR
    wsM[f"D{r}"].alignment = Alignment(horizontal="right")
wsM.conditional_formatting.add(f"D6:D{M1}", CellIsRule(operator="lessThan", formula=["0"], font=Font(name=FONT, size=10, color="C00000")))
lc = LineChart()
lc.title = "Monthly Sales (₹)"
lc.add_data(Reference(wsM, min_col=2, min_row=4, max_row=M1), titles_from_data=True)
lc.set_categories(Reference(wsM, min_col=1, min_row=5, max_row=M1))
lc.y_axis.numFmt = '#,##0.0,,"M"'
lc.legend = None
finish_chart(lc, 20, 9)
wsM.add_chart(lc, "G4")
for i, w in enumerate([12, 16, 16, 15, 20], start=1):
    wsM.column_dimensions[get_column_letter(i)].width = w
wsM.freeze_panes = "A5"

# ================================================================== CATEGORY ANALYSIS
wsC = wb.create_sheet("Category Analysis")
title(wsC, "Category & Sub-Category Profitability", "Equivalent to SQL Q5. SUMIFS with two criteria; margin colour scale highlights weak spots.")
header(wsC, 4, ["Category", "Sub-Category", "Sales (₹)", "Profit (₹)", "Margin %", "Share of Sales %"])
subs = products[["category", "sub_category"]].drop_duplicates().sort_values(["category", "sub_category"]).values.tolist()
C0 = 5
for i, (cat, sub) in enumerate(subs):
    r = C0 + i
    wsC.cell(r, 1, cat)
    wsC.cell(r, 2, sub)
    wsC.cell(r, 3, f'=SUMIFS({rng(R["sales"])},{rng(R["cat"])},$A{r},{rng(R["sub"])},$B{r})')
    wsC.cell(r, 4, f'=SUMIFS({rng(R["profit"])},{rng(R["cat"])},$A{r},{rng(R["sub"])},$B{r})')
    wsC.cell(r, 5, f"=IFERROR(D{r}/C{r},0)")
C1 = C0 + len(subs) - 1
for r in range(C0, C1 + 1):
    wsC.cell(r, 6, f"=IFERROR(C{r}/$C${C1+1},0)")
tr = C1 + 1
wsC.cell(tr, 1, "Total")
wsC.cell(tr, 3, f"=SUM(C{C0}:C{C1})")
wsC.cell(tr, 4, f"=SUM(D{C0}:D{C1})")
wsC.cell(tr, 5, f"=IFERROR(D{tr}/C{tr},0)")
wsC.cell(tr, 6, f"=SUM(F{C0}:F{C1})")
style_range(wsC, f"A{C0}:F{tr}")
for r in range(C0, tr + 1):
    for col, fmt in zip("CDEF", [CUR, CUR, PCT, PCT]):
        wsC[f"{col}{r}"].number_format = fmt
for c in "ABCDEF":
    wsC[f"{c}{tr}"].font = f_bold
wsC.conditional_formatting.add(f"E{C0}:E{C1}", ColorScaleRule(start_type="min", start_color="F8696B", mid_type="percentile", mid_value=50, mid_color="FFEB84", end_type="max", end_color="63BE7B"))
bc = BarChart()
bc.type, bc.title = "bar", "Profit Margin % by Sub-Category"
bc.add_data(Reference(wsC, min_col=5, min_row=4, max_row=C1), titles_from_data=True)
bc.set_categories(Reference(wsC, min_col=2, min_row=C0, max_row=C1))
bc.legend = None
bc.y_axis.numFmt = "0%"
finish_chart(bc, 16, 9)
wsC.add_chart(bc, "H4")
for i, w in enumerate([18, 16, 16, 16, 11, 16], start=1):
    wsC.column_dimensions[get_column_letter(i)].width = w
wsC.freeze_panes = "A5"

# ================================================================== REGION ANALYSIS
wsR = wb.create_sheet("Region Analysis")
title(wsR, "Region & State Performance", "Region × Year matrix (SUMIFS) and state ranking (RANK). Equivalent to SQL Q7.")
header(wsR, 4, ["Region"] + years + ["Total Sales (₹)", "Profit (₹)", "Margin %"])
for c in range(2, 5):
    wsR.cell(4, c).number_format = "0"
regions = ["South", "West", "North", "East"]
for i, reg in enumerate(regions):
    r = 5 + i
    wsR.cell(r, 1, reg)
    for c in (2, 3, 4):
        L = get_column_letter(c)
        wsR.cell(r, c, f'=SUMIFS({rng(R["sales"])},{rng(R["region"])},$A{r},{rng(R["year"])},{L}$4)')
    wsR.cell(r, 5, f"=SUM(B{r}:D{r})")
    wsR.cell(r, 6, f'=SUMIFS({rng(R["profit"])},{rng(R["region"])},$A{r})')
    wsR.cell(r, 7, f"=IFERROR(F{r}/E{r},0)")
wsR.cell(9, 1, "Total")
for c in range(2, 7):
    L = get_column_letter(c)
    wsR.cell(9, c, f"=SUM({L}5:{L}8)")
wsR.cell(9, 7, "=IFERROR(F9/E9,0)")
style_range(wsR, "A5:G9")
for r in range(5, 10):
    for c in "BCDEF":
        wsR[f"{c}{r}"].number_format = CUR
    wsR[f"G{r}"].number_format = PCT
for c in "ABCDEFG":
    wsR[f"{c}9"].font = f_bold

wsR["A12"], wsR["A12"].font = "State ranking", Font(name=FONT, size=11, bold=True, color="1F3864")
header(wsR, 13, ["State", "Region", "Sales (₹)", "Profit (₹)", "Margin %", "Sales Rank"])
st = df[["state", "region"]].drop_duplicates().sort_values(["region", "state"]).values.tolist()
S0 = 14
for i, (s, reg) in enumerate(st):
    r = S0 + i
    wsR.cell(r, 1, s)
    wsR.cell(r, 2, reg)
    wsR.cell(r, 3, f'=SUMIFS({rng(R["sales"])},{rng(R["state"])},$A{r})')
    wsR.cell(r, 4, f'=SUMIFS({rng(R["profit"])},{rng(R["state"])},$A{r})')
    wsR.cell(r, 5, f"=IFERROR(D{r}/C{r},0)")
S1 = S0 + len(st) - 1
for r in range(S0, S1 + 1):
    wsR.cell(r, 6, f"=RANK(C{r},$C${S0}:$C${S1})")
style_range(wsR, f"A{S0}:F{S1}")
for r in range(S0, S1 + 1):
    wsR[f"C{r}"].number_format = CUR
    wsR[f"D{r}"].number_format = CUR
    wsR[f"E{r}"].number_format = PCT
wsR.conditional_formatting.add(f"E{S0}:E{S1}", ColorScaleRule(start_type="min", start_color="F8696B", mid_type="percentile", mid_value=50, mid_color="FFEB84", end_type="max", end_color="63BE7B"))
rc = BarChart()
rc.type, rc.grouping, rc.overlap, rc.title = "col", "stacked", 100, "Sales by Region and Year (₹)"
rc.add_data(Reference(wsR, min_col=2, max_col=4, min_row=4, max_row=8), titles_from_data=True)
rc.set_categories(Reference(wsR, min_col=1, min_row=5, max_row=8))
rc.y_axis.numFmt = '#,##0,,"M"'
finish_chart(rc, 15, 8)
wsR.add_chart(rc, "I4")
for i, w in enumerate([18, 14, 16, 16, 16, 14, 11], start=1):
    wsR.column_dimensions[get_column_letter(i)].width = w

# ================================================================== DISCOUNT IMPACT
wsX = wb.create_sheet("Discount Impact")
title(wsX, "Discount Impact on Profit", "Equivalent to SQL Q8. Bands come from the formula in Data!O (IF). COUNTIFS / SUMIFS by band.")
header(wsX, 4, ["Discount Band", "Order Lines", "Sales (₹)", "Profit (₹)", "Margin %"])
bands = ["0%  (no discount)", "5-10%", "15-20%", "25%+"]
for i, b in enumerate(bands):
    r = 5 + i
    wsX.cell(r, 1, b)
    wsX.cell(r, 2, f'=COUNTIFS({rng(R["band"])},$A{r})')
    wsX.cell(r, 3, f'=SUMIFS({rng(R["sales"])},{rng(R["band"])},$A{r})')
    wsX.cell(r, 4, f'=SUMIFS({rng(R["profit"])},{rng(R["band"])},$A{r})')
    wsX.cell(r, 5, f"=IFERROR(D{r}/C{r},0)")
wsX.cell(9, 1, "Total")
for c in "BCD":
    wsX[f"{c}9"] = f"=SUM({c}5:{c}8)"
wsX["E9"] = "=IFERROR(D9/C9,0)"
style_range(wsX, "A5:E9")
for r in range(5, 10):
    wsX[f"B{r}"].number_format = NUM
    wsX[f"C{r}"].number_format = CUR
    wsX[f"D{r}"].number_format = CUR
    wsX[f"E{r}"].number_format = PCT
for c in "ABCDE":
    wsX[f"{c}9"].font = f_bold
wsX.conditional_formatting.add("D5:E8", CellIsRule(operator="lessThan", formula=["0"], font=Font(name=FONT, size=10, bold=True, color="C00000")))
wsX["A11"], wsX["A11"].font = "Takeaway: margin falls as discount depth rises; the 25%+ band loses money overall. A discount cap or approval rule for big-ticket Furniture/Laptops is the obvious recommendation.", f_base
dc = BarChart()
dc.type, dc.title = "col", "Profit Margin % by Discount Band"
dc.add_data(Reference(wsX, min_col=5, min_row=4, max_row=8), titles_from_data=True)
dc.set_categories(Reference(wsX, min_col=1, min_row=5, max_row=8))
dc.legend = None
dc.y_axis.numFmt = "0%"
finish_chart(dc, 14, 8)
wsX.add_chart(dc, "G4")
for i, w in enumerate([20, 13, 16, 16, 11], start=1):
    wsX.column_dimensions[get_column_letter(i)].width = w

# ================================================================== READ ME (reconciliation)
wsI = wb.create_sheet("Read Me", 0)
title(wsI, "Retail Sales Analysis – Excel Workbook", "Part of the SQL + Excel + Power BI retail analytics project.")
lines = [
    ("Purpose", "Business-facing summary of the cleaned MySQL data: KPIs, trends, category/region performance and discount impact."),
    ("Data", "Data sheet = export of MySQL view vw_sales (16,064 order lines, 2023-2025). Dataset is SYNTHETIC (generated by generate_data.py)."),
    ("Formulas", "Every analysis cell is a formula (SUMIFS, COUNTIFS, AVERAGEIFS, INDEX/MATCH, RANK). Change the Data sheet and everything updates."),
    ("Colour code", "Blue text = typed-in input · Green text = lookup/link from another sheet · Black = formula · Yellow cell = you can change it."),
    ("Sheets", "Dashboard · Monthly Trend · Category Analysis · Region Analysis · Discount Impact · Product Analysis · Data"),
    ("Pivot tables", "To practise: select Data!A1:S16065 > Insert > PivotTable, put category in Rows, order_year in Columns, profit in Values."),
]
for i, (k, v) in enumerate(lines):
    wsI.cell(4 + i, 1, k).font = f_bold
    c = wsI.cell(4 + i, 2, v)
    c.font = f_base
    c.alignment = Alignment(wrap_text=True, vertical="top")
    wsI.merge_cells(start_row=4 + i, start_column=2, end_row=4 + i, end_column=6)
    wsI.row_dimensions[4 + i].height = 32
wsI["A12"], wsI["A12"].font = "Reconciliation: Excel vs SQL", Font(name=FONT, size=11, bold=True, color="1F3864")
header(wsI, 13, ["Check", "SQL result", "Excel result", "Difference"])
sql_sales, sql_profit = 71828092, 17398815   # from SQL query Q1 (03_analysis_queries.sql), ROUNDed
chk = [("Total sales (₹)", sql_sales, "=ROUND(Dashboard!E5,0)"), ("Total profit (₹)", sql_profit, "=ROUND(Dashboard!E6,0)"),
       ("Total orders", 9000, "=Dashboard!E8")]
for i, (lab, sqlv, f) in enumerate(chk):
    r = 14 + i
    wsI.cell(r, 1, lab).font = f_base
    wsI.cell(r, 2, sqlv).font = f_input
    wsI.cell(r, 3, f).font = f_link
    wsI.cell(r, 4, f"=C{r}-B{r}")
    for c in (2, 3, 4):
        wsI.cell(r, c).number_format = NUM
        wsI.cell(r, c).border = box
    wsI.cell(r, 1).border = box
wsI["A18"] = "SQL results are typed in (blue) from Q1 in sql/03_analysis_queries.sql; a Difference of 0 confirms the Excel logic matches the SQL logic."
wsI["A18"].font = f_sub
for col, w in zip("ABCDEF", [18, 18, 18, 16, 24, 24]):
    wsI.column_dimensions[col].width = w

# sheet order
order = ["Read Me", "Dashboard", "Monthly Trend", "Category Analysis", "Region Analysis", "Discount Impact", "Product Analysis", "Data"]
wb._sheets = [wb[n] for n in order]
wb.active = 1
wb.save("excel/Retail_Sales_Analysis.xlsx")
print("saved")
