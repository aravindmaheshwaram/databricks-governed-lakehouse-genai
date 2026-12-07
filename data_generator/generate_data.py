# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# dependencies = [
#   "faker==39.0.0",
# ]
# ///
# MAGIC %md
# MAGIC # Synthetic data generator
# MAGIC Writes daily customers, products, orders and returns files into the landing volume.
# MAGIC - Customers change region daily → source for SCD Type 2
# MAGIC - Orders include a few planted bad rows → caught by pipeline expectations
# MAGIC - Faker version pinned and generators seeded → same data in every environment

# COMMAND ----------

# MAGIC %pip install faker==39.0.0

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

# Setup: seeded generators, target volume and reference lists.
# A private RNG plus a pinned Faker version give identical data in dev, qa and prod.
import os, random
from datetime import date, timedelta
import pandas as pd
from faker import Faker

SEED = 42
rng = random.Random(SEED)    # private generator: same seed -> same data in every environment
fake = Faker()
fake.seed_instance(SEED)

dbutils.widgets.text("catalog", "manufacturing_dev", "Catalog")
catalog = dbutils.widgets.get("catalog")
BASE = f"/Volumes/{catalog}/bronze/landing"

START = date(2026, 11, 1)
DAYS = 7
REGIONS = ["Northeast", "Southeast", "Midwest", "West"]
CHANNELS = ["Grocery", "Convenience", "Foodservice", "Club"]
# cost as a share of list price, by category
CATEGORIES = {"Snacks": (0.55, 0.70), "Beverages": (0.60, 0.75),
              "Frozen Meals": (0.60, 0.75), "Canned Goods": (0.50, 0.65)}

def write(df, entity, day, fmt="csv"):
    path = f"{BASE}/{entity}/{day:%Y-%m-%d}"
    os.makedirs(path, exist_ok=True)
    if fmt == "csv":
        df.to_csv(f"{path}/{entity}.csv", index=False)
    else:
        df.to_json(f"{path}/{entity}.json", orient="records", lines=True)
    print(f"wrote {len(df):>4} rows -> {path}")

# COMMAND ----------

# Master data: 200 customers and 80 products.
# Unit cost is a category-based share of list price, so margins stay realistic.
def make_customers(n=200):
    return pd.DataFrame([{
        "customer_id": f"C{i:05d}",
        "customer_name": fake.company(),
        "region": rng.choice(REGIONS),
        "channel": rng.choice(CHANNELS),
        "city": fake.city(),
        "updated_at": f"{START}T00:00:00",
    } for i in range(1, n + 1)])

def make_products(n=80):
    rows = []
    for i in range(1, n + 1):
        cat = rng.choice(list(CATEGORIES))
        price = round(rng.uniform(2, 15), 2)
        lo, hi = CATEGORIES[cat]
        rows.append({
            "product_id": f"P{i:04d}",
            "product_name": f"{fake.word().title()} {cat}",
            "category": cat,
            "list_price": price,
            "unit_cost": round(price * rng.uniform(lo, hi), 2),
            "updated_at": f"{START}T00:00:00",
        })
    return pd.DataFrame(rows)

# COMMAND ----------

# Daily feeds:
# - change_customers: a few customers move region each day (drives SCD2)
# - make_orders: 500 order lines per day, with planted bad rows for expectations
# - make_returns: about 3% of valid lines returned, with a reason
def change_customers(customers, day, k=5):
    """A few customers move region each day: the source of SCD2 history."""
    idx = rng.sample(range(len(customers)), k)
    for i in idx:
        old = customers.at[i, "region"]
        customers.at[i, "region"] = rng.choice([r for r in REGIONS if r != old])
        customers.at[i, "updated_at"] = f"{day}T06:00:00"
    return customers.loc[idx].copy()

def make_orders(day, customers, products, n=500):
    cust_ids = customers["customer_id"].tolist()
    rows = []
    for i in range(n):
        p = products.iloc[rng.randrange(len(products))]
        rows.append({
            "order_id": f"O{day:%Y%m%d}{i // 4:04d}",
            "line_no": i % 4 + 1,
            "order_date": str(day),
            "customer_id": rng.choice(cust_ids),
            "product_id": p["product_id"],
            "quantity": rng.randint(1, 50),
            "unit_price": round(p["list_price"] * rng.uniform(0.90, 1.00), 2),
        })
    # planted bad rows for expectations to catch
    rows[0]["customer_id"] = None
    for r in rng.sample(rows[1:], 3):
        r["quantity"] = -r["quantity"]
    return pd.DataFrame(rows)

def make_returns(day, orders):
    s = orders[orders["quantity"] > 0].sample(frac=0.03, random_state=day.toordinal())
    return pd.DataFrame({
        "return_id": [f"R{day:%Y%m%d}{i:04d}" for i in range(len(s))],
        "order_id": s["order_id"].values,
        "line_no": s["line_no"].values,
        "return_date": str(day),
        "return_qty": [rng.randint(1, q) for q in s["quantity"]],
        "reason": [rng.choice(["Damaged", "Expired", "Wrong item", "Overstock"])
                   for _ in range(len(s))],
    })

# COMMAND ----------

# Day 1 writes full customers and products; later days write only changed customers.
# Orders and returns are written every day.
customers = make_customers()
products = make_products()
write(customers, "customers", START)
write(products, "products", START)

for d in range(DAYS):
    day = START + timedelta(days=d)
    if d > 0:
        write(change_customers(customers, day), "customers", day)
    orders = make_orders(day, customers, products)
    write(orders, "orders", day, fmt="json")
    write(make_returns(day, orders), "returns", day)

# COMMAND ----------

# Quick check: orders landed in the volume.
display(spark.read.option("recursiveFileLookup", "true").json(f"{BASE}/orders"))

# COMMAND ----------

# Quick check: customer history per customer (initial row + region changes).
display(spark.read.option("recursiveFileLookup", "true").option("header", True)
        .csv(f"{BASE}/customers").orderBy("customer_id", "updated_at"))