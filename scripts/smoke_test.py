from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from restock_radar.analyzer import analyze_csv_text, save_report


def main() -> int:
    csv_text = (ROOT / "samples" / "inventory_30_skus.csv").read_text(encoding="utf-8")
    result = analyze_csv_text(csv_text, today=date(2026, 4, 28))
    if result["summary"]["sku_count"] < 20:
        raise SystemExit("expected at least 20 SKUs")
    if not result["items"]:
        raise SystemExit("expected item analysis rows")
    saved = save_report(result, ROOT / "outputs")
    for path in saved.values():
        if not Path(path).exists():
            raise SystemExit(f"missing output {path}")
    print(json.dumps({"ok": True, "summary": result["summary"], "saved": saved}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
