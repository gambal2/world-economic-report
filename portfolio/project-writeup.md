# World Economic Report

## Project excerpt

I took 59 years of World Bank data on 211 countries, cleaned it in Python, joined it to the UN's Human Development Index, and turned it into a one-page report on how the world economy grew and how far apart its regions still are.

## Project description

For this guided project I played a data journalist at The Numbers, a magazine about the global economy. The World Bank had just released its annual report, and my job was to turn it into an infographic a reader could take in on one page.

I worked with two files. The World Bank file has 12,449 rows, one per country per year from 1960 to 2018. The UN file adds the Human Development Index (HDI), a score that combines health, education and income. I did the cleaning and analysis in pandas and drew the charts in matplotlib.

A few things stood out. East Asia & Pacific passed Europe & Central Asia in 2015 to become the largest regional economy. Sub-Saharan Africa's population more than doubled between 1990 and 2018, yet the region has the lowest average HDI, at 0.53 against 0.92 for North America.

The data also had a trap in it. Europe & Central Asia jumps in 1990, and it looks like growth until you check which countries are reporting. Thirteen of them, including Poland and Kazakhstan, simply weren't in the data the year before. I say so in the report so nobody reads it as a boom.

I finished with an interactive dashboard, in both HTML and Python, for anyone who wants to look up their own country.

Tools: Python, pandas, matplotlib, Plotly, Dash, Jupyter Notebook

## Objectives, tasks and how I solved them

### Objective 1: Prepare and QA the data

**Import the World Bank Excel file.**
I loaded it with `pd.read_excel` and got 12,449 rows and 15 columns.

**Use "GDP" and "GDP per Capita" to calculate population in millions and create a "Population (M)" column.**
GDP per capita is GDP divided by population, so I divided GDP by it to get population back, then divided by a million. China came out at 1,359 million for 2014 and India at 1,296 million, which told me the formula was working.

**Perform basic profiling and QA on the data.**
I checked data types, missing values, duplicates and negative numbers. Every country and year appears once, and nothing is negative. Power consumption was the weak spot: 53% of it is missing and it all but stops after 2014. Sudan also shows zero power use in 15 years, which I treated as missing readings and not real values. This is where I found the 1990 jump, by counting how many countries report each year.

**Filter the data to 2014 and join it with the HDI csv file on "Country Code".**
I used a left join so no World Bank country would drop out, and had pandas check that each one matched only once. Of 211 countries, 192 matched and 188 had an HDI value for 2014. Most of the rest are territories like Greenland and Guam that don't get their own score.

### Objective 2: Prepare the data for visualization

**Create a "gdp_pivot" table with years as rows, regions as columns, sum of GDP as values.**
One `pivot_table` call turned 12,449 rows into 59, one per year, with a column for each of the seven regions.

**Create a "pop_pivot" table with years as rows, regions as columns, and sum of population as values.**
Same table, using the population column I had made earlier.

**Create a "wb_hdi_by_region" table by calculating the average HDI for each region and sorting from highest to lowest.**
I grouped by region, averaged the 2014 HDI and sorted it. I kept a count of countries next to each average, because North America's 0.92 comes from only two: the United States and Canada.

### Objective 3: Visualize the data

I gave each region one color and kept it in every chart that shows regions.

**Create a stacked area chart showing the growth of GDP over time, with each stack representing a geographic region.**
World GDP reached $78.5 trillion in 2014, and you can see the dips in 2009 and 2015.

**Create a stacked area chart showing the growth of population over time, with each stack representing a geographic region.**
I reused the function from the GDP chart. Sub-Saharan Africa grew fastest, to 2.1 times its 1990 size by 2018.

**Create a bubble chart with life expectancy for each country in the x-axis, GDP per capita in the y-axis (log scale), and population as the bubble size.**
People live longer in richer countries. The log scale matters here, because on a normal axis the poorer countries all pile up at the bottom. I plotted 189 countries and labeled four of the biggest.

**Create a bar chart to show average HDI by region (make sure the region colors match).**
North America leads at 0.92 and Sub-Saharan Africa is last at 0.53. Latin America, the Middle East and East Asia are almost tied, at 0.73 to 0.74.

**Create a scatterplot with power consumption in the x-axis and GDP per capita in the y-axis, then use HDI as a color scale for the dots (make sure to remove outliers like Iceland).**
Iceland uses almost 54,000 kWh per person, more than twice as much as Norway in second place. I set a cutoff of 30,000 kWh, which removes Iceland and nothing else. The correlation between power use and income went from 0.68 to 0.83.

### Objective 4: Build a final report

**Assemble the 5 visualizations you have created into a single page (or figure).**
I had written each chart as a function that can draw anywhere, so building the page meant calling those five functions on one matplotlib grid.

**Add an overall title and descriptive text to add context for the reader.**
I called it "The State of the Global Economy", opened with a short summary of the findings, and put the sources and data warnings at the bottom.

### Final question: What was the correlation between GDP per capita and HDI in 2014?

**0.65**, or 0.6493 before rounding, across 186 countries.

That number undersells the link, though. Correlation looks for a straight line, and this one bends: HDI climbs quickly while a country is poor, then levels off as it gets richer. When I used the log of GDP per capita instead, the correlation rose to 0.93.
