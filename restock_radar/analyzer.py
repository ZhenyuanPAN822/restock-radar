from __future__ import annotations

import csv
import json
import math
import re
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from io import StringIO
from pathlib import Path
from typing import Any


FIELD_ALIASES = {
    "sku": {"sku", "variant_sku", "item", "item_code", "product_code", "code"},
    "name": {"name", "product", "product_name", "title", "item_name", "variant"},
    "vendor": {"vendor", "supplier", "brand", "maker", "source"},
    "category": {"category", "collection", "type", "department"},
    "current_stock": {"current_stock", "stock", "inventory", "inventory_quantity", "qty", "quantity", "on_hand", "available"},
    "on_order": {"on_order", "incoming", "ordered", "inbound", "committed_po"},
    "unit_cost": {"unit_cost", "cost", "cost_price", "wholesale", "landed_cost"},
    "price": {"price", "retail_price", "selling_price", "unit_price"},
    "lead_time_days": {"lead_time_days", "lead_time", "supplier_lead_time", "days_to_restock"},
    "min_order_qty": {"min_order_qty", "moq", "minimum_order", "case_pack"},
    "sales_7d": {"sales_7d", "sold_7d", "last_7_days", "units_7d"},
    "sales_30d": {"sales_30d", "sold_30d", "last_30_days", "units_30d"},
    "sales_90d": {"sales_90d", "sold_90d", "last_90_days", "units_90d"},
    "location": {"location", "warehouse", "store", "channel"},
    "notes": {"notes", "memo", "comment", "description"},
}

REQUIRED_FIELDS = {"sku", "name", "current_stock"}


@dataclass
class InventoryItem:
    sku: str
    name: str
    current_stock: float
    vendor: str = "Unknown"
    category: str = "Uncategorized"
    on_order: float = 0.0
    unit_cost: float = 0.0
    price: float = 0.0
    lead_time_days: int = 14
    min_order_qty: int = 1
    sales_7d: float = 0.0
    sales_30d: float = 0.0
    sales_90d: float = 0.0
    location: str = "Default"
    notes: str = ""
    source_row: int = 0
    warnings: list[str] = field(default_factory=list)


@dataclass
class ItemAnalysis:
    item: InventoryItem
    avg_daily_sales: float
    velocity_label: str
    variability_label: str
    safety_stock: int
    reorder_point: int
    recommended_order_qty: int
    days_until_stockout: float | None
    projected_stockout_date: str | None
    status: str
    severity: str
    margin: float
    inventory_value: float
    stockout_revenue_risk: float
    abc_class: str
    xyz_class: str
    action: str
    rationale: str
    sensitivity: dict[str, Any]


def _clean_header(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")


def _to_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    text = str(value).strip()
    if not text:
        return default
    text = re.sub(r"[$,£€]", "", text)
    try:
        return float(text)
    except ValueError:
        return default


def _to_int(value: Any, default: int = 0) -> int:
    return int(round(_to_float(value, float(default))))


def detect_column_mapping(headers: list[str]) -> dict[str, str]:
    cleaned = {_clean_header(header): header for header in headers}
    mapping: dict[str, str] = {}
    for field_name, aliases in FIELD_ALIASES.items():
        for alias in aliases:
            if alias in cleaned:
                mapping[field_name] = cleaned[alias]
                break
    return mapping


def parse_inventory_csv(csv_text: str) -> tuple[list[InventoryItem], dict[str, Any]]:
    reader = csv.DictReader(StringIO(csv_text.strip()))
    if not reader.fieldnames:
        raise ValueError("CSV has no header row. Add columns such as SKU, product name, stock, sales_30d, and lead_time_days.")

    mapping = detect_column_mapping(reader.fieldnames)
    missing = sorted(REQUIRED_FIELDS - set(mapping))
    if missing:
        readable = ", ".join(missing)
        raise ValueError(f"Missing required inventory fields after column mapping: {readable}. Provide columns like sku, name/product, and stock/current_stock.")

    items: list[InventoryItem] = []
    row_warnings: list[str] = []
    for index, row in enumerate(reader, start=2):
        def value(field_name: str, default: Any = "") -> Any:
            source = mapping.get(field_name)
            return row.get(source, default) if source else default

        warnings: list[str] = []
        sku = str(value("sku")).strip()
        name = str(value("name")).strip()
        if not sku or not name:
            row_warnings.append(f"Row {index}: skipped because sku or name is blank.")
            continue
        current_stock = _to_float(value("current_stock"), 0.0)
        if current_stock < 0:
            warnings.append("Negative stock was clamped to 0.")
            current_stock = 0.0
        lead_time = max(1, _to_int(value("lead_time_days"), 14))
        min_order = max(1, _to_int(value("min_order_qty"), 1))
        item = InventoryItem(
            sku=sku,
            name=name,
            vendor=str(value("vendor", "Unknown") or "Unknown").strip(),
            category=str(value("category", "Uncategorized") or "Uncategorized").strip(),
            current_stock=current_stock,
            on_order=max(0.0, _to_float(value("on_order"), 0.0)),
            unit_cost=max(0.0, _to_float(value("unit_cost"), 0.0)),
            price=max(0.0, _to_float(value("price"), 0.0)),
            lead_time_days=lead_time,
            min_order_qty=min_order,
            sales_7d=max(0.0, _to_float(value("sales_7d"), 0.0)),
            sales_30d=max(0.0, _to_float(value("sales_30d"), 0.0)),
            sales_90d=max(0.0, _to_float(value("sales_90d"), 0.0)),
            location=str(value("location", "Default") or "Default").strip(),
            notes=str(value("notes", "") or "").strip(),
            source_row=index,
            warnings=warnings,
        )
        items.append(item)

    metadata = {
        "headers": reader.fieldnames,
        "mapping": mapping,
        "missing_required": missing,
        "row_warnings": row_warnings,
        "item_count": len(items),
    }
    return items, metadata


def analyze_items(items: list[InventoryItem], today: date | None = None) -> dict[str, Any]:
    today = today or date.today()
    analyses = [_analyze_item(item, today) for item in items]
    analyses.sort(key=lambda row: _severity_rank(row.severity), reverse=True)
    analyses = _assign_abc_xyz(analyses)
    clients = _vendor_summary(analyses)
    lanes = _aging_lanes(analyses)
    return {
        "generated_at": today.isoformat(),
        "summary": _summary(analyses),
        "items": [_analysis_to_dict(row) for row in analyses],
        "vendor_summary": clients,
        "lanes": lanes,
        "markdown": render_markdown(analyses, clients, lanes, today),
    }


def analyze_csv_text(csv_text: str, today: date | None = None) -> dict[str, Any]:
    items, metadata = parse_inventory_csv(csv_text)
    result = analyze_items(items, today)
    result["import_metadata"] = metadata
    return result


def _weighted_daily_sales(item: InventoryItem) -> float:
    values: list[tuple[float, float]] = []
    if item.sales_7d:
        values.append((item.sales_7d / 7.0, 0.5))
    if item.sales_30d:
        values.append((item.sales_30d / 30.0, 0.35))
    if item.sales_90d:
        values.append((item.sales_90d / 90.0, 0.15))
    if not values:
        return 0.0
    total_weight = sum(weight for _, weight in values)
    return sum(value * weight for value, weight in values) / total_weight


def _variability(item: InventoryItem, avg_daily: float) -> tuple[str, float]:
    if avg_daily <= 0:
        return "no_recent_sales", 0.15
    daily = []
    if item.sales_7d:
        daily.append(item.sales_7d / 7)
    if item.sales_30d:
        daily.append(item.sales_30d / 30)
    if item.sales_90d:
        daily.append(item.sales_90d / 90)
    if len(daily) < 2:
        return "unknown", 0.25
    spread = (max(daily) - min(daily)) / max(avg_daily, 0.01)
    if spread < 0.35:
        return "stable", 0.20
    if spread < 0.9:
        return "variable", 0.35
    return "spiky", 0.55


def _velocity_label(avg_daily: float) -> str:
    if avg_daily >= 5:
        return "fast"
    if avg_daily >= 1:
        return "steady"
    if avg_daily > 0:
        return "slow"
    return "stale"


def _round_to_moq(quantity: float, moq: int) -> int:
    if quantity <= 0:
        return 0
    return int(math.ceil(quantity / max(1, moq)) * max(1, moq))


def _analyze_item(item: InventoryItem, today: date) -> ItemAnalysis:
    avg_daily = _weighted_daily_sales(item)
    variability_label, safety_factor = _variability(item, avg_daily)
    lead_demand = avg_daily * item.lead_time_days
    safety_stock = int(math.ceil(max(avg_daily * 3, lead_demand * safety_factor)))
    reorder_point = int(math.ceil(lead_demand + safety_stock))
    available = item.current_stock + item.on_order
    days_left = None if avg_daily <= 0 else available / avg_daily
    stockout_date = None if days_left is None else (today + timedelta(days=math.floor(days_left))).isoformat()
    target_stock = avg_daily * (item.lead_time_days + 30) + safety_stock
    recommended = _round_to_moq(max(0, target_stock - available), item.min_order_qty)
    margin = max(0.0, item.price - item.unit_cost)
    inventory_value = item.current_stock * item.unit_cost
    stockout_revenue_risk = max(0.0, avg_daily * max(0, item.lead_time_days - (days_left or 0)) * item.price)

    status = "watch"
    severity = "low"
    if item.current_stock <= 0 and avg_daily > 0:
        status, severity = "stockout_now", "critical"
    elif available <= reorder_point:
        if days_left is not None and days_left <= item.lead_time_days:
            status, severity = "reorder_now", "high"
        else:
            status, severity = "reorder_soon", "medium"
    elif avg_daily == 0 and item.current_stock > 0:
        status, severity = "slow_mover", "low"

    if recommended > 0:
        action = f"Order {recommended} units from {item.vendor}."
    elif status == "slow_mover":
        action = "Do not reorder; review markdown, promotion, or discontinuation."
    else:
        action = "Monitor; no purchase order needed today."

    rationale = (
        f"{item.sku} has {item.current_stock:g} on hand, {item.on_order:g} inbound, "
        f"estimated demand {avg_daily:.2f}/day, lead time {item.lead_time_days} days, "
        f"safety stock {safety_stock}, and reorder point {reorder_point}."
    )
    sensitivity = {
        "lead_time_plus_20_percent_reorder_point": int(math.ceil(avg_daily * math.ceil(item.lead_time_days * 1.2) + safety_stock)),
        "demand_plus_20_percent_reorder_point": int(math.ceil(avg_daily * 1.2 * item.lead_time_days + safety_stock)),
        "demand_minus_20_percent_reorder_point": int(math.ceil(avg_daily * 0.8 * item.lead_time_days + safety_stock)),
        "conservative_recommended_qty": _round_to_moq(max(0, (avg_daily * 1.2) * (math.ceil(item.lead_time_days * 1.2) + 30) + safety_stock - available), item.min_order_qty),
    }
    return ItemAnalysis(
        item=item,
        avg_daily_sales=avg_daily,
        velocity_label=_velocity_label(avg_daily),
        variability_label=variability_label,
        safety_stock=safety_stock,
        reorder_point=reorder_point,
        recommended_order_qty=recommended,
        days_until_stockout=days_left,
        projected_stockout_date=stockout_date,
        status=status,
        severity=severity,
        margin=margin,
        inventory_value=inventory_value,
        stockout_revenue_risk=stockout_revenue_risk,
        abc_class="C",
        xyz_class="Z",
        action=action,
        rationale=rationale,
        sensitivity=sensitivity,
    )


def _assign_abc_xyz(analyses: list[ItemAnalysis]) -> list[ItemAnalysis]:
    ranked = sorted(analyses, key=lambda row: row.avg_daily_sales * row.item.price, reverse=True)
    total = sum(row.avg_daily_sales * row.item.price for row in ranked) or 1
    cumulative = 0.0
    for row in ranked:
        cumulative += row.avg_daily_sales * row.item.price
        share = cumulative / total
        row.abc_class = "A" if share <= 0.8 else "B" if share <= 0.95 else "C"
        row.xyz_class = "X" if row.variability_label == "stable" else "Y" if row.variability_label in {"variable", "unknown"} else "Z"
    return analyses


def _severity_rank(severity: str) -> int:
    return {"critical": 4, "high": 3, "medium": 2, "low": 1}.get(severity, 0)


def _summary(analyses: list[ItemAnalysis]) -> dict[str, Any]:
    return {
        "sku_count": len(analyses),
        "critical_count": sum(1 for row in analyses if row.severity == "critical"),
        "high_count": sum(1 for row in analyses if row.severity == "high"),
        "medium_count": sum(1 for row in analyses if row.severity == "medium"),
        "recommended_purchase_cost": round(sum(row.recommended_order_qty * row.item.unit_cost for row in analyses), 2),
        "estimated_revenue_at_risk": round(sum(row.stockout_revenue_risk for row in analyses), 2),
        "slow_mover_count": sum(1 for row in analyses if row.status == "slow_mover"),
    }


def _vendor_summary(analyses: list[ItemAnalysis]) -> list[dict[str, Any]]:
    grouped: dict[str, list[ItemAnalysis]] = {}
    for row in analyses:
        grouped.setdefault(row.item.vendor or "Unknown", []).append(row)
    summaries = []
    for vendor, rows in grouped.items():
        summaries.append(
            {
                "vendor": vendor,
                "sku_count": len(rows),
                "reorder_skus": sum(1 for row in rows if row.recommended_order_qty > 0),
                "purchase_cost": round(sum(row.recommended_order_qty * row.item.unit_cost for row in rows), 2),
                "highest_severity": max((row.severity for row in rows), key=_severity_rank),
                "top_action": next((row.action for row in rows if row.recommended_order_qty > 0), "No purchase order needed today."),
            }
        )
    return sorted(summaries, key=lambda item: (_severity_rank(item["highest_severity"]), item["purchase_cost"]), reverse=True)


def _aging_lanes(analyses: list[ItemAnalysis]) -> dict[str, list[dict[str, Any]]]:
    lanes = {"stockout_now": [], "reorder_now": [], "reorder_soon": [], "watch": [], "slow_mover": []}
    for row in analyses:
        lanes.setdefault(row.status, []).append(_analysis_to_dict(row))
    return lanes


def _analysis_to_dict(row: ItemAnalysis) -> dict[str, Any]:
    data = asdict(row)
    data["item"] = asdict(row.item)
    if row.days_until_stockout is not None:
        data["days_until_stockout"] = round(row.days_until_stockout, 1)
    data["avg_daily_sales"] = round(row.avg_daily_sales, 2)
    data["stockout_revenue_risk"] = round(row.stockout_revenue_risk, 2)
    data["inventory_value"] = round(row.inventory_value, 2)
    data["margin"] = round(row.margin, 2)
    return data


def render_markdown(analyses: list[ItemAnalysis], vendor_summary: list[dict[str, Any]], lanes: dict[str, Any], today: date) -> str:
    summary = _summary(analyses)
    lines = [
        "# Restock Radar Report",
        "",
        f"Generated: {today.isoformat()}",
        "",
        "## Executive Summary",
        "",
        f"- SKUs analyzed: {summary['sku_count']}",
        f"- Critical stockouts: {summary['critical_count']}",
        f"- Reorder-now SKUs: {summary['high_count']}",
        f"- Recommended purchase cost: ${summary['recommended_purchase_cost']:,.2f}",
        f"- Estimated revenue at risk during lead time: ${summary['estimated_revenue_at_risk']:,.2f}",
        "",
        "## Priority Reorder Queue",
        "",
        "| SKU | Product | Vendor | Severity | Days Left | ROP | Order Qty | Action |",
        "| --- | --- | --- | --- | ---: | ---: | ---: | --- |",
    ]
    for row in analyses:
        if row.recommended_order_qty <= 0 and row.severity == "low":
            continue
        days = "-" if row.days_until_stockout is None else f"{row.days_until_stockout:.1f}"
        lines.append(
            f"| {row.item.sku} | {row.item.name} | {row.item.vendor} | {row.severity} | {days} | {row.reorder_point} | {row.recommended_order_qty} | {row.action} |"
        )
    lines.extend(["", "## Vendor Purchase Summary", "", "| Vendor | SKUs | Reorder SKUs | Purchase Cost | Highest Severity |", "| --- | ---: | ---: | ---: | --- |"])
    for vendor in vendor_summary:
        lines.append(
            f"| {vendor['vendor']} | {vendor['sku_count']} | {vendor['reorder_skus']} | ${vendor['purchase_cost']:,.2f} | {vendor['highest_severity']} |"
        )
    lines.extend(["", "## Item Details"])
    for row in analyses:
        lines.extend(
            [
                "",
                f"### {row.item.sku} - {row.item.name}",
                "",
                f"- Status: {row.status} / {row.severity}",
                f"- ABC/XYZ: {row.abc_class}{row.xyz_class}",
                f"- Rationale: {row.rationale}",
                f"- Recommended action: {row.action}",
                f"- Sensitivity: demand +20% ROP {row.sensitivity['demand_plus_20_percent_reorder_point']}, lead time +20% ROP {row.sensitivity['lead_time_plus_20_percent_reorder_point']}.",
            ]
        )
    lines.extend(["", "## Scope Note", "", "This is a local-first structural inventory triage tool. It does not connect to Shopify, Square, QuickBooks, or supplier APIs yet. Verify business-critical purchasing decisions before ordering."])
    return "\n".join(lines)


def save_report(result: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "restock-radar-report.json"
    md_path = output_dir / "restock-radar-report.md"
    json_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    md_path.write_text(result["markdown"], encoding="utf-8")
    return {"json": str(json_path), "markdown": str(md_path)}
