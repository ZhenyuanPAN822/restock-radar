let latestMarkdown = "";

const $ = (id) => document.getElementById(id);
const money = (value) => `$${Number(value || 0).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;

async function loadSample() {
  const response = await fetch("/api/sample");
  $("csvInput").value = await response.text();
}

async function analyze() {
  $("errorBox").textContent = "";
  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ csv_text: $("csvInput").value })
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Analysis failed");
    render(result);
  } catch (error) {
    $("errorBox").textContent = error.message;
  }
}

function render(result) {
  latestMarkdown = result.markdown || "";
  const summary = result.summary || {};
  $("skuCount").textContent = summary.sku_count || 0;
  $("criticalCount").textContent = summary.critical_count ?? "-";
  $("highCount").textContent = summary.high_count ?? "-";
  $("purchaseCost").textContent = money(summary.recommended_purchase_cost);
  $("revenueRisk").textContent = money(summary.estimated_revenue_at_risk);

  const queue = (result.items || []).filter((row) => row.recommended_order_qty > 0 || row.severity !== "low");
  $("queueBody").innerHTML = queue.map((row) => `
    <tr>
      <td>${escapeHtml(row.item.sku)}</td>
      <td>${escapeHtml(row.item.name)}<br><small>${row.abc_class}${row.xyz_class} · ${row.velocity_label}/${row.variability_label}</small></td>
      <td>${escapeHtml(row.item.vendor)}</td>
      <td class="severity-${row.severity}">${row.severity}</td>
      <td>${row.days_until_stockout ?? "-"}</td>
      <td>${row.reorder_point}</td>
      <td>${row.recommended_order_qty}</td>
      <td>${escapeHtml(row.action)}</td>
    </tr>
  `).join("");

  $("vendorBoard").innerHTML = (result.vendor_summary || []).map((vendor) => `
    <div class="card">
      <strong>${escapeHtml(vendor.vendor)}</strong>
      <p>${vendor.reorder_skus} of ${vendor.sku_count} SKUs need action · ${money(vendor.purchase_cost)}</p>
      <p>Highest severity: ${vendor.highest_severity}</p>
      <p>${escapeHtml(vendor.top_action)}</p>
    </div>
  `).join("");

  const laneLabels = {
    stockout_now: "Stockout now",
    reorder_now: "Reorder now",
    reorder_soon: "Reorder soon",
    watch: "Watch",
    slow_mover: "Slow mover"
  };
  $("lanes").innerHTML = Object.entries(result.lanes || {}).map(([lane, rows]) => `
    <div class="lane">
      <strong>${laneLabels[lane] || lane}</strong>
      <p>${rows.length} SKU${rows.length === 1 ? "" : "s"}</p>
    </div>
  `).join("");
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[char]));
}

$("loadSample").addEventListener("click", loadSample);
$("analyzeButton").addEventListener("click", analyze);
$("copyMarkdown").addEventListener("click", async () => {
  await navigator.clipboard.writeText(latestMarkdown);
  $("copyMarkdown").textContent = "Copied";
  setTimeout(() => $("copyMarkdown").textContent = "Copy Markdown report", 1200);
});
$("fileInput").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  if (file) $("csvInput").value = await file.text();
});

loadSample().then(analyze);
