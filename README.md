# Retail Sales Analysis (SQL + Python)

End-to-end data analysis project: from raw tables to business insights using **SQL (SQLite)**, **Python (pandas, matplotlib)**.

> **Note:** the dataset is **synthetic** (randomly generated with a fixed seed) so the project is fully reproducible. It does not represent a real company.

## Business questions
1. How are revenue and profit trending, and is there seasonality?
2. Which product categories and products drive profit?
3. Which regions and customer segments bring the most revenue?
4. Do discounts help or hurt profit?
5. Who are the best customers, and who is at risk of churning? (RFM analysis)

## Project structure
```
retail-sales-analysis/
├── data/            # generated CSVs (customers, products, orders, order_items)
├── sql/queries.sql  # 8 analytical queries (joins, CTEs, window functions)
├── src/
│   ├── generate_data.py   # creates the synthetic dataset
│   └── analysis.py        # loads SQLite, runs SQL, makes charts + insights
├── images/          # output charts
├── reports/         # insights.md and customer_rfm_segments.csv
└── requirements.txt
```

## How to run
```bash
pip install -r requirements.txt
python src/generate_data.py   # creates CSVs in data/
python src/analysis.py        # builds retail.db, charts, reports
```
To try the SQL on its own: `sqlite3 data/retail.db < sql/queries.sql` (after running the analysis once).

## Results
See [`reports/insights.md`](reports/insights.md) for KPIs, findings and recommendations.

| | |
|---|---|
| ![Monthly revenue](images/01_monthly_revenue.png) | ![Category profit](images/02_category_profit.png) |
| ![Region and segment](images/03_region_segment.png) | ![Discount vs margin](images/04_discount_vs_margin.png) |

## Skills demonstrated
- SQL: multi-table JOINs, aggregations, CTEs, window functions (`LAG`), conditional aggregation
- Python: pandas, SQLite integration, matplotlib visualisation
- Analytics: KPI design, seasonality, profitability analysis, RFM customer segmentation

## Author
Akash Kumar Sharma · [GitHub](https://github.com/AkashSharma0045)
