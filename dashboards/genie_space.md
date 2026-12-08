# Genie agent: Product Margin Assistant

Natural-language analytics on the gold layer. Users ask questions in plain English;
Genie generates SQL against Unity Catalog tables and runs it as the signed-in user.

## Resources

| Table | Purpose |
|---|---|
| `manufacturing_dev.gold.fact_product_margin` | Revenue, cost, margin and returns (order date x product x customer) |
| `manufacturing_dev.gold.dim_customer` | Customer history (SCD2) with `valid_from`, `valid_to`, `is_current` |

Column descriptions come from Unity Catalog comments defined in
`pipelines/gold/build_gold.py`. Column synonyms are set in the Resources tab:

| Column | Synonyms |
|---|---|
| category | product line, product group, product type |
| region | territory, sales region, area |
| channel | customer type, trade channel, segment |
| net_revenue | sales, revenue, net sales |
| gross_margin | profit, margin amount, gross profit |

## Description
Ask questions about revenue, margin and returns by product, category, region and channel.
Synthetic data for a fictional food manufacturer.

## About
Analyzes revenue, margin and returns for a fictional food manufacturer, by product,
category, customer, region and channel. All data is synthetic and covers Nov 1-7, 2026.

Capabilities:
* Margin trends by category, region, channel and customer
* High- and low-margin products and customers, by gross margin and margin %
* Impact of returns and cost of goods sold on profitability
* Sales volume, net revenue and return rates at daily level
* Customer history, including region changes over time (dim_customer)

Limitations:
* No unit cost breakdown, inventory or production data
* COGS, gross margin and margin % are visible to finance users only; others see them as blank
* Revenue and margin by region use the customer's region as of the order date

## General instructions

```
Business context
- Data is for a fictional food manufacturer selling to retail customers.
- All data is synthetic and covers Nov 1-7, 2026.
- One row in fact_product_margin = one order date x product x customer.

Tables
- fact_product_margin: revenue, cost, margin and returns. Use it for all metric questions.
- dim_customer: customer history (SCD2). Use it for questions about customer
  attributes or how they changed over time.
- For current customer attributes, use the "Current customers" filter (is_current = true).
- By default, report revenue or margin by region or channel using fact_product_margin.region
  and fact_product_margin.channel (as of the order date), and say so in the answer.
- Only if the user explicitly asks for the customer's CURRENT region or channel, join
  fact_product_margin to dim_customer on customer_id with is_current = true, use
  dim_customer.region or dim_customer.channel, and state that history has been
  restated to current regions.

Metrics
- Use the defined measures: Net revenue, Gross margin, Margin %, Return rate.
- Ratios are always aggregated first, then divided. Never average margin_pct.

Valid values
- Category: Beverages, Canned Goods, Frozen Meals, Snacks
  ("frozen" = Frozen Meals, "canned" = Canned Goods, "drinks" = Beverages).
- Region: Midwest, Northeast, Southeast, West.
- Channel: Club, Convenience, Foodservice, Grocery.

Conventions
- "Sales" or "revenue" means net revenue unless the user says gross.
- Show percentages with 1 decimal place.
- Sort rankings descending and limit "top N" questions to N rows.
- When describing rankings, state positions exactly as they appear in the query results.
- "Profit" means the gross margin amount ($).
- "Profitable" / "profitability" / "least or most profitable" means margin %
  (SUM(gross_margin) / SUM(net_revenue)); rank by margin %, not by the amount.

Security
- Queries run as the signed-in user; row filters and column masks apply.
- If cost, gross margin or margin % come back NULL, explain that they are restricted
  to finance users rather than saying there is no data.
```

## Measures and filters (Examples tab)

| Type | Name | Expression | Synonyms |
|---|---|---|---|
| Measure | Net revenue | `SUM(fact_product_margin.net_revenue)` | sales, revenue, net sales |
| Measure | Gross margin | `SUM(fact_product_margin.gross_margin)` | profit, gross profit, margin amount |
| Measure | Margin % | `SUM(fact_product_margin.gross_margin) / SUM(fact_product_margin.net_revenue)` | margin rate, profit margin |
| Measure | Return rate | `SUM(fact_product_margin.units_returned) / SUM(fact_product_margin.units_sold)` | return %, return ratio |
| Filter | Current customers | `dim_customer.is_current = true` | active customers, latest customer record |

## Example queries (Examples tab)

### 1. What is the margin % by category?
```sql
SELECT category,
       SUM(net_revenue) AS net_revenue,
       SUM(gross_margin) AS gross_margin,
       ROUND(SUM(gross_margin) / SUM(net_revenue) * 100, 1) AS margin_pct
FROM manufacturing_dev.gold.fact_product_margin
GROUP BY category
ORDER BY margin_pct DESC;
```

### 2. Which region has the highest return rate?
```sql
SELECT region,
       SUM(units_returned) AS units_returned,
       SUM(units_sold) AS units_sold,
       ROUND(SUM(units_returned) / SUM(units_sold) * 100, 2) AS return_rate_pct
FROM manufacturing_dev.gold.fact_product_margin
GROUP BY region
ORDER BY return_rate_pct DESC;
```

### 3. Show the daily net revenue trend.
```sql
SELECT order_date,
       SUM(net_revenue) AS net_revenue,
       SUM(gross_margin) AS gross_margin
FROM manufacturing_dev.gold.fact_product_margin
GROUP BY order_date
ORDER BY order_date;
```

### 4. Who are the top 5 customers by gross margin?
```sql
SELECT customer_id, region, channel,
       SUM(net_revenue) AS net_revenue,
       SUM(gross_margin) AS gross_margin
FROM manufacturing_dev.gold.fact_product_margin
GROUP BY customer_id, region, channel
ORDER BY gross_margin DESC
LIMIT 5;
```

### 5. How does margin compare across channels?
```sql
SELECT channel,
       SUM(net_revenue) AS net_revenue,
       ROUND(SUM(gross_margin) / SUM(net_revenue) * 100, 1) AS margin_pct
FROM manufacturing_dev.gold.fact_product_margin
GROUP BY channel
ORDER BY margin_pct DESC;
```

### 6. Which customers changed region?
```sql
SELECT customer_id,
       COUNT(*) AS versions,
       COLLECT_LIST(region) AS region_history
FROM (
  SELECT customer_id, region, valid_from
  FROM manufacturing_dev.gold.dim_customer
  ORDER BY customer_id, valid_from
)
GROUP BY customer_id
HAVING COUNT(*) > 1
ORDER BY versions DESC, customer_id;
```

### 7. How many current customers are in each region?
```sql
SELECT region,
       COUNT(*) AS current_customers
FROM manufacturing_dev.gold.dim_customer
WHERE is_current = true
GROUP BY region
ORDER BY current_customers DESC;
```

### 8. What is net revenue by current customer region?
```sql
SELECT c.region AS current_region,
       SUM(f.net_revenue) AS net_revenue
FROM manufacturing_dev.gold.fact_product_margin f
JOIN manufacturing_dev.gold.dim_customer c
  ON f.customer_id = c.customer_id
 AND c.is_current = true
GROUP BY c.region
ORDER BY net_revenue DESC;
```

### 9. Which category is least profitable?
```sql
SELECT category,
       ROUND(SUM(gross_margin) / SUM(net_revenue) * 100, 1) AS margin_pct,
       ROUND(SUM(gross_margin), 2) AS gross_margin
FROM manufacturing_dev.gold.fact_product_margin
GROUP BY category
ORDER BY margin_pct ASC;
```

## Validation results

| Test question | Expected behavior | Result |
|---|---|---|
| Which category is least profitable? | Frozen Meals lowest margin % (25.3%); totals match dashboard ($209.8K) | Pass after adding trusted example 9 (margin % vs margin $ ambiguity) |
| Compare margin between Grocery and Club | 30.9% vs 31.0% | Pass |
| Top 3 frozen products by profit | Maps "frozen" to Frozen Meals and "profit" to gross margin | Pass |
| Net revenue by region | As of order date, no join (Northeast $181.5K, West $170.6K) | Pass |
| Net revenue by current customer region | Joins dim_customer on is_current (Northeast $182.2K, West $165.4K) | Pass after adding trusted example 8 |
| Margin by region (user in region_midwest + region_west only) | Only those regions, margin NULL, restriction explained | Pass |

Both region views total $671,548.67. The difference between them shows revenue moving with customers who changed region (SCD2).

## Security notes

- Genie runs queries as the signed-in user, so Unity Catalog row filters and column masks apply.
- Format assistance and entity matching are disabled on `fact_product_margin` because the
  table has a row filter; sampling values could expose restricted rows. Valid values are
  documented in the instructions instead.
- Row filter and masks use group membership (is_account_group_member), so no
  entitlement table is attached to the agent. Validated with a restricted user in
  region_midwest and region_west: Genie returned only those regions with margin NULL.