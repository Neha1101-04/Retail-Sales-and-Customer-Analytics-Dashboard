import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

df = pd.read_csv("data/clean/sales_flat.csv", parse_dates=["order_date"])
NAVY, BLUE, LBLUE, ORANGE, GREEN, RED, GREY = "#1F3864","#2E75B6","#9DC3E6","#F4B183","#70AD47","#C00000","#7F7F7F"
BG = "#F3F2F1"
plt.rcParams["font.family"] = "DejaVu Sans"

def card(fig, x, y, w, h):
    ax = fig.add_axes([x, y, w, h]); ax.set_facecolor("white")
    for s in ax.spines.values(): s.set_color("#E1DFDD")
    return ax


from matplotlib.patches import Rectangle
def chart_card(fig, x, y, w, h, title, left=.04):
    fig.add_artist(Rectangle((x,y),w,h,transform=fig.transFigure,fc="white",ec="#E1DFDD",lw=1,zorder=-5))
    fig.text(x+.01,y+h-.028,title,fontsize=10,color=NAVY,fontweight="bold",va="center")
    ax = fig.add_axes([x+left, y+.06, w-left-.015, h-.125]); ax.set_facecolor("white")
    ax.spines[["top","right"]].set_visible(False); ax.tick_params(labelsize=8,colors="#595959")
    return ax

def kpi(fig, x, y, w, h, label, value, sub=None, subcol=GREEN):
    ax = card(fig, x, y, w, h); ax.set_xticks([]); ax.set_yticks([])
    ax.text(.06,.78,label,fontsize=9,color=GREY,transform=ax.transAxes)
    ax.text(.06,.30,value,fontsize=22,color=NAVY,fontweight="bold",transform=ax.transAxes)
    if sub: ax.text(.06,.08,sub,fontsize=8,color=subcol,transform=ax.transAxes)

def slicer(fig, x, y, w, h, title, opts, sel):
    ax = card(fig, x, y, w, h); ax.set_xticks([]); ax.set_yticks([])
    ax.text(.03,.82,title,fontsize=8,color=GREY,transform=ax.transAxes)
    n=len(opts)
    for i,o in enumerate(opts):
        cx=.03+i*(.94/n)
        ax.add_patch(FancyBboxPatch((cx,.12),.94/n-.02,.4,boxstyle="round,pad=0,rounding_size=.02",transform=ax.transAxes,
            fc=NAVY if o==sel else "white", ec="#BFBFBF"))
        ax.text(cx+(.94/n-.02)/2,.32,o,ha="center",va="center",fontsize=8,color="white" if o==sel else "#404040",transform=ax.transAxes)

def header(fig, title, page):
    fig.patch.set_facecolor(BG)
    ax = fig.add_axes([0,.93,1,.07]); ax.set_xticks([]); ax.set_yticks([]); ax.set_facecolor(NAVY)
    for s in ax.spines.values(): s.set_visible(False)
    ax.text(.015,.5,title,color="white",fontsize=16,fontweight="bold",va="center",transform=ax.transAxes)
    ax.text(.985,.5,page,color="#BDD7EE",fontsize=9,va="center",ha="right",transform=ax.transAxes)
    fig.text(.5,.008,"SAMPLE MOCKUP drawn from the project's real numbers (synthetic data) - not a Power BI screenshot",
             ha="center",fontsize=8,color=GREY,style="italic")

def style(ax, title):
    ax.set_title(title,loc="left",fontsize=10,color=NAVY,fontweight="bold",pad=8)
    ax.spines[["top","right"]].set_visible(False)
    ax.tick_params(labelsize=8,colors="#595959")

# ---------------------------------------------------------------- PAGE 1
fig = plt.figure(figsize=(16,9), dpi=110)
header(fig,"Retail Sales - Executive Overview","Page 1 of 2")
slicer(fig,.02,.83,.26,.08,"Year",["All","2023","2024","2025"],"All")
slicer(fig,.30,.83,.33,.08,"Region",["All","South","West","North","East"],"All")
slicer(fig,.65,.83,.33,.08,"Category",["All","Technology","Furniture","Office Supp."],"All")
S,P,O,C = df.sales.sum(), df.profit.sum(), df.order_id.nunique(), df.customer_id.nunique()
kpi(fig,.02,.66,.23,.14,"Total Sales",f"₹{S/1e6:.1f}M","▲ 12.4% vs 2024 (2025)")
kpi(fig,.26,.66,.23,.14,"Total Profit",f"₹{P/1e6:.1f}M","▲ 12.9% vs 2024 (2025)")
kpi(fig,.50,.66,.23,.14,"Profit Margin %",f"{P/S*100:.1f}%","▼ from 25.2% in 2023",RED)
kpi(fig,.74,.66,.24,.14,"Total Orders",f"{O:,}",f"{C:,} active customers",GREY)

# line: monthly sales 2025 vs 2024
m = df.assign(y=df.order_date.dt.year, mo=df.order_date.dt.month).groupby(["y","mo"]).sales.sum().unstack(0)
ax = chart_card(fig,.02,.36,.96,.27,"Monthly Sales: 2025 vs 2024 (₹ M)")
mn = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
ax.plot(mn,m[2025]/1e6,color=NAVY,lw=2.4,marker="o",ms=4,label="Total Sales (2025)")
ax.plot(mn,m[2024]/1e6,color=LBLUE,lw=2,ls="--",marker="o",ms=3,label="Sales LY (2024)")
ax.legend(frameon=False,fontsize=8,loc="upper left"); ax.grid(axis="y",color="#EDEBE9")

# stacked: region x category
rc = df.groupby(["region","category"]).sales.sum().unstack().loc[["South","West","North","East"]]/1e6
ax = chart_card(fig,.02,.04,.46,.29,"Sales by Region and Category (₹ M)")
bot=np.zeros(len(rc))
for col,cl in zip(["Technology","Furniture","Office Supplies"],[NAVY,BLUE,ORANGE]):
    ax.bar(rc.index,rc[col],bottom=bot,color=cl,label=col,width=.6); bot+=rc[col].values
ax.legend(frameon=False,fontsize=8,ncol=3,loc="upper right"); ax.grid(axis="y",color="#EDEBE9"); ax.set_axisbelow(True)

# bar: margin by sub-category
g = df.groupby("sub_category")[["sales","profit"]].sum(); mg=(g.profit/g.sales*100).sort_values()
ax = chart_card(fig,.52,.04,.46,.29,"Profit Margin % by Sub-Category",left=.09)
cols=[RED if v<15 else ORANGE if v<25 else GREEN for v in mg.values]
ax.barh(mg.index,mg.values,color=cols,height=.65)
for i,v in enumerate(mg.values): ax.text(v+.6,i,f"{v:.1f}%",va="center",fontsize=7.5,color="#404040")
ax.set_xlim(0,60); ax.tick_params(axis="y",labelsize=7.5)
fig.savefig("docs/mockups/dashboard_mockup_page1.png",facecolor=fig.get_facecolor()); plt.close(fig)

# ---------------------------------------------------------------- PAGE 2
fig = plt.figure(figsize=(16,9), dpi=110)
header(fig,"Retail Sales - Profit & Discount Analysis","Page 2 of 2")
slicer(fig,.02,.83,.26,.08,"Year",["All","2023","2024","2025"],"All")
slicer(fig,.30,.83,.40,.08,"Customer Segment",["All","Consumer","Corporate","Home Office"],"All")
fig.text(.72,.865,"Discounts of 25%+ turn profit negative",fontsize=13,color=RED,fontweight="bold",va="center")

bands=[("0%\n(none)",df[df.discount==0]),("5-10%",df[(df.discount>0)&(df.discount<=.1)]),
       ("15-20%",df[(df.discount>.1)&(df.discount<=.2)]),("25%+",df[df.discount>.2])]
vals=[b.profit.sum()/b.sales.sum()*100 for _,b in bands]
ax = chart_card(fig,.02,.42,.30,.38,"Profit Margin % by Discount Band")
ax.bar([n for n,_ in bands],vals,color=[GREEN,BLUE,ORANGE,RED],width=.6); ax.axhline(0,color="#404040",lw=.8)
for i,v in enumerate(vals): ax.text(i,v+(1 if v>=0 else -3.2),f"{v:.1f}%",ha="center",fontsize=9,fontweight="bold")
ax.set_ylim(-8,36)

pr = df.groupby("product_name").agg(s=("sales","sum"),p=("profit","sum"),d=("discount","mean"),c=("category","first"))
pr["m"]=pr.p/pr.s*100
ax = chart_card(fig,.34,.42,.30,.38,"Avg Discount vs Margin by Product")
cm={"Technology":NAVY,"Furniture":ORANGE,"Office Supplies":GREEN}
for c,gp in pr.groupby("c"): ax.scatter(gp.d*100,gp.m,s=gp.s/1e5*2.2+15,color=cm[c],alpha=.8,label=c,edgecolor="white")
ax.legend(frameon=False,fontsize=7.5); ax.set_xlabel("Avg discount %",fontsize=8); ax.set_ylabel("Margin %",fontsize=8); ax.grid(color="#EDEBE9")

# category donut-ish: profit by category as bars
cp = df.groupby("category")[["sales","profit"]].sum()
ax = chart_card(fig,.66,.42,.32,.38,"Sales vs Profit by Category (₹ M)")
x=np.arange(3); ax.bar(x-.2,cp.sales/1e6,.4,color=NAVY,label="Sales"); ax.bar(x+.2,cp.profit/1e6,.4,color=ORANGE,label="Profit")
ax.set_xticks(x); ax.set_xticklabels(cp.index,fontsize=8); ax.legend(frameon=False,fontsize=8); ax.grid(axis="y",color="#EDEBE9"); ax.set_axisbelow(True)

# table
ax = card(fig,.02,.04,.96,.35); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlim(0,1); ax.set_ylim(0,1)
ax.text(.012,.93,"Top 8 Products by Sales",fontsize=10,color=NAVY,fontweight="bold",transform=ax.transAxes)
hdr=["Rank","Product","Category","Total Sales","Profit Margin %","Avg Discount %"]
xs=[.02,.08,.32,.52,.68,.84]
for h,xx in zip(hdr,xs): ax.text(xx,.80,h,fontsize=8.5,color="white",fontweight="bold",transform=ax.transAxes,
    bbox=dict(boxstyle="square,pad=0.35",fc=NAVY,ec=NAVY))
top=pr.sort_values("s",ascending=False).head(8)
for i,(name,r) in enumerate(top.iterrows()):
    y=.69-i*.083
    if i%2==0: ax.axhspan(y-.035,y+.045,xmin=.005,xmax=.995,color="#F2F2F2",zorder=0)
    mc = RED if r.m<0 else "#ED7D31" if r.m<15 else "#2E7D32"
    for t,xx,col in zip([i+1,name,r.c,f"₹{r.s:,.0f}",f"{r.m:.1f}%",f"{r.d*100:.1f}%"],xs,["#404040"]*4+[mc,"#404040"]):
        ax.text(xx,y,str(t),fontsize=8.5,color=col,fontweight="bold" if col==mc and xx==.68 else "normal",transform=ax.transAxes)
fig.savefig("docs/mockups/dashboard_mockup_page2.png",facecolor=fig.get_facecolor()); plt.close(fig)
print("ok")
