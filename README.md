# World Economic Report

![World Economic Report](portfolio/thumbnail.png)

I took 59 years of World Bank data on 211 countries, cleaned it in Python, joined it to the UN's Human Development Index (HDI), and turned it into a one-page report on how the world economy grew and how far apart its regions still are.

**[View the live project page](https://gambal2.github.io/world-economic-report/)** or explore the [interactive dashboard](https://gambal2.github.io/world-economic-report/world_economic_dashboard.html).

## What I found

- World GDP reached $78.5 trillion in 2014. East Asia & Pacific became the largest regional economy a year later.
- Sub-Saharan Africa's population more than doubled between 1990 and 2018, yet it has the lowest average HDI: 0.53, against 0.92 for North America.
- The correlation between GDP per capita and HDI in 2014 was **0.65** across 186 countries. With the log of GDP per capita it rises to 0.93, because HDI levels off as countries get richer.

The [project write-up](portfolio/project-writeup.md) covers each objective and how I solved it.

![GDP and population by region](portfolio/screenshots/03-gdp-and-population.png)

## Files

| File | What it is |
|---|---|
| `World_Economic_Indicators.ipynb` | The full analysis, with outputs |
| `world_economic_report.png` | The final one-page report |
| `world_economic_dashboard.html` | Interactive dashboard, opens in a browser |
| `dashboard.py` | The same dashboard in Python (Dash) |
| `index.html` | The project page |
| `build_html.py`, `build_showcase.py` | Scripts that build the two HTML pages |
| `WorldBank.xlsx`, `HDI.csv` | The data, with a data dictionary |

## Run it

```bash
pip install -r requirements.txt
python dashboard.py
```

## Data

World Bank development indicators and the UN Human Development Index, from the [Maven Analytics dataset](https://maven-datasets.s3.amazonaws.com/World+Economic+Indicators/World+Economic+Indicators.zip). This was a guided project.
