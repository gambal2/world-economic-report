"""Write world_economic_dashboard.html: one self-contained file that works offline.

Run:  .venv/bin/python build_html.py
"""
import json
from html import escape

from plotly.offline import get_plotlyjs

import dashboard as d

OUTPUT = d.HERE / "world_economic_dashboard.html"

SCRIPT = r"""
const DATA = JSON.parse(document.getElementById("data").textContent);
const $ = id => document.getElementById(id);
const CONFIG = {displayModeBar: false, responsive: true};
const sum = values => values.reduce((a, b) => a + b, 0);
const mean = values => sum(values) / values.length;
const fmt = (v, digits) => v == null ? "–" :
  v.toLocaleString("en-US", {minimumFractionDigits: digits, maximumFractionDigits: digits});

function correlation(pairs) {
  const mx = mean(pairs.map(p => p[0])), my = mean(pairs.map(p => p[1]));
  const cov = sum(pairs.map(([x, y]) => (x - mx) * (y - my)));
  return cov / Math.sqrt(sum(pairs.map(p => (p[0] - mx) ** 2)) * sum(pairs.map(p => (p[1] - my) ** 2)));
}

function kpis(rows) {
  if (!rows.length) return DATA.kpiLabels.map(() => "–");
  const gdp = sum(rows.map(r => r.gdp || 0)), pop = sum(rows.map(r => r.pop || 0));
  const hdi = rows.filter(r => r.hdi != null).map(r => r.hdi);
  const pairs = rows.filter(r => r.gdp_pc != null && r.hdi != null).map(r => [r.gdp_pc, r.hdi]);
  return ["$" + fmt(gdp / 1e12, 1) + "T", fmt(pop / 1e3, 2) + "B", "$" + fmt(gdp / pop / 1e6, 0),
          hdi.length ? fmt(mean(hdi), 2) : "–", pairs.length > 2 ? fmt(correlation(pairs), 2) : "–"];
}

function fillTable(id, headers, rows) {
  const table = document.createElement("table");
  const head = table.createTHead().insertRow();
  headers.forEach(h => { const th = document.createElement("th"); th.textContent = h; head.append(th); });
  const body = table.createTBody();
  rows.forEach(row => { const tr = body.insertRow(); row.forEach(c => { tr.insertCell().textContent = c; }); });
  $(id).replaceChildren(table);
}

// Start from the figures built in Python, then apply the current filters
function filteredFigure(key, state) {
  const source = DATA.figures[key];
  const isTrend = key === "gdp" || key === "population";
  const traces = source.data.map(trace => {
    if (trace.meta === "highlight") {
      for (const t of source.data) {
        const i = state.regions.includes(t.meta) && t.text ? t.text.indexOf(state.country) : -1;
        if (i >= 0) return {...trace, x: [t.x[i]], y: [t.y[i]], text: [state.country]};
      }
      return {...trace, x: [], y: [], text: []};
    }
    const next = {...trace, visible: state.regions.includes(trace.meta)};
    if (key === "hdi") next.width = 0.08 * Math.max(state.regions.length, 1);  // same rule as bar_width()
    if (isTrend) {
      const keep = trace.x.map(year => year >= state.start && year <= state.end);
      next.x = trace.x.filter((_, i) => keep[i]);
      next.y = trace.y.filter((_, i) => keep[i]);
    }
    return next;
  });
  const layout = structuredClone(source.layout);
  if (isTrend) layout.xaxis.range = [state.start, state.end];
  return [traces, layout];
}

function render() {
  const a = +$("start").value, b = +$("end").value;
  const state = {
    regions: [...document.querySelectorAll("#regions input:checked")].map(i => i.value),
    start: Math.min(a, b), end: Math.max(a, b), country: $("country").value,
  };
  const rows = DATA.snapshot.filter(r => state.regions.includes(r.region));
  kpis(rows).forEach((value, i) => { $("kpi-" + i).textContent = value; });
  const figures = {};
  for (const key in DATA.figures) {
    figures[key] = filteredFigure(key, state);
    Plotly.react("chart-" + key, ...figures[key], CONFIG);
  }
  fillTable("table-country", DATA.countryColumns, rows.map(r => [
    r.country, r.region, fmt(r.gdp == null ? null : r.gdp / 1e9, 1), fmt(r.gdp_pc, 0), fmt(r.pop, 2),
    fmt(r.life, 1), fmt(r.power, 0), fmt(r.hdi, 3)]));
  for (const [key, id] of [["gdp", "table-gdp"], ["population", "table-pop"]]) {
    const shown = figures[key][0].filter(t => t.visible);
    const years = figures[key][0][0].x.slice().reverse();
    fillTable(id, ["Year", ...shown.map(t => t.meta)],
      years.map(y => [y, ...shown.map(t => fmt(t.y[t.x.indexOf(y)], 2))]));
  }
}

document.querySelector(".filters").addEventListener("change", render);
render();
"""


def options(values, selected=None):
    return "".join(f'<option{" selected" if v == selected else ""}>{escape(str(v))}</option>' for v in values)


def build():
    data = {
        "figures": {key: json.loads(fig.to_json()) for key, fig in d.build_figures().items()},
        "snapshot": json.loads(d.SNAPSHOT.to_json(orient="records", double_precision=10)),
        "kpiLabels": d.KPI_LABELS,
        "countryColumns": d.COUNTRY_COLUMNS,
    }
    # "<" is escaped so no data value can close the script tag
    payload = json.dumps(data).replace("<", "\\u003c")
    chips = "".join(
        f'<label><input type="checkbox" value="{escape(r)}" checked>'
        f'<span class="swatch" style="background:{color}"></span>{escape(r)}</label>'
        for r, color in d.REGION_COLORS.items())
    kpis = "".join(
        f'<div class="kpi"><div class="kpi-label">{escape(label)}</div><div class="kpi-value" id="kpi-{i}"></div></div>'
        for i, label in enumerate(d.KPI_LABELS))
    cards = "".join(
        f'<section class="card{" wide" if wide else ""}"><h2>{escape(title)}</h2><p>{escape(text)}</p>'
        f'<div id="chart-{key}"></div></section>'
        for key, (title, text, wide) in d.CHARTS.items())
    tables = "".join(
        f'<details><summary>{title}</summary><div class="scroll" id="{name}"></div></details>'
        for name, title in [("table-country", "2014 data by country"),
                            ("table-gdp", "GDP by region and year (US$ trillions)"),
                            ("table-pop", "Population by region and year (billions)")])
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(d.TITLE)}</title>
<style>{(d.HERE / "assets" / "style.css").read_text(encoding="utf-8")}</style>
</head>
<body>
<main class="page">
<h1>{escape(d.TITLE)}</h1>
<p class="lede">{escape(d.LEDE)}</p>
<div class="filters">
<div class="field"><span class="field-label">Trend years</span><div class="pair">
<select id="start" class="year" aria-label="First year">{options(d.YEARS, d.YEARS[0])}</select>
<select id="end" class="year" aria-label="Last year">{options(d.YEARS, d.YEARS[-1])}</select></div></div>
<div class="field"><label class="field-label" for="country">Highlight a country</label>
<select id="country" class="country"><option value="">None</option>{options(d.COUNTRIES)}</select></div>
<div class="field"><span class="field-label">Regions</span><div class="chips" id="regions">{chips}</div></div>
</div>
<div class="kpis">{kpis}</div>
<div class="grid">{cards}</div>
{tables}
<p class="notes">{escape(d.NOTES)}</p>
</main>
<script type="application/json" id="data">{payload}</script>
<script>{get_plotlyjs()}</script>
<script>{SCRIPT}</script>
</body>
</html>
"""
    OUTPUT.write_text(page, encoding="utf-8")
    print(f"Wrote {OUTPUT.name} ({OUTPUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    build()
