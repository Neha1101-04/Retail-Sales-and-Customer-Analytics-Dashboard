"""
Generates a synthetic retail dataset (4 related tables) for the project.
Seeded, so anyone running this script gets identical CSVs.

NOTE: This data is synthetic (computer-generated), not real company data.
Patterns (seasonality, discount impact, regional differences) are built in
so that the analysis has genuine insights to find.
"""
import random
from datetime import date, timedelta
import numpy as np
import pandas as pd

SEED = 42
random.seed(SEED)
rng = np.random.default_rng(SEED)

# ---------------------------------------------------------------- regions
REGIONS = {
    "South": ["Kerala", "Tamil Nadu", "Karnataka", "Andhra Pradesh"],
    "West": ["Maharashtra", "Gujarat", "Rajasthan"],
    "North": ["Delhi", "Uttar Pradesh", "Punjab", "Haryana"],
    "East": ["West Bengal", "Odisha", "Bihar"],
}
REGION_WEIGHT = {"South": 0.32, "West": 0.28, "North": 0.26, "East": 0.14}
state_region = {s: r for r, ss in REGIONS.items() for s in ss}
states = list(state_region)
state_weights = np.array([REGION_WEIGHT[state_region[s]] / len(REGIONS[state_region[s]]) for s in states])
state_weights /= state_weights.sum()

# ---------------------------------------------------------------- products
# category, sub_category, product, unit_price, unit_cost_ratio
catalog = [
    ("Technology", "Phones", "Smartphone Pro", 42000, 0.78),
    ("Technology", "Phones", "Smartphone Lite", 16000, 0.80),
    ("Technology", "Phones", "Wireless Earbuds", 3500, 0.55),
    ("Technology", "Laptops", "Laptop Ultrabook", 78000, 0.84),
    ("Technology", "Laptops", "Laptop Everyday", 45000, 0.82),
    ("Technology", "Accessories", "Mechanical Keyboard", 4200, 0.58),
    ("Technology", "Accessories", "Wireless Mouse", 1400, 0.50),
    ("Technology", "Accessories", "USB-C Hub", 2200, 0.52),
    ("Technology", "Accessories", "Power Bank 20000mAh", 2000, 0.55),
    ("Technology", "Monitors", "27-inch 4K Monitor", 28000, 0.80),
    ("Furniture", "Chairs", "Ergonomic Office Chair", 14500, 0.74),
    ("Furniture", "Chairs", "Executive Chair", 22000, 0.76),
    ("Furniture", "Tables", "Standing Desk", 26000, 0.79),
    ("Furniture", "Tables", "Conference Table", 38000, 0.83),
    ("Furniture", "Tables", "Compact Study Table", 7800, 0.72),
    ("Furniture", "Storage", "Bookcase", 9500, 0.73),
    ("Furniture", "Storage", "Filing Cabinet", 8200, 0.74),
    ("Furniture", "Furnishings", "Desk Lamp", 1800, 0.55),
    ("Furniture", "Furnishings", "Wall Clock", 900, 0.50),
    ("Furniture", "Furnishings", "Floor Rug", 4500, 0.60),
    ("Office Supplies", "Paper", "A4 Paper Ream (500)", 380, 0.62),
    ("Office Supplies", "Paper", "Premium Notebook Set", 650, 0.48),
    ("Office Supplies", "Paper", "Sticky Notes Pack", 220, 0.45),
    ("Office Supplies", "Binders", "Ring Binder", 260, 0.52),
    ("Office Supplies", "Binders", "Presentation Folder Set", 540, 0.50),
    ("Office Supplies", "Art", "Marker Set", 480, 0.47),
    ("Office Supplies", "Art", "Highlighter Pack", 320, 0.46),
    ("Office Supplies", "Appliances", "Paper Shredder", 6500, 0.70),
    ("Office Supplies", "Appliances", "Laminator", 3200, 0.66),
    ("Office Supplies", "Appliances", "Label Printer", 5400, 0.68),
    ("Office Supplies", "Storage", "Desk Organizer", 700, 0.50),
    ("Office Supplies", "Storage", "Stackable Tray Set", 950, 0.53),
]
products = pd.DataFrame(
    [
        {
            "product_id": f"P{idx:03d}",
            "category": c,
            "sub_category": sc,
            "product_name": name,
            "unit_price": price,
            "unit_cost": round(price * ratio, 2),
        }
        for idx, (c, sc, name, price, ratio) in enumerate(catalog, start=1)
    ]
)
# popularity: cheaper items sell more often
pop = 1 / np.sqrt(products["unit_price"].values)
pop = pop / pop.sum()

# ---------------------------------------------------------------- customers
N_CUST = 1200
first = ["Aarav", "Vivaan", "Aditya", "Arjun", "Rohan", "Karthik", "Rahul", "Siddharth", "Anil", "Suresh",
         "Priya", "Ananya", "Diya", "Meera", "Kavya", "Neha", "Sneha", "Pooja", "Anjali", "Lakshmi",
         "Fathima", "Joseph", "Thomas", "Mary", "Sara", "Irfan", "Zoya", "Harpreet", "Gurpreet", "Debashish"]
last = ["Nair", "Menon", "Pillai", "Iyer", "Reddy", "Sharma", "Verma", "Patel", "Shah", "Gupta",
        "Singh", "Kaur", "Das", "Roy", "Banerjee", "Khan", "Joseph", "Thomas", "Mehta", "Kulkarni"]
segments = ["Consumer", "Corporate", "Home Office"]
seg_w = [0.52, 0.30, 0.18]

cust_rows = []
signup_start = date(2022, 6, 1)
for i in range(1, N_CUST + 1):
    st = rng.choice(states, p=state_weights)
    cust_rows.append(
        {
            "customer_id": f"C{i:04d}",
            "customer_name": f"{random.choice(first)} {random.choice(last)}",
            "segment": rng.choice(segments, p=seg_w),
            "state": st,
            "region": state_region[st],
            "signup_date": signup_start + timedelta(days=int(rng.integers(0, 900))),
        }
    )
customers = pd.DataFrame(cust_rows)

# ---------------------------------------------------------------- orders
START, END = date(2023, 1, 1), date(2025, 12, 31)
n_days = (END - START).days + 1
month_season = {1: 0.85, 2: 0.80, 3: 0.95, 4: 0.95, 5: 0.95, 6: 0.90,
                7: 0.92, 8: 1.00, 9: 1.05, 10: 1.30, 11: 1.45, 12: 1.25}  # festive-season peak
growth = {2023: 1.00, 2024: 1.18, 2025: 1.34}

days = [START + timedelta(days=i) for i in range(n_days)]
day_w = np.array([month_season[d.month] * growth[d.year] for d in days])
day_w /= day_w.sum()

N_ORDERS = 9000
order_days = rng.choice(n_days, size=N_ORDERS, p=day_w)
order_days.sort()

# repeat-purchase behaviour: some customers order far more often
cust_activity = rng.pareto(2.2, N_CUST) + 1
cust_activity /= cust_activity.sum()

ship_modes = ["Standard", "Second Class", "First Class", "Same Day"]
ship_w = [0.58, 0.20, 0.17, 0.05]

order_rows, item_rows = [], []
item_id = 1
for oid, d_idx in enumerate(order_days, start=1):
    odate = days[int(d_idx)]
    # customer must have signed up before the order date
    for _ in range(20):
        cust = customers.iloc[int(rng.choice(N_CUST, p=cust_activity))]
        if cust["signup_date"] <= odate:
            break
    mode = rng.choice(ship_modes, p=ship_w)
    ship_lag = {"Standard": (4, 7), "Second Class": (3, 5), "First Class": (2, 3), "Same Day": (0, 1)}[mode]
    sdate = odate + timedelta(days=int(rng.integers(ship_lag[0], ship_lag[1] + 1)))
    order_rows.append(
        {
            "order_id": f"O{oid:05d}",
            "customer_id": cust["customer_id"],
            "order_date": odate,
            "ship_date": sdate,
            "ship_mode": mode,
        }
    )
    n_items = int(rng.choice([1, 2, 3, 4], p=[0.50, 0.28, 0.15, 0.07]))
    chosen = rng.choice(len(products), size=n_items, replace=False, p=pop)
    for p_idx in chosen:
        prod = products.iloc[int(p_idx)]
        cat = prod["category"]
        # deliberate pattern: Furniture & big-ticket items get deeper discounts more often
        if cat == "Furniture":
            disc = float(rng.choice([0, 0.05, 0.10, 0.20, 0.30], p=[0.30, 0.15, 0.20, 0.20, 0.15]))
        elif cat == "Technology":
            disc = float(rng.choice([0, 0.05, 0.10, 0.20], p=[0.50, 0.25, 0.18, 0.07]))
        else:
            disc = float(rng.choice([0, 0.05, 0.10, 0.20], p=[0.60, 0.20, 0.15, 0.05]))
        qty = int(rng.choice([1, 2, 3, 4, 5], p=[0.55, 0.22, 0.12, 0.07, 0.04])) if prod["unit_price"] < 5000 else int(rng.choice([1, 2], p=[0.88, 0.12]))
        item_rows.append(
            {
                "order_item_id": item_id,
                "order_id": f"O{oid:05d}",
                "product_id": prod["product_id"],
                "quantity": qty,
                "discount": disc,
            }
        )
        item_id += 1

orders = pd.DataFrame(order_rows)
order_items = pd.DataFrame(item_rows)

# ---------------------------------------------------------------- messiness (so SQL cleaning is meaningful)
# 1) a handful of duplicate order_items rows (same order, product) -> removed later in SQL
dups = order_items.sample(25, random_state=1).copy()
dups["order_item_id"] = range(item_id, item_id + len(dups))
order_items = pd.concat([order_items, dups], ignore_index=True)
# 2) some customers have inconsistent name casing / stray whitespace
mask = customers.sample(60, random_state=2).index
customers.loc[mask, "customer_name"] = customers.loc[mask, "customer_name"].str.upper().apply(lambda s: f"  {s} ")
# 3) a few missing ship dates (orders not yet shipped at data cut-off)
orders.loc[orders.sample(40, random_state=3).index, "ship_date"] = pd.NaT

# ---------------------------------------------------------------- save
customers.to_csv("data/raw/customers.csv", index=False)
products.to_csv("data/raw/products.csv", index=False)
orders.to_csv("data/raw/orders.csv", index=False)
order_items.to_csv("data/raw/order_items.csv", index=False)
print({k: len(v) for k, v in dict(customers=customers, products=products, orders=orders, order_items=order_items).items()})
