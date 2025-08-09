"""
Make a synthetic mock CSV for Rangs Electronics (Bangladesh)
- Columns: Region (Division), Country (District), Item Type, Sales Channel,
           Order Priority, Order Date, Order ID, Units Sold, Unit Price,
           Unit Cost, Total Revenue, Total Cost, Total Profit
- Seasonality and channel effects included.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# ===========================
# 1) CONFIG — EDIT THESE
# ===========================
START_DATE = "2024-01-01"     # inclusive
END_DATE   = "2025-06-30"     # inclusive
N_ROWS     = 2000000          # number of orders/rows you want
OUTPUT_CSV = f"./data/rangs_mock_sales_{START_DATE}_{END_DATE}_{N_ROWS}.csv"
SEED       = 42               # change for a different random dataset
DATE_FORMAT = "%Y-%m-%d"      # change to "%d/%m/%Y" if you prefer

# Base Offline vs Online balance (will still be adjusted per category/price)
BASE_OFFLINE_SHARE = 0.70     # overall Offline more frequent than Online

# ===========================
# 2) Reference data
# ===========================
rng = np.random.default_rng(SEED)

# 64 districts → 8 divisions
district_to_division = {
    # Dhaka Division (13)
    "Dhaka":"Dhaka","Gazipur":"Dhaka","Kishoreganj":"Dhaka","Manikganj":"Dhaka",
    "Munshiganj":"Dhaka","Narayanganj":"Dhaka","Narsingdi":"Dhaka","Tangail":"Dhaka",
    "Faridpur":"Dhaka","Gopalganj":"Dhaka","Madaripur":"Dhaka","Rajbari":"Dhaka","Shariatpur":"Dhaka",
    # Chattogram Division (11)
    "Chattogram":"Chattogram","Cox's Bazar":"Chattogram","Cumilla":"Chattogram","Feni":"Chattogram",
    "Brahmanbaria":"Chattogram","Noakhali":"Chattogram","Lakshmipur":"Chattogram","Chandpur":"Chattogram",
    "Rangamati":"Chattogram","Khagrachhari":"Chattogram","Bandarban":"Chattogram",
    # Rajshahi Division (8)
    "Rajshahi":"Rajshahi","Natore":"Rajshahi","Naogaon":"Rajshahi","Chapainawabganj":"Rajshahi",
    "Pabna":"Rajshahi","Sirajganj":"Rajshahi","Bogura":"Rajshahi","Joypurhat":"Rajshahi",
    # Khulna Division (10)
    "Khulna":"Khulna","Bagerhat":"Khulna","Satkhira":"Khulna","Jashore":"Khulna",
    "Jhenaidah":"Khulna","Magura":"Khulna","Narail":"Khulna","Kushtia":"Khulna",
    "Chuadanga":"Khulna","Meherpur":"Khulna",
    # Barishal Division (6)
    "Barishal":"Barishal","Bhola":"Barishal","Patuakhali":"Barishal",
    "Pirojpur":"Barishal","Jhalokati":"Barishal","Barguna":"Barishal",
    # Sylhet Division (4)
    "Sylhet":"Sylhet","Moulvibazar":"Sylhet","Habiganj":"Sylhet","Sunamganj":"Sylhet",
    # Rangpur Division (8)
    "Rangpur":"Rangpur","Dinajpur":"Rangpur","Kurigram":"Rangpur","Gaibandha":"Rangpur",
    "Lalmonirhat":"Rangpur","Nilphamari":"Rangpur","Panchagarh":"Rangpur","Thakurgaon":"Rangpur",
    # Mymensingh Division (4)
    "Mymensingh":"Mymensingh","Jamalpur":"Mymensingh","Netrokona":"Mymensingh","Sherpur":"Mymensingh"
}
districts = list(district_to_division.keys())

# Heuristic volume weights by district (boost urban/industrial areas)
boost = {
    "Dhaka": 6, "Chattogram": 4, "Gazipur": 3, "Narayanganj": 3,
    "Cumilla": 2, "Sylhet": 2, "Khulna": 2, "Rajshahi": 2, "Narsingdi": 2
}
dist_weights = np.array([boost.get(d, 1) for d in districts], dtype=float)
dist_weights = dist_weights / dist_weights.sum()

# Product catalog (weights, price bands BDT min/mode/max, margin ranges, large flag)
CATS = {
    "Television":       {"w":0.25, "p":(20000, 55000, 250000), "m":(0.08, 0.15), "large":True},
    "Refrigerator":     {"w":0.20, "p":(25000, 45000, 120000), "m":(0.10, 0.17), "large":True},
    "Air Conditioner":  {"w":0.18, "p":(45000, 65000,  95000), "m":(0.10, 0.18), "large":True},
    "Washing Machine":  {"w":0.12, "p":(20000, 35000,  70000), "m":(0.10, 0.16), "large":True},
    "Microwave Oven":   {"w":0.06, "p":( 6000, 12000,  25000), "m":(0.12, 0.20), "large":False},
    "Ceiling Fan":      {"w":0.07, "p":( 2000,  3500,   7000), "m":(0.12, 0.22), "large":False},
    "Rice Cooker":      {"w":0.05, "p":( 2000,  3500,   8000), "m":(0.15, 0.25), "large":False},
    "Electric Kettle":  {"w":0.02, "p":( 1000,  1800,   4000), "m":(0.15, 0.25), "large":False},
    "Iron":             {"w":0.03, "p":( 1200,  2000,   4500), "m":(0.15, 0.25), "large":False},
    "Soundbar":         {"w":0.02, "p":( 8000, 18000,  45000), "m":(0.12, 0.20), "large":False},
    "Water Purifier":   {"w":0.00, "p":( 8000, 15000,  35000), "m":(0.12, 0.20), "large":False},
    "Air Cooler":       {"w":0.00, "p":(10000, 18000,  30000), "m":(0.12, 0.20), "large":False},
}
CAT_NAMES = list(CATS.keys())
base_w = np.array([CATS[c]["w"] for c in CAT_NAMES], dtype=float)
base_w = base_w / base_w.sum()  # normalize

# Seasonality multipliers by month (1..12) for each category
SEASON = {
    "Television":      [1.00,1.00,1.05,1.10,1.10,1.05,1.00,0.95,1.10,1.20,1.30,1.30],  # Oct–Dec peak
    "Refrigerator":    [0.90,0.95,1.10,1.30,1.30,1.20,1.10,1.00,0.95,0.90,0.90,0.90],  # Hot months
    "Air Conditioner": [0.50,0.70,1.40,1.80,1.80,1.40,1.00,0.80,0.60,0.50,0.50,0.50],  # Mar–Jun strong
    "Washing Machine": [0.95,0.95,1.00,1.05,1.05,1.10,1.10,1.05,1.00,0.95,0.95,0.95],  # Steady
    "Microwave Oven":  [1.10,1.05,1.00,1.00,1.00,1.00,0.95,0.95,1.00,1.10,1.20,1.20],  # Winter gifting
    "Ceiling Fan":     [0.60,0.70,1.20,1.60,1.60,1.50,1.10,0.80,0.70,0.60,0.60,0.60],  # Summer
    "Rice Cooker":     [1.10,1.05,1.00,0.95,0.95,0.95,1.00,1.00,1.05,1.10,1.20,1.20],  # Winter
    "Electric Kettle": [1.10,1.10,1.00,0.95,0.95,0.95,0.95,0.95,1.00,1.10,1.20,1.20],
    "Iron":            [1.00,1.00,1.00,1.00,1.00,1.00,1.00,1.00,1.00,1.05,1.10,1.10],
    "Soundbar":        [1.00,1.00,1.00,1.05,1.05,1.00,0.95,0.95,1.10,1.20,1.30,1.30],
    "Water Purifier":  [0.90,0.90,1.10,1.20,1.30,1.30,1.20,1.10,1.00,0.90,0.90,0.90],  # Pre/monsoon
    "Air Cooler":      [0.60,0.70,1.20,1.60,1.60,1.40,1.00,0.80,0.60,0.50,0.50,0.50],
}

# ===========================
# 3) Helper functions
# ===========================
def daterange_samples(n, start_str, end_str):
    start = datetime.strptime(start_str, "%Y-%m-%d")
    end   = datetime.strptime(end_str,   "%Y-%m-%d")
    days  = (end - start).days
    if days < 0:
        raise ValueError("END_DATE must be on/after START_DATE.")
    offsets = rng.integers(0, days + 1, size=n)
    dates = [start + timedelta(days=int(o)) for o in offsets]
    return dates

def choose_districts(n):
    picks = rng.choice(districts, size=n, p=dist_weights)
    divisions = [district_to_division[d] for d in picks]
    return divisions, picks

def month_probs(month):
    """Return adjusted probabilities for categories for a given month (1..12)."""
    mult = np.array([SEASON[c][month-1] for c in CAT_NAMES], dtype=float)
    p = base_w * mult
    p = p / p.sum()
    return p

def sample_categories_by_month(dates):
    months = pd.Series(dates).dt.month.values
    cats = np.empty(len(dates), dtype=object)
    # sample in batches by month for efficiency
    for m in range(1, 13):
        idx = np.where(months == m)[0]
        if len(idx) == 0: continue
        p = month_probs(m)
        cats[idx] = rng.choice(CAT_NAMES, size=len(idx), p=p)
    return cats

def sample_prices_and_costs(cat_array):
    pmins  = np.array([CATS[c]["p"][0] for c in cat_array], dtype=float)
    pmodes = np.array([CATS[c]["p"][1] for c in cat_array], dtype=float)
    pmaxes = np.array([CATS[c]["p"][2] for c in cat_array], dtype=float)
    prices = rng.triangular(pmins, pmodes, pmaxes)
    # margins
    mmins  = np.array([CATS[c]["m"][0] for c in cat_array], dtype=float)
    mmaxes = np.array([CATS[c]["m"][1] for c in cat_array], dtype=float)
    margins = rng.uniform(mmins, mmaxes)
    # round to nearest 10 BDT
    unit_price = (np.round(prices / 10) * 10).astype(int)
    unit_cost  = (np.round((unit_price * (1.0 - margins)) / 10) * 10).astype(int)
    # avoid cost falling to 0 for very low prices
    unit_cost = np.maximum(unit_cost, 10)
    return unit_price, unit_cost, pmodes

def sample_channel(cat_array, unit_price, pmodes):
    """Offline more frequent; large/expensive skew Offline; small items more Online."""
    large_mask = np.array([CATS[c]["large"] for c in cat_array], dtype=bool)
    # base offline prob by size
    base = np.where(large_mask, 0.85, BASE_OFFLINE_SHARE)  # large: ~85% offline
    # if price above category mode, nudge offline higher; if far below, nudge lower
    pricey = unit_price > pmodes
    cheap  = unit_price < (0.7 * pmodes)
    base = base + 0.07 * pricey - 0.05 * cheap
    # clamp to [0.55, 0.95] to keep some online presence even for large items
    base = np.clip(base, 0.55, 0.95)
    draws = rng.random(len(cat_array))
    channel = np.where(draws < base, "Offline", "Online")
    return channel

def sample_units(cat_array, channel_array):
    out = np.empty(len(cat_array), dtype=int)
    for i, (cat, ch) in enumerate(zip(cat_array, channel_array)):
        large = CATS[cat]["large"]
        if large:
            # large appliances: 1 most of time, 2 sometimes, 3 rare
            choices = np.array([1,2,3])
            probs   = np.array([0.85,0.12,0.03])
        else:
            if ch == "Offline":
                choices = np.array([1,2,3,4,5])
                probs   = np.array([0.50,0.30,0.15,0.04,0.01])
            else:
                choices = np.array([1,2,3,4])
                probs   = np.array([0.70,0.20,0.08,0.02])
        out[i] = rng.choice(choices, p=probs)
    return out

def sample_priority(channel_array):
    # Use common four-level labels
    # Online tends to skew "High" a bit more; Offline more "Medium"
    prio_levels = np.array(["Low","Medium","High","Critical"])
    out = np.empty(len(channel_array), dtype=object)
    for i, ch in enumerate(channel_array):
        if ch == "Online":
            probs = np.array([0.10, 0.55, 0.30, 0.05])
        else:
            probs = np.array([0.15, 0.65, 0.15, 0.05])
        out[i] = rng.choice(prio_levels, p=probs)
    return out

def make_order_ids(dates):
    # ID like RNG-YYYYMMDD-xxxxx (ensures uniqueness and readability)
    ids = []
    for i, d in enumerate(dates, start=1):
        ids.append(f"RNG-{d.strftime('%Y%m%d')}-{i:05d}")
    return np.array(ids, dtype=object)

# ===========================
# 4) Generate the dataset
# ===========================
# a) Dates
dates = daterange_samples(N_ROWS, START_DATE, END_DATE)

# b) Geography
divisions, districts_pick = choose_districts(N_ROWS)

# c) Categories with seasonality
item_types = sample_categories_by_month(dates)

# d) Prices & Costs
unit_price, unit_cost, cat_modes = sample_prices_and_costs(item_types)

# e) Sales Channel (uses category + price)
sales_channel = sample_channel(item_types, unit_price, cat_modes)

# f) Units Sold (depends on category + channel)
units_sold = sample_units(item_types, sales_channel)

# g) Totals
total_revenue = units_sold * unit_price
total_cost    = units_sold * unit_cost
total_profit  = total_revenue - total_cost

# h) Priority and Order IDs
# order_priority = sample_priority(sales_channel)
order_id       = make_order_ids(dates)

# ===========================
# 5) Build DataFrame & Save
# ===========================
df = pd.DataFrame({
    "Division": divisions,                 
    "District": districts_pick,            
    "Item Type": item_types,
    "Sales Channel": sales_channel,
    # "Order Priority": order_priority,
    "Order Date": [d.strftime(DATE_FORMAT) for d in dates],
    "Order ID": order_id,
    "Units Sold": units_sold,
    "Unit Price": unit_price,
    "Unit Cost": unit_cost,
    "Total Revenue": total_revenue,
    "Total Cost": total_cost,
    "Total Profit": total_profit,
})

df.to_csv(OUTPUT_CSV, index=False)
print(f"Done. Wrote {OUTPUT_CSV} with {len(df):,} rows from {START_DATE} to {END_DATE}.")
