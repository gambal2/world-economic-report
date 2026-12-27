"""Build index.html, the project showcase page.

Run:  .venv/bin/python build_showcase.py

Code and printed output come from World_Economic_Indicators.ipynb, and chart data from the
two source files, so re-running this keeps the page in step with the project.
"""
import base64
import html
import io
import json
import re

import pandas as pd
from PIL import Image
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

from dashboard import HERE, POWER_LIMIT, REGIONS, SNAPSHOT, TOTALS, YEARS

SHOWCASE = HERE / "showcase"
NOTEBOOK = json.loads((HERE / "World_Economic_Indicators.ipynb").read_text())

# Code panels: name -> text that appears in exactly one code cell
CODE = {
    "setup": "import matplotlib.pyplot as plt", "import": "pd.read_excel(", "population": "wb[POP] = ",
    "profile": '"missing_%"', "checks": "Duplicate country-year rows", "join": "pd.read_csv(",
    "gdp_pivot": "gdp_pivot = wb.pivot_table", "pop_pivot": "pop_pivot = wb.pivot_table",
    "hdi_region": "wb_hdi_by_region = (", "style": "REGION_COLORS = {", "area": "def plot_area(",
    "pop_area": "fig, ax = plt.subplots(figsize=(10, 5))\nplot_population(ax)", "bubble": "def plot_bubble(",
    "hdi_bar": "def plot_hdi(", "outliers": "POWER_LIMIT = 30_000", "power": "def plot_power(",
    "report": "fig.savefig(", "answer": "log_correlation = ",
}


def find_cell(marker):
    cells = [c for c in NOTEBOOK["cells"] if c["cell_type"] == "code" and marker in "".join(c["source"])]
    if len(cells) != 1:
        raise ValueError(f"Expected one notebook cell containing {marker!r}, found {len(cells)}")
    return cells[0]


def code_panel(name):
    source = "".join(find_cell(CODE[name])["source"])
    body = highlight(source, PythonLexer(), HtmlFormatter(nowrap=True)).rstrip()
    return (
        '<div class="code"><button class="copy" type="button">Copy</button>'
        f'<pre tabindex="0" aria-label="Python code"><code>{body}</code></pre></div>'
    )


def printed(name):
    text = "".join("".join(o["text"]) for o in find_cell(CODE[name])["outputs"] if o["output_type"] == "stream")
    return f'<div class="out"><span>Output</span><pre>{html.escape(text.strip())}</pre></div>'


def data_uri(data, kind):
    return f"data:image/{kind};base64," + base64.b64encode(data).decode()


def rounded(values, digits):
    return [None if pd.isna(v) else round(float(v), digits) for v in values]


# Columns shown in the HDI.csv preview, with the meaning given in the data dictionary
HDI_PREVIEW = {
    "country": "country name", "iso3": "country code", "hdicode": "HDI group", "region": "UNDP region",
    "hdi_rank_2021": "HDI rank", "hdi_2014": "HDI", "le_2014": "life expectancy",
    "eys_2014": "expected years of schooling", "mys_2014": "mean years of schooling",
    "gnipc_2014": "income per person, 2017 PPP $",
}


def preview(name):
    """First 10 rows of a source file as an HTML table."""
    if name == "wb":
        data = pd.read_excel(HERE / "WorldBank.xlsx")
        # "GDP per capita (USD)" -> name and unit on separate lines
        heads = [(c.split(" (")[0], c.partition(" (")[2].rstrip(")").replace(") (", ", ")) for c in data.columns]
        caption = f"First 10 of {len(data):,} rows, with all {data.shape[1]} columns. Scroll sideways to see more. A dash means the value is missing."
    else:
        data = pd.read_csv(HERE / "HDI.csv")
        caption = (f"First 10 of {len(data):,} rows, with {len(HDI_PREVIEW)} of {data.shape[1]:,} columns. Most columns repeat one "
                   "indicator for each year; 2014 is shown because the project uses it.")
        data, heads = data[list(HDI_PREVIEW)], list(HDI_PREVIEW.items())
    rows = data.head(10)
    text = [not pd.api.types.is_numeric_dtype(data[c]) for c in data.columns]

    def cell(value, is_text, column):
        if pd.isna(value):
            return f'<td class="na{" l" if is_text else ""}">–</td>'
        if is_text:
            return f'<td class="l">{html.escape(value)}</td>'
        if column == "Year" or "rank" in column:
            return f"<td>{value:.0f}</td>"
        return f"<td>{value:,.0f}</td>" if abs(value) >= 1000 else f"<td>{value:,.3f}</td>"

    head = "".join(f'<th scope="col"{" class=l" if t else ""}>{html.escape(a)}<small>{html.escape(b)}</small></th>'
                   for (a, b), t in zip(heads, text))
    body = "".join(
        f'<tr><th scope="row">{html.escape(row[0])}</th>'
        + "".join(cell(v, t, c) for v, t, c in zip(row[1:], text[1:], data.columns[1:])) + "</tr>"
        for row in rows.itertuples(index=False, name=None))
    label = "WorldBank.xlsx preview" if name == "wb" else "HDI.csv preview"
    return (f'<div class="tbl" tabindex="0" role="region" aria-label="{label}"><table><thead><tr>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div><p class="cap">{caption}</p>')


def page_data():
    wb = pd.read_excel(HERE / "WorldBank.xlsx")
    hdi_codes = set(pd.read_csv(HERE / "HDI.csv", usecols=["iso3"])["iso3"])

    # Opening animation: name, region index, and GDP in US$ billions for each year
    gdp = wb.pivot(index="Country Name", columns="Year", values="GDP (USD)") / 1e9
    region = wb.drop_duplicates("Country Name").set_index("Country Name")["Region"]
    countries = [[name, REGIONS.index(region[name]), rounded(values, 2)]
                 for name, values in gdp[YEARS].iterrows() if values.notna().any()]

    def by_region(column, scale):
        pivot = TOTALS.pivot(index="year", columns="region", values=column) / scale
        return [rounded(pivot[r], 4) for r in REGIONS]

    codes = wb[wb["Year"] == 2014].set_index("Country Name")["Country Code"]
    return {
        "regions": REGIONS, "years": YEARS, "powerLimit": POWER_LIMIT,
        "gdp": by_region("gdp", 1e12), "pop": by_region("pop", 1e3),
        "countries": countries,
        "missing": sorted(([c, round(float(wb[c].isna().mean() * 100), 1)] for c in wb.columns), key=lambda x: x[1]),
        # name, region index, GDP per capita, population (M), life expectancy, power, HDI, in HDI file
        "snap": [[r.country, REGIONS.index(r.region), *rounded([r.gdp_pc], 0), *rounded([r.pop], 2),
                  *rounded([r.life], 1), *rounded([r.power], 0), *rounded([r.hdi], 3), int(codes[r.country] in hdi_codes)]
                 for r in SNAPSHOT.itertuples()],
    }


def report_image():
    image = Image.open(HERE / "world_economic_report.png").convert("RGB")
    image.thumbnail((1500, 2000), Image.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, "WEBP", quality=86)
    return data_uri(buffer.getvalue(), "webp"), image.size


def main():
    page = (SHOWCASE / "template.html").read_text()
    report, (width, height) = report_image()
    page = re.sub(r"\{\{code:(\w+)\}\}", lambda m: code_panel(m[1]), page)
    page = re.sub(r"\{\{out:(\w+)\}\}", lambda m: printed(m[1]), page)
    page = re.sub(r"\{\{preview:(\w+)\}\}", lambda m: preview(m[1]), page)
    for key, value in {
        "badge": data_uri((SHOWCASE / "badge.png").read_bytes(), "png"),
        "photo": data_uri((SHOWCASE / "photo.jpg").read_bytes(), "jpeg"),
        "report": report, "report_w": str(width), "report_h": str(height),
        "data": json.dumps(page_data(), separators=(",", ":")).replace("</", "<\\/"),
    }.items():
        page = page.replace("{{" + key + "}}", value)
    if left := re.findall(r"\{\{\w+[:\w]*\}\}", page):
        raise ValueError(f"Unfilled placeholders: {left}")
    (HERE / "index.html").write_text(page)
    print(f"index.html written, {len(page) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
