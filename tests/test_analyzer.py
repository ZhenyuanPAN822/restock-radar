from __future__ import annotations

import unittest
from datetime import date
from pathlib import Path

from restock_radar.analyzer import analyze_csv_text, parse_inventory_csv

ROOT = Path(__file__).resolve().parents[1]


class RestockRadarTests(unittest.TestCase):
    def test_sample_30_skus_analyzes(self) -> None:
        csv_text = (ROOT / "samples" / "inventory_30_skus.csv").read_text(encoding="utf-8")
        result = analyze_csv_text(csv_text, today=date(2026, 4, 28))
        self.assertEqual(result["summary"]["sku_count"], 30)
        self.assertGreater(result["summary"]["critical_count"], 0)
        self.assertGreater(result["summary"]["recommended_purchase_cost"], 0)
        self.assertIn("Priority Reorder Queue", result["markdown"])

    def test_flexible_csv_mapping(self) -> None:
        csv_text = (ROOT / "samples" / "alternate_headers.csv").read_text(encoding="utf-8")
        items, metadata = parse_inventory_csv(csv_text)
        self.assertEqual(len(items), 2)
        self.assertEqual(metadata["mapping"]["sku"], "item_code")
        self.assertEqual(metadata["mapping"]["current_stock"], "inventory_quantity")
        result = analyze_csv_text(csv_text, today=date(2026, 4, 28))
        self.assertEqual(result["summary"]["sku_count"], 2)

    def test_missing_required_field_error(self) -> None:
        csv_text = (ROOT / "samples" / "malformed_missing_stock.csv").read_text(encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Missing required inventory fields"):
            parse_inventory_csv(csv_text)

    def test_stockout_and_reorder_logic(self) -> None:
        csv_text = "sku,name,current_stock,price,cost,lead_time_days,sales_7d,sales_30d\nX,Fast Item,0,10,4,7,35,120\n"
        result = analyze_csv_text(csv_text, today=date(2026, 4, 28))
        row = result["items"][0]
        self.assertEqual(row["status"], "stockout_now")
        self.assertEqual(row["severity"], "critical")
        self.assertGreater(row["recommended_order_qty"], 0)

    def test_slow_mover_not_reordered(self) -> None:
        csv_text = "sku,name,current_stock,price,cost,lead_time_days,sales_7d,sales_30d\nS,Slow Item,80,10,4,7,0,0\n"
        result = analyze_csv_text(csv_text, today=date(2026, 4, 28))
        row = result["items"][0]
        self.assertEqual(row["status"], "slow_mover")
        self.assertEqual(row["recommended_order_qty"], 0)

    def test_sensitivity_is_reported(self) -> None:
        csv_text = "sku,name,current_stock,price,cost,lead_time_days,sales_7d,sales_30d\nY,Variable Item,8,12,5,10,28,60\n"
        result = analyze_csv_text(csv_text, today=date(2026, 4, 28))
        sensitivity = result["items"][0]["sensitivity"]
        self.assertIn("demand_plus_20_percent_reorder_point", sensitivity)
        self.assertIn("conservative_recommended_qty", sensitivity)

    def test_malformed_numeric_values_do_not_crash(self) -> None:
        csv_text = "sku,name,current_stock,price,cost,lead_time_days,sales_7d,sales_30d\nM,Bad Numbers,nope,?,x,bad,also_bad,10\n"
        result = analyze_csv_text(csv_text, today=date(2026, 4, 28))
        self.assertEqual(result["summary"]["sku_count"], 1)


if __name__ == "__main__":
    unittest.main()
