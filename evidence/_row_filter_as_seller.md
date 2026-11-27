### Row filter + mask proof: same SQL, two identities

- **Builder:** `carlos.dip@databricks.com` (member of `cedip_npm_media_leadership` + `cedip_npm_data_engineering`)
- **Seller:** service principal `cedip-npm-seller-east-sp` (`59f59d21-c238-47c2-a6c3-b698c8361f45`), member of `cedip_npm_sellers_east` only

#### Open campaigns by region (gold.campaign_360)

```sql
SELECT sales_region, count(*) AS open_campaigns, round(sum(revenue_at_risk)/1e6, 1) AS revenue_at_risk_m FROM gold.campaign_360 WHERE status = 'Open' GROUP BY 1 ORDER BY 1
```

**as builder:**

| sales_region | open_campaigns | revenue_at_risk_m |
|---|---|---|
| Canada | 173 | 6.9 |
| Central | 344 | 15.0 |
| East | 491 | 19.2 |
| West | 356 | 14.3 |

**as East seller:**

| sales_region | open_campaigns | revenue_at_risk_m |
|---|---|---|
| East | 491 | 19.2 |

#### FY27 commitments by region (gold.jbp_commit_forecast)

```sql
SELECT sales_region, count(*) AS jbps, round(sum(committed_amount)/1e6, 1) AS committed_m FROM gold.jbp_commit_forecast WHERE fiscal_year = 'FY27' GROUP BY 1 ORDER BY 1
```

**as builder:**

| sales_region | jbps | committed_m |
|---|---|---|
| Canada | 48 | 288.2 |
| Central | 111 | 551.4 |
| East | 144 | 703.5 |
| West | 112 | 506.8 |

**as East seller:**

| sales_region | jbps | committed_m |
|---|---|---|
| East | 144 | 703.5 |

#### Metric view inherits the filter (gold.mv_commit_realization)

```sql
SELECT sales_region, round(MEASURE(forecast_realization), 3) AS forecast_realization FROM gold.mv_commit_realization WHERE fiscal_year = 'FY27' GROUP BY 1 ORDER BY 1
```

**as builder:**

| sales_region | forecast_realization |
|---|---|
| Canada | 0.768 |
| Central | 0.787 |
| East | 0.793 |
| West | 0.775 |

**as East seller:**

| sales_region | forecast_realization |
|---|---|
| East | 0.793 |

#### Brand contact PII (gold.dim_contact): column masks

```sql
SELECT contact_id, first_name, email, phone FROM gold.dim_contact ORDER BY contact_id LIMIT 3
```

**as builder:**

| contact_id | first_name | email | phone |
|---|---|---|---|
| 0035Hn00000UnTe2AR | Tara | tharris@juniperjuiceco.com | +1-772-474-7494 |
| 0035Hn00000UnTfj4r | Leah | lramirez@juniperjuiceco.com | +1-455-233-7406 |
| 0035Hn00000UnTgWc4 | Patrick | psmith@elmsteadcosmetics.com | +1-622-997-6005 |

**as East seller:**

| contact_id | first_name | email | phone |
|---|---|---|---|
| 0035Hn00000UnTe2AR | Tara | t*****@juniperjuiceco.com | ***-***-7494 |
| 0035Hn00000UnTfj4r | Leah | l*****@juniperjuiceco.com | ***-***-7406 |
| 0035Hn00000UnTgWc4 | Patrick | p*****@elmsteadcosmetics.com | ***-***-6005 |

#### Identity check (executed as the seller principal)

| identity | in_sellers_east | in_leadership |
|---|---|---|
| 59f59d21-c238-47c2-a6c3-b698c8361f45 | true | false |
