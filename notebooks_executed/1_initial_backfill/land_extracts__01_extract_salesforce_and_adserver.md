# Executed notebook: 01_extract_salesforce_and_adserver (task land_extracts, run 340043463068826)

# 01 · Land Salesforce + Ad Platform extracts (NorthPeak Media+)

Writes the raw extracts that feed the lakehouse into the Unity Catalog landing volume:

| Source | Objects | Format | Landing path |
|---|---|---|---|
| Salesforce (Ad Sales org) | `User`, `Account`, `Contact`, `Opportunity` (JBPs), `Media_Campaign__c`, `Media_Campaign__History`, `Task` | Bulk API CSV, SFDC API field names | `/Volumes/<catalog>/raw/landing/sfdc/<Object>/` |
| NorthPeak Media+ ad platform | daily delivery by campaign × placement | CSV | `/Volumes/<catalog>/raw/landing/adplatform/delivery/` |

* `mode=backfill` lands the full extract as of the backfill cutoff.
* `mode=increment` lands one day of changed records (`SystemModstamp` window), exactly like an incremental Salesforce sync.

In production this notebook is replaced by the **Lakeflow Connect Salesforce connector**. Bronze already uses SFDC API names, so nothing downstream changes.

```python
import hashlib
import math
import os
import json
import time

import numpy as np
import pandas as pd

try:  # Databricks
    dbutils.widgets.text("catalog", "cedip_febar_catalog")
    dbutils.widgets.dropdown("mode", "backfill", ["backfill", "increment"])
    dbutils.widgets.text("increment_date", "2026-11-26")
    CATALOG = dbutils.widgets.get("catalog")
    MODE = dbutils.widgets.get("mode")
    INCREMENT_DATE = dbutils.widgets.get("increment_date")
    LANDING = f"/Volumes/{CATALOG}/raw/landing"
except NameError:  # local run
    CATALOG = os.environ.get("CATALOG", "cedip_febar_catalog")
    MODE = os.environ.get("MODE", "backfill")
    INCREMENT_DATE = os.environ.get("INCREMENT_DATE", "2026-11-26")
    LANDING = os.environ.get("LANDING", "/tmp/npm_landing")

SEED = 20261127
EPOCH = pd.Timestamp("2023-10-01")
BACKFILL_CUTOFF = pd.Timestamp("2026-11-25 23:59:59")
FISCAL_YEARS = {  # NorthPeak fiscal year runs Feb -> Jan, named by the ending calendar year
    2025: (pd.Timestamp("2024-02-01"), pd.Timestamp("2025-01-31 23:59:59")),
    2026: (pd.Timestamp("2025-02-01"), pd.Timestamp("2026-01-31 23:59:59")),
    2027: (pd.Timestamp("2026-02-01"), pd.Timestamp("2027-01-31 23:59:59")),
}
print(f"mode={MODE} landing={LANDING} increment_date={INCREMENT_DATE}")
```

**Output:**
```
mode=backfill landing=/Volumes/cedip_febar_catalog/raw/landing increment_date=2026-11-26
```

 ## Reference data

```python
REGIONS = {"East": 38, "Central": 32, "West": 34, "Canada": 16}
REGION_STATES = {
    "East": ["NY", "NJ", "MA", "PA", "CT", "GA", "FL", "NC", "VA", "MD"],
    "Central": ["IL", "OH", "MI", "MN", "WI", "MO", "TX", "IN"],
    "West": ["CA", "WA", "OR", "CO", "AZ", "UT", "NV"],
    "Canada": ["ON", "QC", "BC", "AB"],
}
CATEGORIES = {  # weight, duration multiplier, loss logit adder
    "Beverages": (0.12, 0.90, -0.10), "Snacks": (0.11, 0.90, -0.10), "Personal Care": (0.10, 1.00, 0.00),
    "Beauty": (0.09, 1.05, 0.05), "Household Cleaning": (0.08, 0.95, 0.00), "Baby": (0.06, 1.00, 0.00),
    "Pet Care": (0.07, 0.95, -0.05), "Health & Wellness": (0.09, 1.30, 0.25), "Frozen Foods": (0.07, 1.00, 0.00),
    "Dairy": (0.06, 1.00, 0.05), "Pantry Staples": (0.09, 0.95, 0.00), "Beer, Wine & Spirits": (0.06, 1.25, 0.20),
}
CATEGORY_SUFFIX = {
    "Beverages": ["Beverage Co.", "Sparkling", "Brewing Co.", "Cold Brew", "Juice Co.", "Waters", "Tea Co."],
    "Snacks": ["Snacks", "Crisps", "Bakehouse", "Popcorn Co.", "Bar Co.", "Pretzel Works", "Nut Co."],
    "Personal Care": ["Personal Care", "Naturals", "Body Co.", "Oral Care", "Grooming", "Skin Labs", "Botanicals"],
    "Beauty": ["Beauty", "Cosmetics", "Color Co.", "Skincare", "Salon", "Glow Co.", "Lash Co."],
    "Household Cleaning": ["Home Care", "Clean Co.", "Laundry", "Household", "Paper Co.", "Fresh Home", "Surface Co."],
    "Baby": ["Baby", "Little Ones", "Nursery Co.", "Kids Co.", "Baby Care", "Tots", "Infant Nutrition"],
    "Pet Care": ["Pet Foods", "Pet Co.", "Pet Nutrition", "Pet Supply", "Treats", "Kibble Co.", "Paws"],
    "Health & Wellness": ["Wellness", "Vitamins", "Health", "Nutrition", "Supplements", "Remedies", "Pharma OTC"],
    "Frozen Foods": ["Frozen Foods", "Kitchens", "Pizza Co.", "Ice Cream", "Frozen Co.", "Meals", "Creamery"],
    "Dairy": ["Dairy", "Farms", "Creamery", "Yogurt Co.", "Cheese Co.", "Milk Co.", "Butter Co."],
    "Pantry Staples": ["Foods", "Pantry", "Pasta Co.", "Sauces", "Spice Co.", "Mills", "Provisions"],
    "Beer, Wine & Spirits": ["Brewing", "Cellars", "Vineyards", "Distillery", "Spirits", "Cider Co.", "Seltzer Co."],
}
NAME_PREFIX = [
    "Harbor Lane", "Blue Ridge", "Maple Hollow", "Golden Prairie", "Silver Creek", "Oak & Ember", "Brightwater",
    "Cedar Grove", "Willow Bay", "Red Canyon", "Evergreen Valley", "Sunfield", "Clearbrook", "Ironwood", "Pinecrest",
    "Lakeshore", "Riverstone", "Stonegate", "Wildflower", "Copper Kettle", "Bluebird", "Juniper", "Fernwood",
    "Meadowlark", "Crescent", "Hearthstone", "Northwind", "Tidewater", "Kindred", "Aurora", "Palisade", "Larkspur",
    "Saltbox", "Highland", "Bramble", "Driftwood", "Orchard Row", "Cobalt", "Verdant", "Little Acre", "Prairie Rose",
    "Glacier Bay", "Thistle", "Sweetwater", "Elmstead", "Foxglove", "Granite Hill", "Hollow Oak", "Ivy Lane",
    "Kestrel", "Lantern", "Mesa Verde", "Nightingale", "Old Mill", "Pebble Beach", "Quarry", "Rosewood", "Sagebrush",
    "Timberline", "Upland", "Vista", "Westbrook", "Yarrow", "Zephyr", "Amberly", "Birchwood", "Coastline",
    "Dovetail", "Emberly", "Fairhaven",
]
FIRST = ["James", "Maria", "Robert", "Linda", "Michael", "Priya", "David", "Sofia", "Daniel", "Aisha", "Matthew",
         "Emily", "Andre", "Grace", "Kevin", "Hannah", "Jason", "Olivia", "Ryan", "Chloe", "Marcus", "Natalie",
         "Brian", "Mei", "Eric", "Laura", "Tyler", "Fatima", "Jordan", "Rachel", "Luis", "Megan", "Nathan", "Isabel",
         "Adam", "Zoe", "Samuel", "Leah", "Owen", "Camila", "Ethan", "Alyssa", "Victor", "Nina", "Caleb", "Tara",
         "Diego", "Julia", "Gavin", "Erin", "Omar", "Kelly", "Patrick", "Sara", "Wesley", "Monica", "Trevor", "Ava",
         "Hugo", "Lucy", "Ian", "Paige", "Raj", "Brooke", "Felix", "Simone", "Noah", "Jenna", "Elijah", "Renee"]
LAST = ["Smith", "Garcia", "Johnson", "Nguyen", "Brown", "Patel", "Miller", "Lopez", "Davis", "Kim", "Wilson",
        "Martinez", "Anderson", "Chen", "Thomas", "Clark", "Taylor", "Lewis", "Moore", "Walker", "Jackson", "Hall",
        "White", "Young", "Harris", "Allen", "Martin", "King", "Thompson", "Wright", "Roberts", "Scott", "Turner",
        "Green", "Phillips", "Baker", "Campbell", "Adams", "Parker", "Nelson", "Evans", "Hill", "Edwards", "Ramirez",
        "Collins", "Flores", "Stewart", "Rivera", "Morris", "Cooper", "Murphy", "Reed", "Cook", "Bell", "Bailey",
        "Tremblay", "Gagnon", "Roy", "Cote", "Bouchard", "Gauthier", "Morin", "Lavoie", "Fortin", "Gagne", "Ouellet"]
AGENCIES = ["Meridian Media Group", "Brightline Commerce", "Paragon Shopper", "Atlas Retail Media", "Fulcrum Media",
            "Lighthouse Commerce Partners", "In-house"]
AD_PRODUCTS = {  # weight, flight length range (days), CPM, CTR, ROAS mean
    "Sponsored Products": (0.40, (30, 90), 9.0, 0.0090, 4.2),
    "Onsite Display": (0.20, (21, 60), 7.5, 0.0040, 2.6),
    "Offsite Programmatic": (0.15, (28, 60), 6.0, 0.0025, 1.9),
    "In-Store Digital Screens": (0.10, (14, 42), 14.0, 0.0000, 2.1),
    "Connected TV": (0.08, (21, 56), 32.0, 0.0000, 1.6),
    "Social Extension": (0.07, (14, 42), 8.5, 0.0060, 2.0),
}
PLACEMENTS = {"Sponsored Products": ["site", "app"], "Onsite Display": ["site", "app"],
              "Offsite Programmatic": ["offsite"], "In-Store Digital Screens": ["store"],
              "Connected TV": ["ctv"], "Social Extension": ["social"]}
STAGES = ["C1 - Brief Received", "C2 - Planning", "C3 - Proposal & Measurement", "C4 - IO Negotiation",
          "C5 - IO Signed", "C6 - Live", "Completed", "Lost"]
STAGE_MEDIAN_DAYS = [6.0, 9.0, 13.0, 9.0]  # C1..C4 decision time
STAGE_LOSS_LOGIT = [-4.8, -4.6, -3.6, -3.9, -4.9]  # C1..C5
STAGE_ACTIVITY_PER_WEEK = [1.0, 1.4, 1.8, 2.0, 1.1, 0.35]
COMPETITORS = {"None": 0.55, "Amazon Ads": 0.18, "Walmart Connect": 0.12, "Instacart Ads": 0.07,
               "Kroger Precision Marketing": 0.04, "Target Roundel": 0.04}
BLOCKERS = {  # weight, stage index where it emerges, duration mult at that stage, loss logit adder
    "Measurement / Clean Room": (0.24, 2, 1.9, 0.75),
    "Creative Delays": (0.18, 4, 2.0, 0.55),
    "Budget Freeze": (0.16, 3, 1.5, 1.35),
    "Legal / IO Terms": (0.12, 3, 1.9, 0.55),
    "Competing Network": (0.12, 2, 1.3, 1.10),
    "Audience Approval": (0.10, 1, 1.6, 0.45),
    "Inventory Availability": (0.08, 3, 1.3, 0.50),
}
LOST_REASON = {
    "Measurement / Clean Room": "Measurement requirements not met", "Creative Delays": "Creative not delivered in time",
    "Budget Freeze": "Brand budget cut or reallocated", "Legal / IO Terms": "IO terms not agreed",
    "Competing Network": "Lost to competing network", "Audience Approval": "Audience / targeting not approved",
    "Inventory Availability": "Inventory unavailable", None: "Brand deprioritized",
}
MONTH_WEIGHT = {2: 0.8, 3: 0.9, 4: 0.9, 5: 1.0, 6: 1.0, 7: 1.15, 8: 1.2, 9: 1.0, 10: 1.05, 11: 1.45, 12: 1.4, 1: 0.65}
THEMES = ["holiday", "back-to-school", "New Year wellness", "summer grilling", "game day", "spring refresh",
          "new product launch", "always-on search", "Canada Day", "Thanksgiving", "Black Friday", "Mother's Day"]
```

 ## Helpers

```python
B62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def sfid(prefix: str, n: int) -> str:
    """Salesforce-style 18 char record Id (3 char key prefix + org pod + sequence + checksum)."""
    x, s = n + 7_340_033, ""
    while x:
        x, r = divmod(x, 62)
        s = B62[r] + s
    core = prefix + "5Hn" + s.rjust(9, "0")
    h = hashlib.md5(core.encode()).digest()
    return core + "".join(B62[b % 62] for b in h[:3])


def h32(s: str) -> int:
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)


def d2ts(d):
    return EPOCH + pd.to_timedelta(d, unit="D")


def ts2d(ts):
    return (pd.Timestamp(ts) - EPOCH) / pd.Timedelta(days=1)


def biz_time(rng, day_float):
    """Snap a fractional day to a business-hours timestamp (8:00-18:00)."""
    day = math.floor(day_float)
    wd = (EPOCH + pd.Timedelta(days=day)).weekday()
    if wd >= 5:
        day += 7 - wd
    return day + (8 + rng.random() * 10) / 24


def sfdt(ts) -> str:
    return pd.Timestamp(ts).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def sfd(ts) -> str:
    return pd.Timestamp(ts).strftime("%Y-%m-%d")


def fiscal_year_of(ts):
    ts = pd.Timestamp(ts)
    return ts.year + 1 if ts.month >= 2 else ts.year


rng = np.random.default_rng(SEED)
```

 ## Users (sellers & sales leadership)

```python
users, uid = [], 0
used_names = set()


def person_name():
    while True:
        n = (FIRST[rng.integers(len(FIRST))], LAST[rng.integers(len(LAST))])
        if n not in used_names:
            used_names.add(n)
            return n


managers = {}
for region in REGIONS:
    for k in range(2):
        f, l = person_name()
        uid += 1
        u = dict(Id=sfid("005", uid), FirstName=f, LastName=l, Name=f"{f} {l}",
                 Email=f"{f.lower()}.{l.lower()}@northpeakmedia.com", Title="Regional Sales Director",
                 Department="NorthPeak Media+ Sales", Sales_Region__c=region, ManagerId=None, IsActive=True,
                 CreatedDate=sfdt(pd.Timestamp("2021-03-01") + pd.Timedelta(days=int(rng.integers(0, 600)))),
                 skill=0.0, tenure=0.0)
        users.append(u)
        managers.setdefault(region, []).append(u["Id"])

for region, n in REGIONS.items():
    for k in range(n):
        f, l = person_name()
        uid += 1
        tenure = float(np.clip(rng.gamma(2.2, 1.6), 0.2, 14))
        title = "Group Account Director" if tenure > 7 and rng.random() < .5 else (
            "Senior Account Director" if tenure > 3.5 else "Account Director")
        hire = pd.Timestamp("2026-11-01") - pd.Timedelta(days=int(tenure * 365))
        users.append(dict(Id=sfid("005", uid), FirstName=f, LastName=l, Name=f"{f} {l}",
                          Email=f"{f.lower()}.{l.lower()}@northpeakmedia.com", Title=title,
                          Department="NorthPeak Media+ Sales", Sales_Region__c=region,
                          ManagerId=managers[region][k % 2], IsActive=True, CreatedDate=sfdt(hire),
                          skill=float(rng.normal(0.15 * min(tenure, 6) - 0.45, 0.8)), tenure=tenure))
users_df = pd.DataFrame(users)
sellers_df = users_df[users_df.Title != "Regional Sales Director"].reset_index(drop=True)
print("users:", len(users_df), "sellers:", len(sellers_df))
```

**Output:**
```
users: 128 sellers: 120
```

 ## Accounts (advertisers) & contacts

```python
TIERS = {"Strategic": (35, 15.5e6, 0.40, 620e3), "Key": (85, 4.6e6, 0.42, 330e3),
         "Growth": (160, 1.45e6, 0.48, 175e3), "Emerging": (140, 0.40e6, 0.50, 72e3)}
JOIN_FY = {"Strategic": [1, 0, 0], "Key": [0.95, 0.05, 0], "Growth": [0.80, 0.13, 0.07], "Emerging": [0.50, 0.27, 0.23]}
WIN_P = {"Strategic": 0.97, "Key": 0.93, "Growth": 0.86, "Emerging": 0.76}
REGION_W = {"East": 0.32, "Central": 0.28, "West": 0.27, "Canada": 0.13}

cat_names = list(CATEGORIES)
cat_w = np.array([CATEGORIES[c][0] for c in cat_names]); cat_w /= cat_w.sum()
accounts, contacts, used_brand = [], [], set()
aid = cid = 0
for tier, (count, med, sig, _) in TIERS.items():
    for _ in range(count):
        cat = cat_names[rng.choice(len(cat_names), p=cat_w)]
        while True:
            name = f"{NAME_PREFIX[rng.integers(len(NAME_PREFIX))]} {CATEGORY_SUFFIX[cat][rng.integers(7)]}"
            if name not in used_brand:
                used_brand.add(name)
                break
        region = list(REGION_W)[rng.choice(4, p=list(REGION_W.values()))]
        pool = sellers_df[sellers_df.Sales_Region__c == region]
        if tier in ("Strategic", "Key"):
            pool = pool[pool.Title != "Account Director"] if (pool.Title != "Account Director").any() else pool
        owner = pool.iloc[rng.integers(len(pool))]
        aid += 1
        join = 2025 + int(rng.choice(3, p=JOIN_FY[tier]))
        slug = "".join(ch for ch in name.lower().replace("&", "and") if ch.isalnum())[:18]
        acc = dict(Id=sfid("001", aid), Name=name, Type="Advertiser", Industry="Consumer Packaged Goods",
                   Category__c=cat, Advertiser_Tier__c=tier, Sales_Region__c=region, OwnerId=owner.Id,
                   Agency_of_Record__c=AGENCIES[rng.choice(len(AGENCIES), p=[.2, .16, .14, .14, .12, .1, .14])],
                   BillingCity=None, BillingState=REGION_STATES[region][rng.integers(len(REGION_STATES[region]))],
                   BillingCountry="Canada" if region == "Canada" else "United States", Website=f"www.{slug}.com",
                   AnnualRevenue=float(round(med * rng.uniform(40, 120), -5)),
                   CreatedDate=sfdt(FISCAL_YEARS[join][0] - pd.Timedelta(days=int(rng.integers(90, 200)))),
                   join_fy=join, base_amount=float(med * rng.lognormal(0, sig)), growth=float(rng.normal(1.17, .1)),
                   domain=f"{slug}.com")
        accounts.append(acc)
        for k in range(int(rng.integers(2, 6))):
            f, l = person_name() if len(used_names) < 4000 else (FIRST[rng.integers(70)], LAST[rng.integers(66)])
            cid += 1
            title = ["Brand Manager", "Shopper Marketing Manager", "Director, Retail Media", "Media Director (Agency)",
                     "Associate Brand Manager", "VP Marketing"][k % 6]
            contacts.append(dict(Id=sfid("003", cid), AccountId=acc["Id"], FirstName=f, LastName=l,
                                 Title=title, Email=f"{f[0].lower()}{l.lower()}@{acc['domain']}",
                                 Phone=f"+1-{rng.integers(201, 989)}-{rng.integers(200, 999)}-{rng.integers(1000, 9999)}",
                                 CreatedDate=acc["CreatedDate"]))
acc_df = pd.DataFrame(accounts)
con_df = pd.DataFrame(contacts)
print("accounts:", len(acc_df), "contacts:", len(con_df))
```

**Output:**
```
accounts: 420 contacts: 1449
```

 ## Opportunities (annual JBP commitments + incremental + FY28 pipeline)

```python
opps, oid = [], 0
for a in accounts:
    amt = a["base_amount"]
    for fy in (2025, 2026, 2027):
        if fy > 2025:
            amt *= a["growth"]
        if fy < a["join_fy"]:
            continue
        fs, fe = FISCAL_YEARS[fy]
        oid += 1
        won = rng.random() < WIN_P[a["Advertiser_Tier__c"]]
        created = fs - pd.Timedelta(days=float(rng.uniform(55, 110)))
        close = fs + pd.Timedelta(days=float(rng.uniform(-25, 30)))
        opps.append(dict(Id=sfid("006", oid), AccountId=a["Id"], OwnerId=a["OwnerId"],
                         Name=f"{a['Name']} - FY{fy % 100} JBP", Type="Renewal" if fy > a["join_fy"] else "New Business",
                         Amount=float(round(amt, -3)), CloseDate=close, CreatedDate=created, Fiscal_Year__c=f"FY{fy % 100}",
                         Commitment_Start__c=fs, Commitment_End__c=fe, won=won, tier=a["Advertiser_Tier__c"],
                         category=a["Category__c"], region=a["Sales_Region__c"], is_jbp=True))
        # mid-year incremental commitments
        if won and rng.random() < 0.22:
            oid += 1
            c2 = fs + pd.Timedelta(days=float(rng.uniform(90, 230)))
            opps.append(dict(Id=sfid("006", oid), AccountId=a["Id"], OwnerId=a["OwnerId"],
                             Name=f"{a['Name']} - FY{fy % 100} Incremental", Type="Incremental",
                             Amount=float(round(amt * rng.uniform(0.08, 0.22), -3)), CloseDate=c2,
                             CreatedDate=c2 - pd.Timedelta(days=float(rng.uniform(20, 45))), Fiscal_Year__c=f"FY{fy % 100}",
                             Commitment_Start__c=c2, Commitment_End__c=fe, won=rng.random() < 0.8,
                             tier=a["Advertiser_Tier__c"], category=a["Category__c"], region=a["Sales_Region__c"],
                             is_jbp=False))
    # FY28 JBP negotiations in flight
    if rng.random() < 0.78:
        oid += 1
        created = pd.Timestamp("2026-09-20") + pd.Timedelta(days=float(rng.uniform(0, 66)))
        opps.append(dict(Id=sfid("006", oid), AccountId=a["Id"], OwnerId=a["OwnerId"], Name=f"{a['Name']} - FY28 JBP",
                         Type="Renewal" if a["join_fy"] < 2028 else "New Business",
                         Amount=float(round(amt * a["growth"] * rng.uniform(0.9, 1.15), -3)),
                         CloseDate=pd.Timestamp("2027-01-10") + pd.Timedelta(days=float(rng.uniform(0, 50))),
                         CreatedDate=created, Fiscal_Year__c="FY28", Commitment_Start__c=pd.Timestamp("2027-02-01"),
                         Commitment_End__c=pd.Timestamp("2028-01-31 23:59:59"), won=None, tier=a["Advertiser_Tier__c"],
                         category=a["Category__c"], region=a["Sales_Region__c"], is_jbp=True))
opp_df = pd.DataFrame(opps)
# Calibrate committed totals to NorthPeak Media+ scale (FY27 committed ~ $2.05B)
fy27_won = opp_df[(opp_df.Fiscal_Year__c == "FY27") & (opp_df.won == True)].Amount.sum()
opp_df["Amount"] = (opp_df.Amount * (2.05e9 / fy27_won)).round(-3)
print(opp_df.groupby(["Fiscal_Year__c", "won"], dropna=False).Amount.agg(["count", "sum"]))
```

**Output:**
```
                      count           sum
Fiscal_Year__c won                       
FY25           True     312  1.387463e+09
               False     62  9.524000e+07
FY26           True     371  1.669245e+09
               False     67  1.526290e+08
FY27           True     415  2.050012e+09
               False     86  1.468720e+08
FY28           NaN      318  1.992316e+09
```

 ## Media campaigns & their stage lifecycle

```python
seller_skill = dict(zip(sellers_df.Id, sellers_df.skill))
acc_by_id = {a["Id"]: a for a in accounts}
prod_names = list(AD_PRODUCTS); prod_w = np.array([AD_PRODUCTS[p][0] for p in prod_names])
comp_names = list(COMPETITORS); comp_w = np.array(list(COMPETITORS.values()))
blk_names = list(BLOCKERS); blk_w = np.array([BLOCKERS[b][0] for b in blk_names]); blk_w /= blk_w.sum()


def month_weighted_start(lo, hi):
    days = pd.date_range(lo.normalize(), hi.normalize(), freq="D")
    w = np.array([MONTH_WEIGHT[d.month] for d in days])
    return days[rng.choice(len(days), p=w / w.sum())] + pd.Timedelta(hours=0)


def measurement_path(fy):
    clean = {2025: 0.17, 2026: 0.27, 2027: 0.37}[fy]
    incr = 0.14
    r = rng.random()
    return "Clean Room Closed-Loop" if r < clean else ("Incrementality Test" if r < clean + incr else "Standard Reporting")


campaigns, mid = [], 0


def simulate_campaign(opp, budget, created, intended_start, depth=0):
    """Simulate one campaign through C1..C6 and return the campaign record (with timeline)."""
    global mid
    mid += 1
    fy = int("20" + opp.Fiscal_Year__c[2:])
    fs, fe = FISCAL_YEARS[fy]
    a = acc_by_id[opp.AccountId]
    product = prod_names[rng.choice(len(prod_names), p=prod_w)]
    lo, hi = AD_PRODUCTS[product][1]
    length = float(rng.uniform(lo, hi))
    anchored = rng.random() < 0.4  # event-anchored flights cannot slide
    planned_end = min(intended_start + pd.Timedelta(days=length), fe)
    mpath = measurement_path(fy)
    competitor = comp_names[rng.choice(len(comp_names), p=comp_w)]
    if rng.random() < 0.43:
        if mpath == "Clean Room Closed-Loop" and rng.random() < 0.55:
            blocker = "Measurement / Clean Room"
        elif competitor != "None" and rng.random() < 0.35:
            blocker = "Competing Network"
        else:
            blocker = blk_names[rng.choice(len(blk_names), p=blk_w)]
    else:
        blocker = None
    engagement = float(rng.normal(0, 1))
    skill = seller_skill.get(opp.OwnerId, 0.0)
    _, cat_mult, cat_loss = CATEGORIES[a["Category__c"]]
    tier_loss = {"Strategic": -0.45, "Key": -0.15, "Growth": 0.05, "Emerging": 0.3}[a["Advertiser_Tier__c"]]
    t = ts2d(created)
    timeline = [(0, t)]
    outcome, lost_stage, blocker_emerged_at = None, None, None
    for s in range(4):  # decisions at the end of C1..C4
        mult = cat_mult * math.exp(-0.28 * engagement - 0.08 * skill + rng.normal(0, 0.42))
        loss = STAGE_LOSS_LOGIT[s] + cat_loss + tier_loss - 0.55 * engagement - 0.25 * skill
        if s == 2 and mpath == "Clean Room Closed-Loop":
            mult *= 2.1; loss += 0.85
        if s == 2 and mpath == "Incrementality Test":
            mult *= 1.4; loss += 0.3
        if s in (2, 3) and competitor != "None":
            loss += 0.45
        if blocker and BLOCKERS[blocker][1] == s:
            mult *= BLOCKERS[blocker][2]; loss += BLOCKERS[blocker][3]
            blocker_emerged_at = t + rng.uniform(0.5, 4)
        if s == 3:  # quarter-end urgency closes IOs faster
            q_end_gap = (pd.Timestamp(d2ts(t)).to_period("Q-JAN").end_time - d2ts(t)).days
            if q_end_gap < 21:
                mult *= 0.8
        dur = STAGE_MEDIAN_DAYS[s] * mult
        loss += 0.55 * math.log(max(mult, 0.2))
        t_next = t + dur
        if rng.random() < 1 / (1 + math.exp(-loss)):
            outcome, lost_stage = "Lost", s
            timeline.append((7, t_next))
            break
        timeline.append((s + 1, t_next))
        t = t_next
    launch = None
    if outcome is None:  # C5 IO Signed -> trafficking & creative
        setup = 6 * math.exp(rng.normal(0, 0.35))
        if blocker == "Creative Delays":
            blocker_emerged_at = t + rng.uniform(0.5, 3)
            setup *= BLOCKERS[blocker][2] * rng.uniform(1.0, 1.8)
        launch = max(ts2d(intended_start), t + setup)
        if anchored:
            end = ts2d(planned_end)
        else:
            end = min(launch + (ts2d(planned_end) - ts2d(intended_start)), ts2d(fe))
        loss5 = STAGE_LOSS_LOGIT[4] + (BLOCKERS[blocker][3] if blocker == "Creative Delays" else 0)
        if end - launch < 7 or rng.random() < 1 / (1 + math.exp(-loss5)):
            outcome, lost_stage = "Lost", 4
            timeline.append((7, min(launch, t + setup + 2)))
            launch = None
        else:
            timeline.append((5, launch))
            timeline.append((6, end))
            outcome = "Completed"
    planned_days = max(ts2d(planned_end) - ts2d(intended_start), 1)
    delivered = 0.0
    if launch is not None:
        delivered = budget * min((end - launch) / planned_days, 1.0) * float(np.clip(rng.normal(0.975, 0.025), 0.86, 1.0))
    reason = None
    if outcome == "Lost":
        reason = LOST_REASON[blocker] if blocker and (rng.random() < 0.7) else (
            "Missed flight window" if lost_stage == 4 else LOST_REASON[None])
        if reason == "Brand deprioritized" and engagement < -0.8:
            reason = "No response from brand"
    rec = dict(Id=sfid("a1N", mid), Opportunity__c=opp.Id, Account__c=opp.AccountId, OwnerId=opp.OwnerId,
               Name=f"{a['Name'].split(' ')[0]} {THEMES[rng.integers(len(THEMES))].title()} {product} FY{fy % 100}",
               Ad_Product__c=product, Measurement_Path__c=mpath, Primary_Competitor__c=competitor,
               Planned_Budget__c=float(round(budget, -2)), Flight_Start__c=intended_start,
               Flight_End__c=planned_end, Event_Anchored__c=anchored, Lost_Reason__c=reason,
               timeline=timeline, outcome=outcome, launch=launch, actual_end=(end if launch is not None else None),
               delivered=delivered, blocker=blocker, blocker_emerged_at=blocker_emerged_at, engagement=engagement,
               created_d=ts2d(created), fy=fy, u_tag=float(rng.random()), u_health=float(rng.random()),
               replacement=depth > 0)
    campaigns.append(rec)
    # sellers re-plan part of lost budget if there is time left in the commitment window
    if outcome == "Lost" and depth == 0:
        lost_t = timeline[-1][1]
        if lost_t < ts2d(fe) - 80 and rng.random() < 0.38:
            c2 = d2ts(lost_t + rng.uniform(4, 20))
            st2 = d2ts(max(ts2d(c2) + rng.uniform(35, 60), ts2d(intended_start)))
            if st2 < fe - pd.Timedelta(days=21):
                simulate_campaign(opp, budget * rng.uniform(0.6, 0.95), c2, st2, depth=1)
    return rec


won = opp_df[opp_df.won == True]
for opp in won.itertuples():
    fy = int("20" + opp.Fiscal_Year__c[2:])
    fs, fe = FISCAL_YEARS[fy]
    avg = TIERS[opp.tier][3]
    n = int(np.clip(round(opp.Amount / avg * rng.uniform(0.8, 1.2)), 2, 90))
    coverage = rng.uniform(0.9, 1.05)  # share of commitment the seller actually plans into campaigns
    budgets = rng.dirichlet(np.full(n, 2.2)) * opp.Amount * coverage
    win_start = max(opp.Commitment_Start__c, opp.CloseDate) + pd.Timedelta(days=7)
    for b in budgets:
        start = month_weighted_start(win_start, fe - pd.Timedelta(days=21))
        created = start - pd.Timedelta(days=float(rng.uniform(40, 85)))
        created = max(created, opp.CloseDate - pd.Timedelta(days=20))
        simulate_campaign(opp, b, created, start)
camp_df = pd.DataFrame(campaigns)
print("campaigns:", len(camp_df))
print(camp_df.groupby("fy").agg(n=("Id", "count"), budget=("Planned_Budget__c", "sum"), delivered=("delivered", "sum"),
                                 lost=("outcome", lambda s: (s == "Lost").mean())))
```

**Output:**
```
campaigns: 17512
         n        budget     delivered      lost
fy                                              
2025  4446  1.407284e+09  1.131639e+09  0.165992
2026  5670  1.671433e+09  1.324656e+09  0.172310
2027  7396  2.069769e+09  1.578279e+09  0.203624
```

 ## Activities (Tasks) and seller call notes

```python
OPENERS = {
    "Call": ["Call with {c} ({t}).", "Quick call with {c}.", "Phone sync with {c} re: {n}.", "Spoke with {c} ({t})."],
    "Meeting": ["Met with the {b} brand team.", "Working session with {c} and the {ag} team.",
                "Quarterly business review with {b}.", "In-person meeting with {c} ({t})."],
    "Email": ["Email thread with {c}:", "Follow-up email from {c}:", "Emailed {c} the latest plan."],
}
STAGE_LINES = [
    ["Received the brief for {p} supporting {th}.", "Brief came in for a {th} push on {p}.",
     "{c} shared objectives for the {th} campaign."],
    ["Walked through audience strategy and flighting options.", "Reviewed plan options and audience segments.",
     "Building the media plan; aligned on KPIs and timing."],
    ["Presented the proposal at ${k}k across {p}.", "Sent proposal and measurement plan, ${k}k.",
     "Reviewed the proposal deck and forecasted reach."],
    ["IO redlines in progress.", "Working through IO rates and makegood language.", "IO out for signature."],
    ["IO countersigned; trafficking in progress.", "Signed IO received, setting up line items.",
     "Campaign set up, waiting on go-live."],
    ["Campaign live, pacing {pace}% with ROAS {roas}.", "Mid-flight check-in: pacing {pace}%, ROAS {roas}.",
     "Shared mid-flight results; brand happy with ROAS {roas}."],
]
BLOCKER_LINES = {
    "Measurement / Clean Room": [
        "Brand insights team wants closed-loop sales attribution through the clean room before they release budget.",
        "Still waiting on the clean room match-rate test; their analytics lead won't sign off until they see the incrementality methodology.",
        "They're asking for SKU-level attributed sales and a holdout design. Measurement plan is not agreed yet.",
        "Measurement is the sticking point: they want third-party verification of in-store lift.",
        "Clean room onboarding is stuck on their side; data team still configuring the match keys.",
        "Analytics team wants a test/control readout methodology before committing."],
    "Creative Delays": [
        "Creative assets still not delivered by the agency; launch at risk.",
        "Waiting on final creative. Brand's design team is two weeks behind.",
        "Creative failed our ad specs review, resubmission pending.",
        "Agency hasn't sent the video spots yet, so we can't traffic.",
        "Still missing product images and copy for the display units."],
    "Budget Freeze": [
        "Brand froze discretionary media spend for the quarter pending their earnings.",
        "{c} mentioned budget being pulled back into trade promotion.",
        "Their finance team is re-forecasting; media dollars on hold until next month.",
        "Brand reallocating budget to price investment, campaign may be cut.",
        "Spend approvals paused by their CFO office."],
    "Legal / IO Terms": [
        "IO stuck in their legal review over indemnification language.",
        "Procurement pushing back on our standard terms and the cancellation clause.",
        "Redlines on the IO came back again; payment terms (net 90) are the issue.",
        "Their legal team wants changes to the data usage clause before signing."],
    "Competing Network": [
        "They mentioned {comp} is offering bonus impressions for the same flight.",
        "Brand is comparing our proposal with a {comp} package at a lower CPM.",
        "Heard the agency is shifting part of this budget to {comp}.",
        "{c} said {comp} came in with a bigger co-op offer."],
    "Audience Approval": [
        "Brand compliance hasn't approved the audience segments yet.",
        "Targeting approval pending. They want to exclude certain shopper segments.",
        "Their privacy team is reviewing whether lookalike audiences are allowed.",
        "Audience definitions still under review by their regulatory team."],
    "Inventory Availability": [
        "Homepage takeover sold out for their dates; looking at alternatives.",
        "Not enough in-store screen inventory in the requested markets.",
        "Avails are tight for the holiday window; may need to shift dates.",
        "Requested placements oversubscribed for the flight; proposing substitutes."],
}
POS = ["Good energy on the call.", "Contact is responsive and engaged.", "They're excited after last flight's results.",
       "Strong alignment with their brand plan.", ""]
NEG = ["Slow to respond lately.", "Hard to get time with the decision maker.", "Follow-ups unanswered for a week.",
       "Tone was lukewarm.", "Contact seemed distracted; priorities may be shifting."]
NEXT = ["Next step: send revised plan by Friday.", "Following up Thursday.", "Scheduled a recap for next week.",
        "Need to escalate to their VP Marketing.", "Will loop in our measurement team.", "Next step: confirm budget split.",
        ""]

contacts_by_acc = {k: g.to_dict("records") for k, g in con_df.groupby("AccountId")}
tasks, tid = [], 0
for c in campaigns:
    tl = c["timeline"]
    a = acc_by_id[c["Account__c"]]
    cons = contacts_by_acc[c["Account__c"]]
    lam_mult = math.exp(0.45 * c["engagement"])
    segs = []
    for i in range(len(tl) - 1):
        s, t0 = tl[i]
        t1 = tl[i + 1][1]
        if s > 5:
            continue
        ending_lost = tl[i + 1][0] == 7
        segs.append((s, t0, t1, ending_lost))
    if c["outcome"] is None:
        continue
    for s, t0, t1, ending_lost in segs:
        span = max(t1 - t0, 0.5)
        k = rng.poisson(STAGE_ACTIVITY_PER_WEEK[s] * lam_mult * span / 7 + (0.6 if s < 5 else 0))
        hi = t0 + span * (0.55 if ending_lost else 1.0)
        if s < 5 and span > 14:  # long stalls go quiet
            hi = min(hi, t0 + 14 + (span - 14) * 0.35)
        for _ in range(k):
            tt = biz_time(rng, rng.uniform(t0, hi))
            ttype = ["Email", "Call", "Meeting"][rng.choice(3, p=[0.5, 0.3, 0.2])]
            con = cons[rng.integers(len(cons))]
            desc = None
            if (ttype != "Email" and rng.random() < 0.2) or (ttype == "Email" and rng.random() < 0.04):
                fmt = dict(c=con["FirstName"], t=con["Title"], n=c["Name"], b=a["Name"], ag=a["Agency_of_Record__c"],
                           p=c["Ad_Product__c"], th=THEMES[rng.integers(len(THEMES))], k=int(c["Planned_Budget__c"] / 1000),
                           pace=int(rng.uniform(88, 104)), roas=round(float(rng.uniform(1.8, 5.5)), 1),
                           comp=c["Primary_Competitor__c"] if c["Primary_Competitor__c"] != "None" else "another retail network")
                parts = [OPENERS[ttype][rng.integers(len(OPENERS[ttype]))],
                         STAGE_LINES[s][rng.integers(len(STAGE_LINES[s]))]]
                note_blocker = None
                if c["blocker"] and c["blocker_emerged_at"] is not None and tt >= c["blocker_emerged_at"] and rng.random() < 0.8:
                    parts.append(BLOCKER_LINES[c["blocker"]][rng.integers(len(BLOCKER_LINES[c["blocker"]]))])
                    note_blocker = c["blocker"]
                mood = c["engagement"] + rng.normal(0, 0.7) - (0.6 if ending_lost and tt > t0 + span * 0.3 else 0)
                parts.append(POS[rng.integers(len(POS))] if mood > 0 else NEG[rng.integers(len(NEG))])
                parts.append(NEXT[rng.integers(len(NEXT))])
                desc = " ".join(p for p in parts if p).format(**fmt)
            tid += 1
            subj = {"Email": "Email: ", "Call": "Call: ", "Meeting": "Meeting: "}[ttype] + c["Name"]
            tasks.append(dict(Id=sfid("00T", tid), WhatId=c["Id"], WhoId=con["Id"], OwnerId=c["OwnerId"],
                              Subject=subj, Type=ttype, Status="Completed", Priority="Normal",
                              ActivityDate=sfd(d2ts(tt)), CreatedDate=d2ts(tt), Description=desc,
                              t=tt))
task_df = pd.DataFrame(tasks)
print("tasks:", len(task_df), "with notes:", task_df.Description.notna().sum())
```

**Output:**
```
tasks: 347617 with notes: 41850
```

 ## Point-in-time state & extract writer

```python
cut_backfill = ts2d(BACKFILL_CUTOFF)
inc_lo = ts2d(pd.Timestamp(INCREMENT_DATE))
inc_hi = inc_lo + 1 - 1e-6
as_of = cut_backfill if MODE == "backfill" else inc_hi


def campaign_state(c, t):
    """Salesforce record for campaign c as it looked at time t (None if not created yet)."""
    if c["created_d"] > t:
        return None
    entries = [(s, ts) for s, ts in c["timeline"] if ts <= t]
    s, entered = entries[-1]
    stage = STAGES[s]
    days = t - entered
    if s <= 4:
        norm = days / (STAGE_MEDIAN_DAYS[s] if s < 4 else 10)
        h = c["u_health"]
        health = ("Red" if h < 0.12 else "Yellow" if h < 0.45 else "Green") if norm > 2.2 else (
            "Red" if h < 0.03 else "Yellow" if h < 0.13 else "Green")
    elif s == 7:
        health = "Red" if c["u_health"] < 0.6 else "Yellow"
    else:
        health = "Green"
    blocker_tag = None
    if c["blocker"] and c["blocker_emerged_at"] is not None and t >= c["blocker_emerged_at"] + 2 and c["u_tag"] < 0.33:
        blocker_tag = c["blocker"]
    creative = "Ready" if s >= 5 else ("In Progress" if s >= 3 else "Not Started")
    if c["blocker"] == "Creative Delays" and s == 4:
        creative = "In Progress"
    last_mod = max(entered, c["created_d"])
    return dict(Id=c["Id"], Name=c["Name"], Opportunity__c=c["Opportunity__c"], Account__c=c["Account__c"],
                OwnerId=c["OwnerId"], Stage__c=stage, Stage_Entered_Date__c=sfdt(d2ts(entered)),
                Ad_Product__c=c["Ad_Product__c"], Measurement_Path__c=c["Measurement_Path__c"],
                Primary_Competitor__c=c["Primary_Competitor__c"], Planned_Budget__c=c["Planned_Budget__c"],
                Flight_Start__c=sfd(c["Flight_Start__c"]), Flight_End__c=sfd(c["Flight_End__c"]),
                Event_Anchored__c=c["Event_Anchored__c"], Creative_Status__c=creative, Health__c=health,
                Blocker__c=blocker_tag, Lost_Reason__c=c["Lost_Reason__c"] if stage == "Lost" else None,
                Replacement_Campaign__c=c["replacement"],
                CreatedDate=sfdt(d2ts(c["created_d"])), LastModifiedDate=sfdt(d2ts(last_mod)),
                SystemModstamp=sfdt(d2ts(last_mod)), IsDeleted=False)


def opp_state(o, t):
    created = ts2d(o.CreatedDate)
    if created > t:
        return None
    close = ts2d(o.CloseDate)
    if o.won is None or (isinstance(o.won, float) and math.isnan(o.won)):  # open FY28 pipeline
        frac = (t - created) / max(close - created, 1)
        stage = ["Prospecting", "Needs Analysis", "Proposal", "Negotiation"][min(int(frac * 4 + (h32(o.Id) % 3) * 0.4), 3)]
        last = created + (t - created) * 0.8
    elif close <= t:
        stage = "Closed Won" if o.won else "Closed Lost"
        last = close
    else:
        stage = "Negotiation"
        last = created + (t - created) * 0.7
    prob = {"Prospecting": 10, "Needs Analysis": 25, "Proposal": 50, "Negotiation": 75, "Closed Won": 100, "Closed Lost": 0}[stage]
    fc = {"Prospecting": "Pipeline", "Needs Analysis": "Pipeline", "Proposal": "Best Case", "Negotiation": "Commit",
          "Closed Won": "Closed", "Closed Lost": "Omitted"}[stage]
    loss = None
    if stage == "Closed Lost":
        loss = ["Budget moved to competing network", "Brand reduced retail media investment", "Pricing / CPM",
                "Measurement requirements not met"][h32(o.Id) % 4]
    return dict(Id=o.Id, AccountId=o.AccountId, OwnerId=o.OwnerId, Name=o.Name, Type=o.Type, StageName=stage,
                Amount=o.Amount, Probability=prob, ForecastCategoryName=fc, CloseDate=sfd(o.CloseDate),
                Fiscal_Year__c=o.Fiscal_Year__c, Commitment_Start__c=sfd(o.Commitment_Start__c),
                Commitment_End__c=sfd(o.Commitment_End__c), LossReason__c=loss, CreatedDate=sfdt(o.CreatedDate),
                LastModifiedDate=sfdt(d2ts(last)), SystemModstamp=sfdt(d2ts(last)), IsDeleted=False)


def write(obj, df, tag):
    path = f"{LANDING}/sfdc/{obj}" if obj != "delivery" else f"{LANDING}/adplatform/delivery"
    os.makedirs(path, exist_ok=True)
    fname = f"{path}/{obj}_{tag}.csv"
    df.to_csv(fname, index=False)
    print(f"  wrote {len(df):>8,} rows -> {fname}")
    return len(df)


summary = {}
tag = "backfill_20261125" if MODE == "backfill" else f"incr_{INCREMENT_DATE.replace('-', '')}"
lo = -1e9 if MODE == "backfill" else inc_lo
hi = as_of
```

 ## Write extracts

```python
USER_COLS = ["Id", "FirstName", "LastName", "Name", "Email", "Title", "Department", "Sales_Region__c", "ManagerId",
             "IsActive", "CreatedDate"]
ACC_COLS = ["Id", "Name", "Type", "Industry", "Category__c", "Advertiser_Tier__c", "Sales_Region__c", "OwnerId",
            "Agency_of_Record__c", "BillingState", "BillingCountry", "Website", "AnnualRevenue", "CreatedDate"]
CON_COLS = ["Id", "AccountId", "FirstName", "LastName", "Title", "Email", "Phone", "CreatedDate"]
TASK_COLS = ["Id", "WhatId", "WhoId", "OwnerId", "Subject", "Type", "Status", "Priority", "ActivityDate",
             "Description", "CreatedDate", "SystemModstamp", "IsDeleted"]

if MODE == "backfill":
    u = users_df[USER_COLS].copy(); u["SystemModstamp"] = u.CreatedDate; u["IsDeleted"] = False
    summary["User"] = write("User", u, tag)
    a = acc_df[ACC_COLS].copy(); a["SystemModstamp"] = a.CreatedDate; a["IsDeleted"] = False
    summary["Account"] = write("Account", a, tag)
    c = con_df[CON_COLS].copy(); c["SystemModstamp"] = c.CreatedDate; c["IsDeleted"] = False
    summary["Contact"] = write("Contact", c, tag)

# Opportunities: backfill = all as of cutoff; increment = records modified that day
opp_rows = []
for o in opp_df.itertuples():
    st = opp_state(o, hi)
    if st is None:
        continue
    if MODE == "backfill" or ts2d(pd.Timestamp(st["SystemModstamp"][:19])) >= lo:
        opp_rows.append(st)
if MODE == "increment":  # FY28 negotiations progress daily: a few deals move stage / amount
    rs = np.random.default_rng(int(INCREMENT_DATE.replace("-", "")))
    open28 = opp_df[(opp_df.Fiscal_Year__c == "FY28")].sample(18, random_state=int(INCREMENT_DATE[-2:]))
    for o in open28.itertuples():
        st = opp_state(o, hi)
        if st is None:
            continue
        st["StageName"] = rs.choice(["Proposal", "Negotiation"])
        st["Probability"] = 50 if st["StageName"] == "Proposal" else 75
        st["ForecastCategoryName"] = "Best Case" if st["StageName"] == "Proposal" else "Commit"
        st["Amount"] = float(round(o.Amount * rs.uniform(0.95, 1.08), -3))
        st["LastModifiedDate"] = st["SystemModstamp"] = sfdt(d2ts(inc_lo + rs.uniform(0.35, 0.7)))
        opp_rows.append(st)
opp_out = pd.DataFrame(opp_rows).drop_duplicates("Id", keep="last")
summary["Opportunity"] = write("Opportunity", opp_out, tag)

# Campaigns
camp_rows, hist_rows, hid = [], [], 0
for c in campaigns:
    st = campaign_state(c, hi)
    if st is None:
        continue
    changed = max(ts for s, ts in c["timeline"] if ts <= hi)
    if MODE == "backfill" or changed >= lo or c["created_d"] >= lo:
        camp_rows.append(st)
    prev = None
    for i, (s, ts) in enumerate(c["timeline"]):
        if ts > hi:
            break
        if prev is not None and ts >= lo:
            hist_rows.append(dict(Id=sfid("017", int(hashlib.md5(f"{c['Id']}{i}".encode()).hexdigest()[:8], 16)),
                                  ParentId=c["Id"], Field="Stage__c", OldValue=STAGES[prev], NewValue=STAGES[s],
                                  CreatedById=c["OwnerId"], CreatedDate=sfdt(d2ts(ts)), IsDeleted=False))
        prev = s
camp_out = pd.DataFrame(camp_rows)
if MODE == "backfill":  # extracts are never perfectly clean
    dq = np.random.default_rng(7)
    dupes = camp_out.sample(int(len(camp_out) * 0.002), random_state=1)
    bad = camp_out.sample(9, random_state=2).copy(); bad["Planned_Budget__c"] = -bad["Planned_Budget__c"]
    bad["Id"] = [sfid("a1N", 900000 + i) for i in range(len(bad))]
    orphan = camp_out.sample(5, random_state=3).copy(); orphan["Opportunity__c"] = None
    orphan["Id"] = [sfid("a1N", 910000 + i) for i in range(len(orphan))]
    camp_out = pd.concat([camp_out, dupes, bad, orphan], ignore_index=True)
else:  # a couple of duplicate campaigns get merged/deleted by sales ops each day
    dele = camp_out.head(2).copy(); dele["IsDeleted"] = True
    camp_out = pd.concat([camp_out, dele], ignore_index=True) if len(camp_out) > 5 else camp_out
summary["Media_Campaign__c"] = write("Media_Campaign__c", camp_out, tag)
summary["Media_Campaign__History"] = write("Media_Campaign__History", pd.DataFrame(hist_rows), tag)

# Tasks
tk = task_df[(task_df.t <= hi) & (task_df.t >= lo)].copy()
tk["CreatedDate"] = tk.CreatedDate.map(sfdt); tk["SystemModstamp"] = tk.CreatedDate; tk["IsDeleted"] = False
summary["Task"] = write("Task", tk[TASK_COLS], tag)
```

**Output:**
```
  wrote      128 rows -> /Volumes/cedip_febar_catalog/raw/landing/sfdc/User/User_backfill_20261125.csv
  wrote      420 rows -> /Volumes/cedip_febar_catalog/raw/landing/sfdc/Account/Account_backfill_20261125.csv
  wrote    1,449 rows -> /Volumes/cedip_febar_catalog/raw/landing/sfdc/Contact/Contact_backfill_20261125.csv
  wrote    1,631 rows -> /Volumes/cedip_febar_catalog/raw/landing/sfdc/Opportunity/Opportunity_backfill_20261125.csv
  wrote   17,556 rows -> /Volumes/cedip_febar_catalog/raw/landing/sfdc/Media_Campaign__c/Media_Campaign__c_backfill_20261125.csv
  wrote   91,824 rows -> /Volumes/cedip_febar_catalog/raw/landing/sfdc/Media_Campaign__History/Media_Campaign__History_backfill_20261125.csv
  wrote  336,234 rows -> /Volumes/cedip_febar_catalog/raw/landing/sfdc/Task/Task_backfill_20261125.csv
```

 ## Ad platform delivery (daily, campaign × placement)

```python
drows = []
for c in campaigns:
    if c["launch"] is None:
        continue
    l0, l1 = c["launch"], c["actual_end"]
    d0, d1 = math.floor(max(l0, lo)), math.floor(min(l1, hi))
    if d1 < d0:
        continue
    days_total = max(math.floor(l1) - math.floor(l0) + 1, 1)
    daily = c["delivered"] / days_total
    prod = c["Ad_Product__c"]
    _, _, cpm, ctr, roas = AD_PRODUCTS[prod]
    pls = PLACEMENTS[prod]
    rr = np.random.default_rng(int(hashlib.md5(c["Id"].encode()).hexdigest()[:8], 16))
    split = rr.dirichlet(np.full(len(pls), 4))
    for d in range(d0, d1 + 1):
        pace = float(np.clip(rr.normal(1, 0.12), 0.6, 1.4))
        for p, w in zip(pls, split):
            spend = daily * pace * w
            imps = spend / cpm * 1000 * rr.uniform(0.92, 1.08)
            drows.append(dict(report_date=sfd(d2ts(d)), io_number=f"IO-{c['Id'][-8:]}", sfdc_campaign_id=c["Id"],
                              ad_product=prod, placement=p, impressions=int(imps),
                              clicks=int(imps * ctr * rr.uniform(0.8, 1.2)), spend_usd=round(spend, 2),
                              attributed_sales_usd=round(spend * roas * rr.lognormal(0, 0.25), 2)))
dl = pd.DataFrame(drows)
if MODE == "backfill":
    dl["_month"] = dl.report_date.str[:7]
    n = 0
    for mth, part in dl.groupby("_month"):
        n += write("delivery", part.drop(columns="_month"), f"{mth.replace('-', '')}")
    summary["delivery"] = n
else:
    summary["delivery"] = write("delivery", dl, INCREMENT_DATE.replace("-", ""))
```

**Output:**
```
  wrote    1,220 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202402.csv
  wrote    8,894 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202403.csv
  wrote   18,187 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202404.csv
  wrote   23,914 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202405.csv
  wrote   22,524 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202406.csv
  wrote   25,014 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202407.csv
  wrote   27,334 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202408.csv
  wrote   28,182 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202409.csv
  wrote   28,476 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202410.csv
  wrote   27,239 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202411.csv
  wrote   34,163 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202412.csv
  wrote   29,071 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202501.csv
  wrote    1,139 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202502.csv
  wrote   10,396 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202503.csv
  wrote   20,629 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202504.csv
  wrote   27,005 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202505.csv
  wrote   28,742 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202506.csv
  wrote   31,664 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202507.csv
  wrote   35,341 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202508.csv
  wrote   34,584 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202509.csv
  wrote   35,768 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202510.csv
  wrote   38,818 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202511.csv
  wrote   44,558 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202512.csv
  wrote   38,462 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202601.csv
  wrote      887 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202602.csv
  wrote   10,684 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202603.csv
  wrote   25,716 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202604.csv
  wrote   36,162 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202605.csv
  wrote   37,866 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202606.csv
  wrote   41,545 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202607.csv
  wrote   45,904 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202608.csv
  wrote   42,570 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202609.csv
  wrote   42,426 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202610.csv
  wrote   37,984 rows -> /Volumes/cedip_febar_catalog/raw/landing/adplatform/delivery/delivery_202611.csv
```

```python
print(json.dumps({"mode": MODE, "as_of": str(d2ts(hi))[:19], "rows_written": summary}, indent=2))
```

**Output:**
```
{
  "mode": "backfill",
  "as_of": "2026-11-25 23:59:58",
  "rows_written": {
    "User": 128,
    "Account": 420,
    "Contact": 1449,
    "Opportunity": 1631,
    "Media_Campaign__c": 17556,
    "Media_Campaign__History": 91824,
    "Task": 336234,
    "delivery": 943068
  }
}
```
