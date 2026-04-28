# Restock Radar

English | [中文](README.zh-CN.md)

Local-first inventory reorder planning for small shops that need to know what to buy before shelves go empty.

- Imports messy Shopify/Square/manual CSV exports with flexible column mapping.
- Calculates reorder points, safety stock, stockout dates, vendor purchase cost, and ABC/XYZ priority.
- Produces a browser dashboard plus Markdown/JSON reports you can review before placing orders.

![Restock Radar demo](docs/restock-radar-demo.png)

Quick demo:

```bash
python server.py
# open http://127.0.0.1:8783
```

## Hero Section

Restock Radar turns stock counts and recent sales exports into a reorder queue, stockout forecast, and vendor purchase board. It is for small retail, cafe, studio, and e-commerce operators who are still using spreadsheets or POS exports to decide what to reorder.

## Problem

Small operators often know which shelf looks thin, but they still need to check current stock, recent sales, supplier lead time, minimum order quantity, inbound purchase orders, and cash tied up in inventory. That work is easy to postpone until a fast mover runs out or a slow mover eats shelf space.

## Why Existing Approaches Are Not Enough

Spreadsheets can hold the data, but they usually do not explain which SKUs deserve action today. POS platforms may show low stock, but small teams still need a local way to test reorder assumptions, inspect vendor batches, and generate a practical purchase queue without committing to a full inventory suite.

## What This Project Does

CSV export or pasted CSV -> flexible column mapping -> demand velocity and lead-time analysis -> reorder point, safety stock, stockout forecast, vendor board, Markdown/JSON report.

## Why this is useful

Restock Radar does not just flag low inventory. It shows why a SKU is risky, how lead time changes the reorder point, how much to order after MOQ rounding, which vendor batch needs attention, and which slow movers should not be reordered.

## Key Features

- Flexible CSV mapping for common inventory export headers.
- Reorder point and safety stock calculation based on sales velocity and supplier lead time.
- Stockout date and revenue-at-risk estimate.
- ABC/XYZ classification for high-value and variable-demand items.
- Vendor purchase board for grouping reorder actions.
- Markdown and JSON exports saved locally.
- Browser UI that runs on localhost with no account and no external API.

## Demo / Screenshots

![Restock Radar dashboard](docs/restock-radar-demo.png)

The sample dataset includes 30 SKUs with stockouts, fast movers, slow movers, inbound inventory, multiple vendors, packaging supplies, and perishable goods.

## Quick Start

```bash
python server.py
```

Open `http://127.0.0.1:8783`, click `Load realistic sample`, then `Analyze restock risk`.

## Example Input / Output

Input: `samples/inventory_30_skus.csv`

Output:

- `outputs/restock-radar-report.md`
- `outputs/restock-radar-report.json`
- committed examples: `examples/restock-radar-report.md` and `examples/restock-radar-report.json`

The report contains an executive summary, priority reorder queue, vendor purchase summary, item-level rationale, and sensitivity notes.

## Use Cases

- A cafe checks which packaging, milk, pastry, and retail items need ordering this week.
- A solo e-commerce shop reviews which SKUs are about to stock out before a weekend promotion.
- A small retailer groups purchase actions by vendor before sending purchase orders.
- An operator identifies slow movers that should not be reordered.

## How It Works

Restock Radar maps common CSV headers into a normalized inventory model. It estimates weighted daily sales from 7-day, 30-day, and 90-day sales fields, calculates lead-time demand, adds safety stock based on demand variability, rounds suggested orders to MOQ, and ranks items by severity. The sensitivity view shows how demand or lead-time changes affect reorder points.

## Project Structure

```text
restock_radar/analyzer.py   core import and reorder analysis
server.py                   local web server and API
web/                        browser dashboard
samples/                    realistic and malformed CSV fixtures
tests/                      unit tests
scripts/smoke_test.py       user-perspective smoke test
```

## Roadmap

- Shopify/Square/QuickBooks export presets.
- Purchase order draft generation.
- Multi-location transfer suggestions.
- Supplier-specific lead-time history.
- Screenshot/GIF for GitHub launch.

## Limitations

Restock Radar is a local planning tool, not an accounting system or a live POS integration. It does not connect to Shopify, Square, QuickBooks, or suppliers yet. Revenue-at-risk and reorder recommendations are estimates and should be reviewed before placing purchase orders.

## License

MIT

## Language

- English: `README.md`
- Chinese: `README.zh-CN.md`
