# Bittwobytes Merchandise Analytics

An end-to-end data analytics project exploring Shopee merchandise sales, product interest, and pricing opportunities from 2024–2026. Built with Python, pandas, and Tableau.

**Interactive dashboard:** [Explore Product Interest on Tableau Public](https://public.tableau.com/views/BittwobytesMerchandiseSalesDashboard/SalesDashboard?:language=en-GB&:sid=&:redirect=auth&:display_count=n&:origin=viz_share_link)


## Project Background

Bittwobytes sells merchandise through Shopee. The store has existing inventory, limited capacity to release new designs, and challenges generating orders. This project evaluates historical performance to help the owner prioritize products, test promotions, and review pricing.

The analysis covers four areas

- **Sales performance** — completed orders, product subtotals, units, and average order value.
- **Product interest** — views, clicks, visits, likes, and cart activity.
- **Customers and regions** — repeat purchasing and order distribution by province.
- **Pricing** — estimated production costs and contribution under fee assumptions.

## Data Structure & Initial Checks

The workflow transforms Shopee order exports, product reports, shop statistics, and a cost reference into a dimensional warehouse. Raw exports and transaction-level tables are private and are excluded from this repository. The Sales Dashboard preview masks buyer-level details.

| Table | Grain |
|---|---|
| `fact_order_line` | One item per order line |
| `fact_product_month` | One product per month |
| `fact_variant_month` | One variant per month |
| `fact_shop_stats_month` | One month per reporting status basis |
| `fact_store_traffic_day` / `fact_store_traffic_hour` | Store traffic per day / hour |
| `dim_date`, `dim_month`, `dim_product`, `dim_variant`, `dim_buyer`, `dim_location` | Date, product, buyer and location attributes |
| `product_cost_reference` | Production cost references and estimates |

Checks include unique order-line keys, dimension-key coverage, order status consistency, and reconciliation of item subtotals. Completed sales use the `Selesai` status. Order counts use distinct order keys, while units and item subtotals are summed at line level.

## Executive Summary

The available order history contains **39 completed orders**, **176 units**, and **Rp1,802,600** in product subtotals. DAY6 Songs Die Cut Sticker leads completed units. DKI Jakarta leads order count, while East Java leads subtotal with fewer orders, highlighting the influence of larger purchases.

![Sales Dashboard](reports/Sales%20Dashboard.png)

## Insights Deep Dive

### Sales and geography

- September 2024 recorded Rp816,000 in completed product subtotals across 7 orders.
- DKI Jakarta recorded 13 completed orders and Rp568,200 in subtotals. East Java recorded 4 orders and Rp605,000.
- Five of 32 observed buyer accounts purchased more than once (15.6%).

### Product interest

![Product Interest Dashboard](reports/Product%20Interest%20Dashboard.png)

- DAY6 Songs Die Cut Sticker recorded 76 completed units. Its separate minimum-three-piece listing recorded 25,743 views and 177 likes in product reporting.
- DAY6 Instrument Vol. I Sticker Pack & Pin Button recorded 23 completed units and Rp350,800 in subtotals.
- Product views, visits, cart visitors, and cart units measure different things. Monthly aggregates cannot establish individual customer journeys.

### Pricing and contribution

- Estimated production and labor costs matched to completed items total Rp994,000. The difference from product subtotals is Rp808,600 before actual platform fees and other expenses.
- With a hypothetical 10% platform fee, estimated contribution is Rp628,340. Cost matches and fee assumptions require validation.

## Recommendations

1. Verify physical stock and cost mappings before selecting products for promotion.
2. Test two content formats for Songs and Instrument Vol. I using existing inventory.
3. Clarify listing minimum quantities and package contents in product photos and descriptions.
4. Track campaign reach, clicks, completed orders, and contribution over comparable periods.
5. Evaluate bundles and pricing changes after confirming actual fees and seller-funded discounts.

## Project Workflow

1. Inspect Shopee exports and standardize dates, names, numeric fields, and order statuses.
2. Build fact and dimension tables with Python.
3. Explore sales, customer behavior, product interest, and cost scenarios in the notebook.
4. Build Tableau views and dashboards for business review.

```text
scripts/                         Python processing and analysis scripts
notebooks/Analisis_Bittwobytes.ipynb  Exploratory analysis notebook
data/raw/                        Private Shopee exports
data/warehouse/                  Private generated tables
reports/Sales Dashboard.png     Sales dashboard preview
reports/Product Interest Dashboard.png  Product interest preview
```

## Assumptions and Caveats

- Order exports start in August 2024. Product reports start in December 2024. Empty exports may indicate missing coverage, so year-over-year comparisons need care.
- Product subtotals exclude platform fees, seller shipping costs, and other expenses. They are not net payouts or profit.
- Buyer identity is approximated by a local account key. One person may use multiple accounts.
- Cost mappings are proposed and some costs are estimated. Historical prices may differ from current production costs.
- Product reports may cover a subset of listings. Shop and product metrics may have different scopes.
- Transaction-level data and raw exports are withheld for business and customer privacy. Reproducing the original results requires authorized access to the source files.

## Running locally

Install dependencies with `python3 -m pip install -r requirements.txt`. The notebook expects authorized warehouse CSVs under `data/warehouse/`. To rebuild them, place authorized Shopee exports in `data/raw/` and run `python3 scripts/build_warehouse.py`. Private inputs are not distributed with this portfolio.
