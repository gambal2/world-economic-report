"""World Economic Indicators dashboard (Python / Dash version).

Run:  .venv/bin/python dashboard.py   then open http://127.0.0.1:8050

build_html.py imports the data, text and charts below, so the HTML version matches.
"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

HERE = Path(__file__).resolve().parent
YEAR = 2014             # HDI and power consumption are compared in this year
POWER_LIMIT = 30_000    # kWh per person; removes only Iceland

REGION_COLORS = {
    "East Asia & Pacific": "#257de0",
    "Europe & Central Asia": "#f47230",
    "North America": "#00b894",
    "Latin America & Caribbean": "#f2a600",
    "Middle East & North Africa": "#ee7fac",
    "Sub-Saharan Africa": "#008a17",
    "South Asia": "#6a4ce2",
}
REGIONS = list(REGION_COLORS)
HDI_SCALE = ["#b6d5f8", "#519ced", "#1b64be", "#0b2f63"]
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"

TITLE = "The State of the Global Economy"
LEDE = (
    "Output, population and human development across seven world regions. The two trend charts cover "
    "1960 to 2018. Everything else is a snapshot of 2014."
)
# key: (title, description, spans full width)
CHARTS = {
    "gdp": ("GDP by region", "East Asia & Pacific passed Europe & Central Asia in 2015 to become the largest regional economy.", False),
    "population": ("Population by region", "Sub-Saharan Africa's population more than doubled between 1990 and 2018.", False),
    "bubble": ("Life expectancy and GDP per capita, 2014", "People live longer in richer countries. Bubble area shows population; the income axis is a log scale.", True),
    "hdi": ("Average HDI by region, 2014", "Every country counts equally. North America is only the United States and Canada.", False),
    "power": ("Power consumption and GDP per capita, 2014", "Darker dots have a higher HDI. Iceland is removed as an outlier (53,833 kWh per person).", False),
}
NOTES = (
    "Sources: World Bank development indicators and the UNDP Human Development Index. GDP is in US dollars and is not known to be "
    "adjusted for inflation. Population is GDP divided by GDP per capita. Regional totals include only countries that report: 13 "
    "countries enter Europe & Central Asia in 1990, and Iran leaves the Middle East & North Africa in 2018, so steps in those years "
    "are partly changes in coverage. The correlation covers countries with both GDP per capita and HDI."
)
KPI_LABELS = ["GDP, 2014", "Population, 2014", "GDP per person, 2014", "Average HDI, 2014", "Correlation: GDP per capita and HDI"]
COUNTRY_COLUMNS = ["Country", "Region", "GDP (US$ bn)", "GDP per capita (US$)", "Population (M)", "Life expectancy", "Power (kWh per person)", "HDI"]


def load_data():
    """Return the 1960-2018 totals by year and region, and the 2014 country table."""
    wb = pd.read_excel(HERE / "WorldBank.xlsx").rename(columns={
        "Country Name": "country", "Country Code": "code", "Region": "region", "Year": "year",
        "GDP (USD)": "gdp", "GDP per capita (USD)": "gdp_pc",
        "Life expectancy at birth (years)": "life",
        "Electric power consumption (kWh per capita)": "power",
    })
    wb["pop"] = wb["gdp"] / wb["gdp_pc"] / 1e6
    totals = wb.groupby(["year", "region"], as_index=False)[["gdp", "pop"]].sum()

    hdi = pd.read_csv(HERE / "HDI.csv", usecols=["iso3", "hdi_2014"])
    snapshot = wb[wb["year"] == YEAR].merge(
        hdi, how="left", left_on="code", right_on="iso3", validate="one_to_one")
    snapshot = snapshot.rename(columns={"hdi_2014": "hdi"})
    columns = ["country", "region", "gdp", "gdp_pc", "pop", "life", "power", "hdi"]
    return totals, snapshot[columns].sort_values("country", ignore_index=True)


TOTALS, SNAPSHOT = load_data()
YEARS = sorted(TOTALS["year"].unique().tolist())
COUNTRIES = SNAPSHOT["country"].tolist()


# ---------- Charts ----------

def base_layout(fig, height, **kwargs):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=12, b=8), showlegend=False,
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family='system-ui, -apple-system, "Segoe UI", sans-serif', size=13, color=MUTED),
        hoverlabel=dict(bgcolor="white", bordercolor="#c2c2c2", font=dict(color=INK, size=13)),
        **kwargs,
    )
    axis = dict(gridcolor=GRID, linecolor="#c2c2c2", zeroline=False, automargin=True)
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    return fig


def area_chart(column, scale, hover, tick, regions, start, end):
    fig = go.Figure()
    for region in REGIONS:
        rows = TOTALS[(TOTALS["region"] == region) & TOTALS["year"].between(start, end)]
        fig.add_scatter(
            x=rows["year"].tolist(), y=(rows[column] / scale).tolist(), name=region, meta=region,
            stackgroup="all", mode="lines", line=dict(color="white", width=1),
            fillcolor=REGION_COLORS[region], visible=region in regions,
            hovertemplate=f"<b>{hover}</b> {region}<extra></extra>",
        )
    base_layout(fig, 360, hovermode="x unified")
    fig.update_xaxes(showgrid=False, range=[start, end], tickformat="d")
    fig.update_yaxes(rangemode="tozero", **tick)
    return fig


def highlight_trace(data, x, y, country):
    """Ring and name for the chosen country. Always present, so the HTML version can fill it in."""
    row = data[data["country"] == country]
    return go.Scatter(
        x=row[x].tolist(), y=row[y].tolist(), text=row["country"].tolist(), meta="highlight",
        mode="markers+text", textposition="top center", textfont=dict(color=INK, size=14, weight=700),
        marker=dict(size=20, color="rgba(0,0,0,0)", line=dict(color=INK, width=2.5)), hoverinfo="skip",
    )


def bubble_chart(regions=REGIONS, country=None):
    data = SNAPSHOT.dropna(subset=["life", "gdp_pc", "pop"])
    size_ref = 2 * data["pop"].max() / 70 ** 2
    fig = go.Figure()
    # Regions with the largest countries go first, so small bubbles stay on top
    for region in data.groupby("region")["pop"].max().sort_values(ascending=False).index:
        rows = data[data["region"] == region].sort_values("pop", ascending=False)
        fig.add_scatter(
            x=rows["life"].tolist(), y=rows["gdp_pc"].tolist(), name=region, meta=region, mode="markers",
            text=rows["country"].tolist(), customdata=rows["pop"].tolist(), visible=region in regions,
            marker=dict(size=rows["pop"].tolist(), sizemode="area", sizeref=size_ref, sizemin=4,
                        color=REGION_COLORS[region], opacity=0.75, line=dict(color="white", width=1)),
            hovertemplate="<b>%{text}</b><br>" + region + "<br>Life expectancy: %{x:.1f} years"
                          "<br>GDP per capita: $%{y:,.0f}<br>Population: %{customdata:,.1f}M<extra></extra>",
        )
    fig.add_trace(highlight_trace(data[data["region"].isin(regions)], "life", "gdp_pc", country))
    base_layout(fig, 500, hovermode="closest")
    fig.update_xaxes(title="Life expectancy at birth (years)", range=[48, 86])
    fig.update_yaxes(title="GDP per capita (US$, log scale)", type="log", range=[2.25, 5.45],
                     tickvals=[1_000, 10_000, 100_000], ticktext=["$1,000", "$10,000", "$100,000"])
    return fig


def bar_width(count):
    """Keep bars about the same thickness however many regions are shown."""
    return 0.08 * max(count, 1)


def hdi_chart(regions=REGIONS):
    means = SNAPSHOT.groupby("region")["hdi"].agg(["mean", "count"]).sort_values("mean")
    fig = go.Figure()
    for region, row in means.iterrows():
        fig.add_bar(
            x=[row["mean"]], y=[region], orientation="h", name=region, meta=region, width=bar_width(len(regions)),
            marker=dict(color=REGION_COLORS[region], cornerradius=4), visible=region in regions,
            text=[f"{row['mean']:.2f}"], textposition="outside", textfont=dict(color=INK), cliponaxis=False,
            hovertemplate=f"<b>{row['mean']:.3f}</b> average HDI<br>{region}, {int(row['count'])} countries<extra></extra>",
        )
    base_layout(fig, 420, barmode="overlay", hovermode="closest")
    fig.update_xaxes(range=[0, 1], tickformat=".1f")
    fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=means.index.tolist(),
                     tickfont=dict(color=INK), ticksuffix=" ")
    return fig


def power_chart(regions=REGIONS, country=None):
    data = SNAPSHOT.dropna(subset=["power", "gdp_pc", "hdi"])
    data = data[data["power"] <= POWER_LIMIT]
    fig = go.Figure()
    for region in REGIONS:
        rows = data[data["region"] == region]
        fig.add_scatter(
            x=rows["power"].tolist(), y=rows["gdp_pc"].tolist(), name=region, meta=region, mode="markers",
            text=rows["country"].tolist(), visible=region in regions,
            marker=dict(size=11, color=rows["hdi"].tolist(), coloraxis="coloraxis", line=dict(color="white", width=1)),
            hovertemplate="<b>%{text}</b><br>" + region + "<br>Power: %{x:,.0f} kWh per person"
                          "<br>GDP per capita: $%{y:,.0f}<br>HDI: %{marker.color:.3f}<extra></extra>",
        )
    fig.add_trace(highlight_trace(data[data["region"].isin(regions)], "power", "gdp_pc", country))
    base_layout(fig, 420, hovermode="closest", coloraxis=dict(
        colorscale=HDI_SCALE, cmin=float(data["hdi"].min()), cmax=float(data["hdi"].max()),
        colorbar=dict(title="HDI", thickness=12, outlinewidth=0, tickformat=".1f")))
    fig.update_xaxes(title="Electric power consumption (kWh per person)", tickformat=",", range=[-600, 24_500])
    fig.update_yaxes(title="GDP per capita (US$)", tickprefix="$", tickformat=",", range=[-4_000, 128_000])
    return fig


def build_figures(regions=REGIONS, start=YEARS[0], end=YEARS[-1], country=None):
    return {
        "gdp": area_chart("gdp", 1e12, "$%{y:.2f}T", dict(tickprefix="$", ticksuffix="T"), regions, start, end),
        "population": area_chart("pop", 1e3, "%{y:.2f}B", dict(ticksuffix="B"), regions, start, end),
        "bubble": bubble_chart(regions, country),
        "hdi": hdi_chart(regions),
        "power": power_chart(regions, country),
    }


def kpi_values(regions=REGIONS):
    data = SNAPSHOT[SNAPSHOT["region"].isin(regions)]
    if data.empty:
        return ["–"] * len(KPI_LABELS)
    both = data.dropna(subset=["gdp_pc", "hdi"])
    gdp, pop = data["gdp"].sum(), data["pop"].sum()
    # A correlation needs at least three countries to mean anything
    r = f"{both['gdp_pc'].corr(both['hdi']):.2f}" if len(both) > 2 else "–"
    return [f"${gdp / 1e12:.1f}T", f"{pop / 1e3:.2f}B", f"${gdp / pop / 1e6:,.0f}", f"{data['hdi'].mean():.2f}", r]


# ---------- Dash app ----------

def create_app():
    from dash import Dash, Input, Output, dcc, html

    heights = {key: fig.layout.height for key, fig in build_figures().items()}
    app = Dash(__name__, title=TITLE, assets_folder=str(HERE / "assets"))

    def field(label, *children):
        return html.Div([html.Span(label, className="field-label"), *children], className="field")

    def table(headers, rows):
        return html.Table([
            html.Thead(html.Tr([html.Th(h) for h in headers])),
            html.Tbody([html.Tr([html.Td(c) for c in row]) for row in rows]),
        ])

    def year_select(name, value):
        return dcc.Dropdown(YEARS, value, id=name, clearable=False, className="year")

    app.layout = html.Main(className="page", children=[
        html.H1(TITLE),
        html.P(LEDE, className="lede"),
        html.Div(className="filters", children=[
            field("Trend years", html.Div([year_select("start", YEARS[0]), year_select("end", YEARS[-1])], className="pair")),
            field("Highlight a country", dcc.Dropdown(COUNTRIES, id="country", placeholder="None", className="country")),
            field("Regions", dcc.Checklist(
                id="regions", value=REGIONS, className="chips",
                options=[{"value": r, "label": html.Span([
                    html.Span(className="swatch", style={"background": REGION_COLORS[r]}), " " + r])} for r in REGIONS])),
        ]),
        html.Div(id="kpis", className="kpis"),
        html.Div(className="grid", children=[
            html.Section(className="card wide" if wide else "card", children=[
                html.H2(title), html.P(text),
                dcc.Graph(id=f"chart-{key}", style={"height": heights[key]}, config={"displayModeBar": False, "responsive": True}),
            ]) for key, (title, text, wide) in CHARTS.items()
        ]),
        html.Details([html.Summary("2014 data by country"), html.Div(id="table-country", className="scroll")]),
        html.Details([html.Summary("GDP by region and year (US$ trillions)"), html.Div(id="table-gdp", className="scroll")]),
        html.Details([html.Summary("Population by region and year (billions)"), html.Div(id="table-pop", className="scroll")]),
        html.P(NOTES, className="notes"),
    ])

    @app.callback(
        [Output("kpis", "children")] + [Output(f"chart-{key}", "figure") for key in CHARTS]
        + [Output("table-country", "children"), Output("table-gdp", "children"), Output("table-pop", "children")],
        Input("regions", "value"), Input("start", "value"), Input("end", "value"), Input("country", "value"),
    )
    def update(regions, start, end, country):
        regions = [r for r in REGIONS if r in (regions or [])]
        start, end = min(start, end), max(start, end)
        figures = build_figures(regions, start, end, country)
        kpis = [html.Div([html.Div(label, className="kpi-label"), html.Div(value, className="kpi-value")], className="kpi")
                for label, value in zip(KPI_LABELS, kpi_values(regions))]

        def cell(value, digits):
            return "–" if pd.isna(value) else f"{value:,.{digits}f}"

        data = SNAPSHOT[SNAPSHOT["region"].isin(regions)]
        countries = table(COUNTRY_COLUMNS, [
            [r.country, r.region, cell(r.gdp / 1e9, 1), cell(r.gdp_pc, 0), cell(r.pop, 2),
             cell(r.life, 1), cell(r.power, 0), cell(r.hdi, 3)]
            for r in data.itertuples()
        ])

        def yearly(column, scale):
            pivot = TOTALS[TOTALS["year"].between(start, end)].pivot(index="year", columns="region", values=column)
            return table(["Year", *regions], [
                [year, *[cell(row[r] / scale, 2) for r in regions]] for year, row in pivot.iloc[::-1].iterrows()])

        return [kpis, *figures.values(), countries, yearly("gdp", 1e12), yearly("pop", 1e3)]

    return app


if __name__ == "__main__":
    create_app().run(debug=False, port=8050)
