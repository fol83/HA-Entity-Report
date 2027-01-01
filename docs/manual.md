# HA Entity Report: Manual

Version 1.24.1. This manual is also in the app under “Settings, Help”, with search, guided tours and printing.

- **Getting started**
  - [What HA Entity Report does](#ueberblick)
  - [All features at a glance](#funktionen)
  - [First setup](#einrichtung)
  - [How a report is made, in pictures](#rundgang)
  - [See only what you need](#auswahl)
  - [Checklist for the year](#checkliste)
- **Explained step by step**
  - [Quick tour](#tour-rundgang)
  - [Read meters](#tour-zaehler)
  - [Enter costs](#tour-kosten)
  - [Your first report](#tour-bericht)
  - [Set up](#tour-einrichten)
- **Analyse**
  - [My home](#zuhause)
  - [Setup of solar system, battery and car](#aufbau)
  - [Confirm changes](#aenderungen)
  - [Electricity, gas and water](#auswerten)
  - [Solar system and battery](#solar)
  - [Upgrades: what pays off?](#modern)
  - [Promise check: do the savings hold?](#versprechen)
  - [AC and heat pumps: estimating the COP](#split)
  - [Calculate solar yield](#sonne)
  - [Heating](#heizung)
  - [Company car](#firmenwagen)
  - [Indoor climate](#raumklima)
  - [Entities](#entitaeten)
- **Record**
  - [Meters without a sensor](#zaehler)
  - [Distribution at home](#topologie)
  - [Meter analysis](#zaehlerwerte)
  - [Read the meter from a photo](#fotos)
  - [Heating oil, LPG and pellets](#vorrat)
  - [Enter costs](#kosten)
  - [Machines and small businesses](#maschinen)
- **Reports**
  - [Create reports](#erstellen)
  - [Report archive](#archiv)
  - [Reports on the dashboard](#dashboard)
  - [Design your own reports](#designer)
  - [The invoice block](#rechnung)
  - [The calculator](#rechner)
  - [Cover letter with letterhead](#brief)
  - [Text blocks and placeholders](#texte)
  - [Design the Excel file](#excel)
  - [Templates](#vorlagen)
  - [Combine your own report](#baukasten)
  - [Power guzzlers and sensor check](#geraete)
  - [Split running costs between flats](#mieter)
  - [Claiming charging costs from your employer](#arbeitgeber)
- **Settings**
  - [Basic data](#grunddaten)
  - [Meters and sensors](#messgeraete)
  - [Prices](#preise)
  - [Automatic reports](#automatik)
  - [Language](#sprache)
- **Data and security**
  - [Where is the data?](#daten)
  - [Who may do what?](#zugriff)
  - [Back up and update](#sicherung)
  - [If something goes wrong](#probleme)
- **About this project**
  - [What you should know](#hinweise)
  - [Privacy](#datenschutz)
  - [Licences](#lizenzen)

## Getting started

<a name="ueberblick"></a>
### What HA Entity Report does

The app evaluates what Home Assistant measures anyway: electricity, gas, water, charging, temperature and humidity. You can add meters you read by hand and costs you enter yourself. The result is a report as PDF or Excel, with a cover letter if you like.

The menu from top to bottom:

| Area | What you find there |
|---|---|
| Search | jumps to any page, report or entity, also with Ctrl + K |
| New analysis | the assistant guides you to a finished report |
| Assign entities | search and check all entities, drag them into reports or onto meters |
| Analyses | my home, overview, electricity, solar system, heating, gas, water, company car, indoor climate, AC and heat pumps, costs, upgrades, solar yield |
| My reports | your own reports, with a matching icon |
| My meters | meter analysis, distribution at home and reading meters |
| Reports | create, report archive, report automation, Entity Report Card |
| Settings | setup, basic data, meters, prices |
| Help | this manual with search, pictures and tours |

Click a heading in the menu to collapse its group.

The question mark at the top right helps on every page: it shows you around in a short tour or opens the matching chapter of this manual.

<a name="funktionen"></a>
### All features at a glance

**Analyse**

| Feature | What it does |
|---|---|
| My home | what living costs per month, with overview, entities and dashboard to match your home |
| Confirm changes | deletes nothing without your consent and brings back previous details |
| Distribution at home | which meter sits behind which, without counting twice |
| Costs and consumption | electricity, gas, water and waste water by day, month or year |
| Comparison with last year | only over days that have readings in both years |
| Projection | expected costs to the end of the period, with additional payment or credit |
| Solar system | self-consumption, self-sufficiency, payback, battery, spare solar power by hour |
| Upgrades | whether heat pump, solar or battery pay off, with residual value, loan and maintenance |
| Promise check | measures after the work whether the promised savings happen, for the same weather and with a range |
| Solar yield | expected yield per roof area, from weather data or your weather station |
| Heating | gas, oil, pellets, district heating, heat pump and electric heaters compared |
| AC and heat pumps | estimated COP for split air conditioners, hot water and space heating heat pumps, with a guide for the manufacturer data |
| Weather-adjusted | consumption in the same weather, per heating degree day |
| Power guzzlers | costs and continuous load per device, what has increased |
| Sensor check | gaps, jumps, standstill, weak batteries |
| Base load | what runs around the clock and what it costs |
| Who uses what? | individual devices from the energy dashboard, by device or area |
| Indoor climate | how often you air the rooms, humidity and estimated mould risk |
| Meter analysis | all meters side by side, with last year, trend and reading reminder |
| In short | the most important changes in two or three sentences |

**Record**

| Feature | What it does |
|---|---|
| Meters without a sensor | 27 templates, from heat meters to operating hours |
| Photo recognition | reads the meter from a photo, without internet if you like |
| Stocks | consumption from a falling tank level or pellet stock |
| Check reading | shows how accurate a sensor is |
| Costs | one-off or recurring, also per machine and operating hour |
| Corrected sensor | evens out a sensor’s deviation using your readings |

**Entities**

| Feature | What it does |
|---|---|
| Search and filter | by area, label, integration and type, with current value and history |
| Assign | drag any entity into a report or onto a meter |
| Tidy up | finds what is unavailable, orphaned, without area or without label |
| Batteries and running times | how long batteries will last and how long devices were on |

**Reports**

| Feature | What it does |
|---|---|
| Assistant | takes you to a finished report in a few steps |
| Designer | drag charts, tables and invoices onto the page, whole devices too |
| Calculator | calculate with entities, with brackets and the correct order of operations |
| Suggested layout | a matching PDF and Excel for every report, portrait or landscape per page |
| Cover letter | letterhead to DIN 5008, text blocks, closing, signature |
| Allocation | split costs between flats by area, people, units or shares |
| Excel | your own sheets with real charts and sum formulas |
| Combine | build reports from chapters, 5 layouts for PDF and 3 for Excel |
| Templates | 46 ready-made analyses and statements, save and share your own |
| Report automation | set for each report when it is created and for which period |
| Report archive | browse, download and delete finished files in the app |
| Entity Report Card | reports as a card on the dashboard, released individually for other users |
| Languages | interface and reports in German and English, set separately |

<a name="einrichtung"></a>
### First setup

When you open the app for the first time, you choose what interests you. This becomes your plan, with one step for each item. For electricity, for example, it goes on like this:

1. **Choose the meter:** if Home Assistant already measures it, tap it. Otherwise choose to read it yourself.
2. **Enter the price:** the unit price and base price are on your last bill. Enter them including VAT.
3. **See the report:** choose what goes in. The report then appears in the menu under your own reports.

You can stop at any time. Carry on with “New analysis”, which also offers solar system, heating, water, company car, tenant statement, indoor climate and machines. **Settings, Setup** shows what is still missing.

<a name="rundgang"></a>
### How a report is made, in pictures

**1. Look at the overview.** At the top you choose a month, a year or any period.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/uebersicht.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/uebersicht.webp" alt="Cost overview" width="640"></a>

**2. Start a new analysis.** The assistant only asks what it needs.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/assistent.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/assistent.webp" alt="Choices in the assistant" width="640"></a>

**3. Adjust it in the designer.** Drag readings from your devices onto the blocks. Every change is saved automatically.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/designer.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/designer.webp" alt="Designer with an invoice" width="640"></a>

**4. Cover letter and page preview.** The “PDF” step shows the real pages.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/anschreiben.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/anschreiben.webp" alt="Page preview with letterhead" width="640"></a>

**5. Export.** On the report page, tap “Export” and choose PDF, Excel or both.

<a name="auswahl"></a>
### See only what you need

When you start the app for the first time, it asks what you want to analyse. For heating and solar it asks a short follow-up: how do you heat, and do you have a battery? That decides what you see:

- **Menu:** without gas there is no gas page, without tenants no flats. You can always read meters.
- **Reports:** for each topic the app suggests reports your readings are sufficient for.
- **Setup:** your plan has one step for each item you chose.
- **Assistant and templates:** what fits comes first, everything else is behind “More analyses” and “Show all templates”.
- **PDF and Excel** leave out columns you do not need.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/auswahl.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/auswahl.webp" alt="Choices on first start" width="640"></a>

You can change your choice at any time under **Settings, Setup**. What you deselect is only hidden, your data is kept.

**Delete a single analysis:** The bin at the top next to the pencil removes an analysis from the menu. On a phone it is behind the three dots at the top. The readings are kept. Bring it back right away with “Undo” or later under “Settings, Setup”.

<a name="checkliste"></a>
### Checklist for the year

**Every month**

- read meters without a sensor, ideally with a photo
- enter bills under costs
- send the charging statement to your employer

**At the turn of the year**

- read all meters on 31 December and keep the record from the meter readings report
- enter new prices in advance
- decide whether the tariff or the flat rate applies to the company car in the new year
- create the statement for tenants; in Germany it must arrive within twelve months of the end of the period

## Explained step by step

<a name="tour-rundgang"></a>
### Quick tour

1. Everything you need is on the left: analyses, your reports, meters and the archive. The settings are at the very bottom.
2. Choose a month, a year or any period here. The arrows step through.
3. The key figures, compared with last year.
4. Tap a bar to see details. Tapping the legend hides a series.
5. “New analysis” starts an assistant that takes you to a finished report.
6. The question mark is on every page. It helps right where you are.

<a name="tour-zaehler"></a>
### Read meters

1. Add a meter here. Templates fill in the unit and type for you.
2. Every meter has a card. “Read meter” opens the entry form, with a photo if you like.
3. From the second reading on you see the consumption. Home Assistant gets the meter as a device with its own statistics.

<a name="tour-kosten"></a>
### Enter costs

1. Enter anything without a meter here, for example insurance or refuse collection.
2. Recurring costs are spread evenly over the days, so they fit any period.
3. Use cost centres to assign costs to a machine, a vehicle or a room.

<a name="tour-bericht"></a>
### Your first report

1. Choose what you want to evaluate. The assistant then only asks what it needs.
2. Three ways to your own report: from a template, from chapters or designed freely.
3. Templates for typical statements are here. You can save and share your own.
4. Every finished file ends up in the report archive. You can browse it here without downloading it.

<a name="tour-einrichten"></a>
### Set up

1. Assign the meters first. The consumption of the last 30 days helps you check.
2. Then enter the prices from your last bill. New prices can be entered in advance with a start date.
3. Enter sender, contacts and flats just once. Cover letters and allocation use them.
4. Finally, you can have reports created automatically, whenever and for whichever period you like.
5. See what is still missing here, change what you analyse and set the language.

## Analyse

<a name="zuhause"></a>
### My home

Under **Analyses, My home** you answer a few questions about building, heating, electricity, solar system, battery, car, air conditioner, water and running costs. The app then shows which readings it needs and sets everything up at the push of a button.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/zuhause.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/zuhause.webp" alt="My home with all housing costs" width="640"></a>

**What measures this?** For each value the app suggests a matching sensor. If nothing measures it, the app creates a meter to read by hand, with area and label. You can change any value or leave it for later.

| Your detail | What the app sets up |
|---|---|
| Oil, LPG, pellets | stock with level, consumption, mixed price and range |
| Fireplace | wood stock in stacked cubic metres, price per kWh of heat |
| Heat pump | electricity and heat, performance factor, with its own tariff if you like |
| Central heating | heat cost allocators or heat meter, plus hot water |
| Solar system | yield per inverter and feed-in |
| One or more batteries | charged and discharged per battery, up to six |
| Electric car | charging, kilometres, reimbursement for company cars |
| Car as storage | electricity coming back from the car |
| Air conditioner or hot water heat pump | estimated COP from your sensors and the manufacturer data, plus a report |
| High and low tariff | both registers with their own price |

Matching reports are added and, if you like, key figures as entities, for example housing costs per month, tank level, performance factor or self-sufficiency. “Create dashboard” turns them into a dashboard of their own in Home Assistant. Meters and key figures need the MQTT integration.

**What the overview shows**

- **Housing costs:** energy, water and fixed costs together, per month, per m² and per person
- **Heat:** your consumption per m², placed in the classes of the German energy certificate
- **Solar system:** measured yield compared with the usual one, estimated from power, orientation, tilt and location
- **Dates:** for example chimney sweep and end of contract
- **Still missing:** values without a sensor or reading

<a name="aufbau"></a>
### Setup of solar system, battery and car

How the app calculates self-consumption and self-sufficiency depends on what your devices measure.

| Setup | What to choose |
|---|---|
| Panels facing east and west | one roof area per direction |
| Two inverters with their own value | 2 separately metered inverters |
| Everything goes to the grid | full feed-in, one meter is enough |
| One system full, one with surplus | “Both”, with two feed-in meters |
| The inverter throttles down | zero feed-in, no feed-in meter |
| Retrofitted battery, separate device | own inverter |
| Battery and panels on one device | hybrid inverter |
| Battery at the balcony solar | “With its own battery” for balcony solar |
| Several batteries | “Add battery”, each with its own type and capacity |

**Several batteries:** types can be mixed, for example one on the hybrid inverter and one retrofitted. Each keeps its sensors, even if another is added or removed. Battery modules that are metered together count as one battery.

**What does the yield value show?** If it also rises while the battery is charging, it counts everything the panels produce. If it shows something at night while discharging, it only counts what reaches the house.

**If the car returns electricity,** the app needs a separate meter for it. Only what stayed in the car then counts as charging, for the reimbursement too.

Electricity from a combined heat and power unit or a wind turbine is not calculated separately yet.

<a name="aenderungen"></a>
### Confirm changes

If your details change, for example from oil to heat pump, some things no longer match. The app does not delete anything by itself. What is left over is listed under **Settings, Confirm changes**. While something is waiting there, the item also appears at the top of the menu.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/aenderungen.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/aenderungen.webp" alt="Confirm changes" width="640"></a>

- **Ticked:** is deleted as soon as you confirm.
- **Not ticked:** stays, and the app does not ask again.
- **Bring back previous details:** undoes the whole change. What was created for it disappears again.

Meters with readings are never preselected.

**Your entities are safe:** the app never deletes what was already in Home Assistant, neither entities nor devices nor their history. If such a sensor no longer fits, the app only removes the assignment. It can only delete what it created itself.

**Just testing?** “Delete details” on the “My home” page resets everything. You then confirm here what should disappear.

<a name="auswerten"></a>
### Electricity, gas and water

- **Period:** month, year or custom at the top. The arrows step through.
- **Tap a bar:** shows details. From a month you can open its days.
- **Tap the legend:** hides a series and shows it again.
- **Per month or cumulative:** cumulative shows early whether a year is getting more expensive.
- **Pencil at the top (behind the three dots on a phone):** rebuild the page in the designer. You can restore the original at any time.

The comparison with last year only starts on the first day that has readings in both years. The date is shown next to it.

**Heating degree days:** for each day, 20 °C minus the daily mean, as soon as the mean is below 15 °C. If consumption per degree day falls, you heated more economically in the same weather.

<a name="solar"></a>
### Solar system and battery

The app needs three meters: generation, feed-in and grid consumption. If you have a battery, charging and discharging are added.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/solar.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/solar.webp" alt="Solar system page" width="640"></a>

| Value | Meaning |
|---|---|
| Self-sufficiency | share of your consumption that did not come from the grid |
| Self-consumption rate | share of the solar power you used yourself |
| Benefit | grid electricity saved plus feed-in payment |
| Battery efficiency | energy discharged per energy charged |
| Full cycles | energy discharged divided by the capacity |

**Reports on this topic**

- **Solar system at a glance:** yield, self-consumption and benefit over the year.
- **Payback:** what has been earned and when the system is paid off. The app estimates months before measurement began and says so.
- **Battery report:** efficiency, full cycles, losses and benefit. With several batteries, each one separately too.
- **Is a battery worth it?** Uses your hourly values to work out what batteries from 1 to 15 kWh would have achieved.
- **Move consumption into the sun:** at what time power is left over and what uses a lot.

**Battery connected directly to the panels:** with some batteries for balcony systems the solar meter only measures behind the battery. In that case switch on “connected directly to the panels”, otherwise the app counts the power twice.

Taxes, interest and future electricity prices are not included. The results are estimates, not a promise.

<a name="modern"></a>
### Upgrades: what pays off?

Under **Analyses, Upgrades** you see whether different heating, a solar system or a battery pays off for you. Consumption and prices come from your readings. Only the year your heating was built is still needed.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/modern.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/modern.webp" alt="Upgrade calculator" width="640"></a>

**How it is calculated:** like energy consultants do, following the German guideline VDI 2067, over 20 years. It includes purchase, grant, loan with interest and repayment, energy, maintenance, repairs, replacement of inverter and battery, and the residual value at the end.

**Everything is compared with “Carry on as before”.** New heating is due there too once the old one reaches its end. That is why age matters: replacing young heating costs you its residual value, replacing old heating does not.

| Verdict | Meaning |
|---|---|
| Pays off | a benefit even with cautious assumptions |
| Probably pays off | a benefit in the expected case, a smaller loss when calculated cautiously |
| Uncertain | if things go badly you lose more than you would otherwise gain |
| Only if things go well | a benefit only with favourable assumptions |
| Does not pay off | more expensive in every case |

- **Household and heating electricity** are shown separately. Solar power is scarce in winter, when the heat pump runs.
- **For packages** you see what heat pump and solar bring on their own. This reveals when one carries the other.
- **Battery size:** the table shows what each size adds.
- **Quotes:** average prices are preset. Enter prices, performance factor and interest from your quotes for a more accurate result.
- **Save as report:** creates the comparison and the financial plan as PDF and Excel.

All assumptions with sources are at the bottom of the page under “How the app calculates”. Grants and laws apply to Germany and change often. The result is an estimate and does not replace energy advice.

<a name="versprechen"></a>
### Promise check: do the savings hold?

The upgrade calculator forecasts savings. After the work, the promise check measures whether they really happen. You find it under **Analyses, Upgrades**.

1. **Before the work:** Open the measure and tap **Save promise**. The app stores the forecast and up to one year of your readings. Nothing is lost when the old meter is removed.
2. **After the work:** Enter the date at **Work done?**. Assign new meters, for example the heat pump electricity meter.
3. **Wait:** Heating gets a verdict after about three to four cold weeks, a solar system after around three months. A full year is most accurate.

**Your own promise:** Enter what the quote says, for example “15 % less heating energy”. This also works afterwards, as long as Home Assistant has readings from before.

| Verdict | Meaning |
|---|---|
| Exceeded | certainly saved more than promised in the favourable case |
| Kept | the promise is met even at the lower end of the measurement |
| Probably kept | the measured value meets the promise, but the measurement is still imprecise |
| Unclear | less was saved, or the measurement is too imprecise to be sure |
| Not kept | certainly saved less than cautiously promised |

**How it is calculated**

- **Same weather:** From the time before the work, the app learns how much energy your home needs per heating degree day. It uses this to work out what the old heating would have used in the weather afterwards.
- **Same prices:** Promise and measurement use the prices of each day. Keep the price of the old heating up to date too.
- **Performance factor:** On cold days a heat pump needs more electricity per unit of heat. The promise takes this into account.
- **Range:** In nine out of ten cases the true savings lie within it. The longer the app measures, the narrower it gets.
- **Kept** means: at most 10 % below the expected value, or at least as much as in the cautious case.
- **Energy costs only:** Purchase, loan and maintenance are in the upgrade calculator.

**Outdoor temperature:** If your sensor has gaps, **Load weather data** fetches daily values for your location from Open-Meteo. This only happens when you press the button, and the location is rounded to about one kilometre.

**Good to know:** Read meters without a sensor on the day of the work, otherwise before and after get mixed. Two measures at the same time cannot be separated cleanly. Heating differently or having more people at home also changes the result. It is an estimate, not an expert report.

<a name="split"></a>
### AC and heat pumps: estimating the COP

For each split air conditioner and each heat pump for water the app estimates how much heating or cooling comes out of one kilowatt hour of electricity. For heating this is called COP, for cooling EER.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/split.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/split.webp" alt="Air conditioners" width="640"></a>

**What you need**

- a sensor for the power consumption, in watts or kWh, that measures only the air conditioner
- the outdoor temperature, preferably in the shade and not next to the outdoor unit
- the room temperature. Without a sensor the app assumes 20 °C when heating and 25 °C when cooling
- the manufacturer data

**Guide: what documents do you have?**

<a href="../ha_entity_report/app/static/hilfe/bilder/en/leitfaden.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/leitfaden.webp" alt="Guide for the manufacturer data" width="640"></a>

The app asks this when you add a unit and fills in the fields. For an existing unit, open it with “Help with filling in”. The higher in the list, the more accurate:

1. **Detailed data sheet or performance table:** several values for different temperatures.
2. **Energy label or short data sheet:** for air conditioners SEER, SCOP and kW. For heating, use the “Average” column. For water heat pumps, the efficiency in percent.
3. **Type plate or shop page:** capacity in kW and power input in watts. Use the rated values, not the maximum values.
4. **Only the energy class** (air conditioners): the app uses the lowest value that still qualifies for the class.
5. **None of these:** for air conditioners the legal minimum applies, for heat pumps a cautious assumption.

The report also states where the values come from. If you find the data sheet later, simply add the values.

**Finding the manufacturer data**

SCOP and SEER are printed on the energy label. The product data sheet under Regulation (EU) 206/2012 is more accurate. It lists four values each: COPd and Pdh at −7, 2, 7 and 12 °C, EERd and Pdc at 35, 30, 25 and 20 °C. The rated point under EN 14511 at 7 °C is optional.

**How it is calculated**

1. Each point in the data sheet shows how close the unit gets to the physical limit.
2. For every hour, this share is converted to your temperatures.
3. If the unit runs harder than at the data sheet point, or cycles on and off, the value drops.
4. Finally 10% is deducted for real life. You can change this under “Fine tuning”.

**Degree days**

Heating degree days show how cold it was: per day 20 °C minus the daily mean, once it is below 15 °C. Cooling degree days are the daily mean minus 20 °C on warmer days. Only days with power readings for the unit count. From this follow electricity, heat or cooling and costs per degree day. If electricity per degree day falls, the unit works more economically in the same weather. Below 30 heating or 10 cooling degree days there is no value.

**As entities in Home Assistant**

Switch this on at the bottom of the unit. Home Assistant then shows a separate device with up to 24 entities:

- COP or EER for the last hour, today, the month and the year, with the range as an attribute
- heat, cooling or hot water delivered and electricity costs in the year
- heating and cooling degree days, plus electricity, heat or cooling and costs per degree day

The app takes the area from the room sensor, for heat pumps from the power sensor, and sets the label “AC and heat pumps”. Values arrive shortly after every full hour. When the unit is not running, the COP of the last hour is “Unknown”. The MQTT integration is required. When you switch it off, the app asks before it removes the entities.

**How accurate is it?**

It is an estimate, because nobody measures the heat. It cannot detect dirty filters or low refrigerant. That is why there is always a range: the upper end is the data sheet, the lower end deducts another 15 percentage points.

If several indoor units share one outdoor unit, add one air conditioner and choose several room sensors. Two outdoor units on one meter cannot be separated.

**Hot water heat pump**
Choose “Heat pump for water” when adding the unit. The water temperature then counts instead of the room temperature.

- **Power:** preferably a sensor in watts. A meter in kWh works too, the app then assumes full output for hot water.
- **Water temperature:** a sensor in the tank or at the outlet. For the tank the app adds 5 °C.
- **Air:** the air the unit draws in. That can also be the basement.
- **Manufacturer data:** the full table for the Hofman Energy AI-290-06-230V is built in. For other units you enter test points, for example A7/W55 with COP and output.

If the unit uses clearly more power than the table allows, the rest counts as the electric heating rod. It turns one kilowatt hour of electricity into exactly one kilowatt hour of heat.

The app counts the heat that goes into the water. Standing losses of the tank are not deducted. If you have a heat meter, use that instead: the app then measures the performance factor rather than estimating it.

<a name="sonne"></a>
### Calculate solar yield

Under **Analyses, Solar yield** you enter output, direction and tilt for each roof area. The app shows the yield per month, the range between weak and good years and a chart of all directions.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/sonne.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/sonne.webp" alt="Solar yield calculator" width="640"></a>

| Where the sunshine comes from | What happens |
|---|---|
| Usual values | available right away, without internet, estimated for your region |
| Weather data for a place | hourly values of the last five years for your location or an address |
| Your own weather station | if your sensor measures solar radiation (W/m²) or outdoor brightness (lux), the app uses it |

**Does the station measure too little?** If it is shaded at times, the app says so and only uses the pattern. If your roof is shaded in the same way, switch on “Use readings unchanged”.

“Is it worth it?” passes the areas on to the upgrade calculator.

<a name="heizung"></a>
### Heating

Choose how you heat. You can combine several, the app converts everything into kilowatt hours of heat and compares the price.

| Heating | What you need |
|---|---|
| Gas | gas meter |
| Heating oil, pellets | tank level or stock, read by hand or by a sensor |
| District heating | heat meter |
| Heat pump | electricity meter, plus a heat meter for the performance factor |
| Electric heaters | one electricity meter per heater, for example a metering plug |

**In the same weather:** with an outdoor temperature sensor the app tells you whether you heated more economically or the winter was just milder.

**Performance factor:** heat per kilowatt hour of electricity. The report also states from which factor the heat pump is cheaper than gas.

**Stock:** for oil and pellets the app estimates how long the stock lasts and when you should order.

Electricity for heating is also part of your electricity costs, so do not add the two together.

<a name="firmenwagen"></a>
### Company car

The page shows charging energy, reimbursement and kilometres driven. You can create the statement for your employer as a PDF, with meter readings, charging point and room for a signature. Enter the number plate and charging point under **Settings, Prices**.

How to add your own letter is explained under “Claiming charging costs from your employer”.

<a name="raumklima"></a>
### Indoor climate

For each room you choose window contacts, humidity and temperature. The app suggests matching sensors from your areas in Home Assistant.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/raumklima.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/raumklima.webp" alt="Indoor climate by room" width="640"></a>

- **Windows are counted from the moment you choose them.** Home Assistant keeps this history for a few days only; the app remembers every day permanently.
- **40 to 60 percent humidity is recommended** (German Environment Agency).
- **Cold spots on walls** are estimated from indoor air and outdoor temperature, with a temperature factor of 0.7. This does not replace a measurement.
- **Better leave out interior doors,** otherwise it looks as if the window were open half the day.
- A simple contact cannot tell whether a window is tilted or wide open.

<a name="entitaeten"></a>
### Entities

“Assign entities” lists everything Home Assistant knows, with area, device, labels and integration. Disabled entities are left out.

- **Search and filter:** by name, area, label, integration and type
- **Problems first:** unavailable, orphaned, without area, without label or low battery
- **History:** tap an entity. Numbers appear as a chart, switches and contacts with duration and number of changes.
- **Own report:** one tap turns an entity with long-term statistics into a report with chart and table.
- **Add and assign:** On a PC, your reports and meters are on the left. Drag an entity onto a report, onto a single chart in it or onto a meter slot. If you open a report there, the plus next to an entity adds it directly. On a phone, tap the plus, or press and hold the row briefly and drag it.
- **Usable in reports:** Reports accept everything Home Assistant keeps in its long-term statistics. The list starts with only these entities. If you drag another one, the app offers the matching values of the same device.
- **Export the list:** the filtered list is available as PDF and Excel, for example as an inventory of your home.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/entitaeten.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/entitaeten.webp" alt="All entities with search and filters" width="640"></a>

There are also five ready-made chapters for your reports:

| Chapter | What it shows |
|---|---|
| Inventory | devices and entities per area |
| Tidiness | devices without area or label, empty areas, duplicate names, orphaned entities |
| Unavailable | which devices are down right now and since when |
| Batteries | level, loss per month and roughly how long they will last |
| Running times | how long lights and switches were on and how often they were switched |

Running times only go back as far as Home Assistant keeps its history, usually ten days. After a restart, “since when” counts from the restart.

## Record

<a name="zaehler"></a>
### Meters without a sensor

Under **My meters, Read meters** you add what Home Assistant does not measure itself.

1. Add a new meter and choose a template, for example garden water, heat or operating hours.
2. Enter name, area and meter number.
3. Enter the first reading. Consumption appears from the second reading on.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/zaehler.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/zaehler.webp" alt="Meter templates" width="640"></a>

The meter appears in Home Assistant as a device with an area and a label. Its statistics can also be selected in the energy dashboard. The MQTT integration has to be running.

**Meter replaced?** Switch on the option for a replaced meter when you take the reading. Enter the last reading of the old meter at the top and the first reading of the new one below.

**Is the reading right?** Before saving, the app compares it with your previous readings. If it looks unlikely, the app asks and often suggests the right one. If it is correct after all, save it with “It is correct, save”. The app checks for:

- much more or much less consumption than usual
- a forgotten decimal point and swapped digits
- an unchanged reading for more than a week although you usually use some
- more in the tank than fits
- a large deviation from the comparison sensor

Unusual older readings are marked red in the list. If a reading is lower than the previous one, the app only saves it after you switch on the option for a replaced meter.

**Check reading:** choose a sensor to compare with. From the second reading on you see how far it is off.

**Corrected sensor:** switch it on for the meter if a sensor is off. The app then creates a second sensor in Home Assistant. It continues counting with the original, compensates for the measured deviation and is right again after every reading. The original stays unchanged. You can select the corrected sensor in the energy dashboard.

<a name="topologie"></a>
### Distribution at home

Some sensors are located behind others: the plug at the fridge is on the kitchen circuit, and that is behind the main meter. If you add them all up, the fridge counts twice. Under **My meters, Distribution at home** you define which meter is located behind which.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/topologie.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/topologie.webp" alt="Distribution at home" width="640"></a>

- **Starting point** are the individual devices from the Home Assistant energy dashboard, including their upstream devices.
- **Assign:** Drag a meter onto the one it is located behind. On a phone, press and hold briefly or tap the list icon.
- **Suggestions:** If name or area match a circuit, the app suggests the assignment. It first checks whether the readings fit.
- **Distribution board:** For a sub-distribution board without its own meter, create one here. It groups everything behind it.
- **Not measured individually** is the remainder that no downstream meter records.

The page is available for electricity, water and gas. The assignment also applies to “Who uses what?” and the power hog report. The app does not change the energy dashboard itself.

<a name="zaehlerwerte"></a>
### Meter analysis

**My meters, Meter analysis** shows all meters side by side: those you read by hand and the assigned devices. Each card shows the consumption in the chosen year, the comparison with last year and the months as bars.

Below are the trend per month or year and a table with average and highest month. Only months with values in both years are compared. If a reading is more than a month old, the page reminds you.

<a name="fotos"></a>
### Read the meter from a photo

Start a reading, then tap the photo button. The app reads the value and fills it in. Nothing is saved until you confirm.

- Get close and avoid reflections.
- Enter the number of decimal places; on the meter they are usually red.
- An older picture from your library brings its own time.

**As evidence:** confirmed photos are stored in Home Assistant under Media, auswertungen, Zaehlerfotos. Each meter has a folder there with one subfolder per year. Date, time and reading are in the file name, for example `Gas_cellar/2026/2026-12-29_13-05_1234-567_m3.jpg`. If you delete a reading or the meter, its photos are deleted too.

By default the app reads the photo itself, without internet. Under photo recognition you can choose an AI service from Home Assistant instead. The photo is then sent there, and it may cost money.

<a name="vorrat"></a>
### Heating oil, LPG and pellets

Here you enter what is left. Consumption is the decrease between two readings.

**Sensor in the tank?** Choose it as the level sensor of the meter. The app then enters the level by itself and notices when the tank was refilled. If it measures percent, also enter the tank size. You add the price of the delivery by hand.

After a delivery, switch on “Has been refilled” and enter:

- **Level before refilling:** what was still in the tank.
- **Quantity:** the app works out the level afterwards. If the tank shows something else, change it.
- **Price:** per 100 litres, for pellets per tonne. Or enter the invoice amount.

**Average price:** the rest counts at the old price, the new quantity at the new one. Example: 500 L at €90 and 3,000 L at €110 per 100 L give €107.14. From the day after the delivery the app uses this average for your heating costs. It takes precedence over the price in Settings.

With the first reading you can enter when you last refilled and what it cost. To include the tank in the heating costs, tap “Include in the analysis” on the meter.

<a name="kosten"></a>
### Enter costs

**Costs** holds everything without a meter: property tax, insurance, refuse collection, maintenance.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/kosten.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/kosten.webp" alt="Recorded costs" width="640"></a>

| Entry | How it counts |
|---|---|
| One-off | on the day you enter |
| One-off with an end date | spread evenly over the period |
| Every month, quarter or year | spread evenly over the days, until the end date |

In the designer you find all values under recorded costs. Drag them into charts and invoices from there.

<a name="maschinen"></a>
### Machines and small businesses

Create a cost centre for each machine, vehicle or room. If you assign an electricity meter, its energy is added to the costs at the unit price. With an operating hours meter you also see the cost per hour.

The chart symbol next to the cost centre turns it into a report.

## Reports

<a name="erstellen"></a>
### Create reports

Under **Create report** there are three ways: from a template, from chapters or designed freely. Your reports are listed below to open, change and delete.

**Quick export** creates a finished analysis as PDF or Excel. You only choose areas, period and format. The meter readings report records all readings on one day.

**Extended with detail pages** is switched on. The report then also explains what is behind the numbers:

| Chapter | Content |
|---|---|
| Key points | the results in a few sentences |
| Why have costs changed? | how much of the change comes from prices, weather and consumption |
| Years compared | the same period in up to six years |
| Benchmarks | cost per day, person and m², price including base price, CO₂ |
| Outlook and instalments | next year’s cost at today’s prices and whether your instalments are enough |
| Weekdays and unusual days | for electricity and water, plus base load, power guzzlers, solar system and water check |
| Gas use by outdoor temperature | days with similar weather, this year and last year |
| Readings | which days are missing |

Anything that cannot be calculated from your readings is left out. Weather and CO₂ are estimates. The page for your employer stays unchanged, and a report for the company car alone gets no detail pages.

Switch the detail pages off for the short report. In report automation you set this for each plan. The chapters are also available in the designer as an analysis, and together in the template “Extended energy report”.

<a name="archiv"></a>
### Report archive

Every finished file is in the **report archive**, newest first. Tap one to browse it right away: PDF page by page, Excel as a table. Charts in Excel only show after opening the file.

From here you download, share or delete files. Use “Select” to delete several at once. The files are stored in the folder `/media/auswertungen`.

<a name="dashboard"></a>
### Reports on the dashboard

The card “HA Entity Report Card” shows any report directly on a dashboard in Home Assistant. It is a separate project: https://github.com/fol83/HA-Entity-Report-Card

1. Install the card once, the project page has the instructions.
2. Open your dashboard, tap “Edit” and add the card “HA Entity Report”.
3. Choose report and period. If you like, the card shows only some parts or lets you switch the period.

**Your house on the dashboard:** choose “My home” as the report. The card shows your drawn house with monthly costs, consumption, ring and bar charts, and at night in a dark theme. Under “Show only these parts” you can pick just the house or just the bars, for example. For a single month the bars are shown day by day. The report appears once you have answered the questions under “My home”.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/hauskarte.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/hauskarte.webp" alt="My home as a card on the dashboard" width="640"></a>

The card uses the colours and font of your theme and reloads the values every 15 minutes.

**Who sees what?** Administrators see all reports. For other users, release them one by one under “Reports, Entity Report Card”. They can only view, not change anything. Letterheads and meter photos stay hidden from them. If you release “My home”, they also see your housing costs.

<a name="designer"></a>
### Design your own reports

Blocks and the readings of your devices are on the left, the page is in the middle, the settings are on the right.

1. Drag a block onto the page, for example bars.
2. Drag a device or a single reading onto the page. On a phone, press and hold briefly; tapping works too.
3. Tap the block and adjust it on the right.

**Dragging whole devices:** If a device has several values, the app asks which one you need. If you then drag another device into the same chart, it picks the matching value by itself.

The device list shows the current value next to each entity. Use “Filter” to narrow it down by area, label and integration.

Every change is saved automatically. Undo and redo are at the top.

The designer has three steps: **Report**, **PDF** and **Excel**. The app always suggests a matching layout for PDF and Excel. It follows your report until you change something yourself. “Back to the suggestion” restores it.

**Portrait or landscape** can be set for each PDF page individually or with one tap for all.

Changes in the report also reach the PDF and Excel. What you adjusted there yourself stays as it is. You can match them to the report again at any time.

| Key | Effect |
|---|---|
| Ctrl + Z | undo |
| Delete | delete the block |
| Alt + arrow | move the block |

**Deleting:** The bin is at the top of the open report and in the list under “Create report”. Use “Select” there to delete several at once. You can undo it right afterwards. Files already created stay in the report archive.

**Icon in the menu:** The app chooses it by name and content. Pick another one on the right under “Icon in the menu”.

<a name="rechnung"></a>
### The invoice block

An invoice consists of items. Each has a quantity and a price:

- **Quantity times price:** the quantity comes from a reading or is fixed.
- **Price per month:** for base prices; part months count pro rata.
- **Fixed amount** and **percentage of the total:** for bonus, discount or surcharge.

If the price comes from the price settings and changes during the period, you get two lines. The app deducts advance payments and states the additional payment or credit.

<a name="rechner"></a>
### The calculator

Use the “Calculator” block to calculate with your entities, for example `(grid import − car charging) × 0.32`.

1. Drag the block onto the page and choose “New calculation” on the right.
2. Drag entities from the list into the formula field or tap them. The app adds a plus between two values by itself.
3. Enter numbers, operators and brackets with the keys or your keyboard.

Multiplication and division come first, brackets before everything. The result for the selected period appears right below. Drag parts of the formula to move them; drag them out of the field to remove them.

Meters count with their consumption in the period, readings such as temperature or power with their mean.

<a name="brief"></a>
### Cover letter with letterhead

In the “PDF” step you can put a cover letter in front of the report: letterhead, text and closing.

- Until you enter your own addresses, **sample addresses** are shown. The app reminds you when exporting.
- The **sender** comes from the basic data; choose the **recipient** from your contacts.
- The letterhead follows the German standard **DIN 5008**. Form B leaves more room at the top, form A more room for text. Both fit window envelopes.
- Fold marks and a punch mark are on the left. Print at actual size, without fitting to the page.
- **Signature:** draw it in the basic data and switch it on in the closing block. Whether that is enough is up to the recipient.

<a name="texte"></a>
### Text blocks and placeholders

In a text block you can insert a ready-made text and save your own.

The app fills in words in curly brackets, for example `{zeitraum}` (period), `{empfaenger}` (recipient) or `{betrag}` (amount). The full list is below the text field. The placeholders are the same in every language.

**Only use sentences that are true for you.** The texts are not tax or legal advice.

<a name="excel"></a>
### Design the Excel file

The app suggests sheets with overview, individual values and comparison. You can change everything, add sheets and drag blocks onto them. Trend lines, data bars, colour scales, filters and mini charts exist only in Excel.

Charts and sums are real, so you can keep calculating in Excel.

<a name="vorlagen"></a>
### Templates

Under **Create report, From a template** you find ready-made statements, for example for electricity, gas, water, tenants, electric and hybrid company cars or heat pumps. There are also reports by topic, such as payback, battery check, heating report or base load. If your readings are not sufficient for a template, it is listed under “Something is still missing for these” with the reason. If only a device is missing, you choose it when creating the report.

You save your own templates in the designer. When shared as a file they contain only placeholders instead of your devices, and personal details are left out unless you explicitly include them.

<a name="baukasten"></a>
### Combine your own report

Under **Create report, From chapters** you build your own report from ready-made chapters.

1. Tap a ready-made mix, for example “Savings check”, or choose the chapters one by one.
2. Change the order with the arrows.
3. Choose the layout, separately for PDF and Excel. The preview shows the result straight away.
4. Enter a name and create it. The report is then in the menu.

| PDF | Excel |
|---|---|
| Chapter by chapter | One sheet per chapter |
| Continuous | Everything on one sheet |
| Short version | Numbers only |
| Landscape | |
| With cover letter | |

You can change every block in the designer afterwards. A report holds 60 blocks at most.

<a name="geraete"></a>
### Power guzzlers and sensor check

**Power guzzlers and standby** shows consumption, costs and continuous load for each device. Continuous load is what a device draws even in its quietest hours. It works best if your devices are listed in the energy dashboard under “Individual devices”.

**Sensor check** examines the sensors the app calculates with: missing days, jumps, standstill, values counting backwards and weak batteries. “Act” means that your reports may be wrong because of it.

<a name="mieter"></a>
### Split running costs between flats

1. Under **Settings, Basic data** enter all flats, including empty ones and your own. Add floor area, people and advance payment.
2. Under **Costs** enter the year’s allocable costs.
3. Start a **New analysis** for tenants and choose the allocation key.
4. When exporting, choose one file per flat. You then get a statement for each one.

The key in the tenancy agreement decides. Single items can be split differently, for example refuse by people. In Germany, heating and hot water are billed separately under the Heating Costs Ordinance. The app does not prorate tenants moving in or out during the year.

<a name="arbeitgeber"></a>
### Claiming charging costs from your employer

This chapter describes the German rules. For company cars you may also use privately, the employer can reimburse the electricity tax-free. The basis is the letter of the Federal Ministry of Finance dated 11 November 2025.

- **Separate meter:** the energy must be measured by a separate meter, for example in the wallbox or in the car.
- **Price:** either your tariff with a share of the base price, or the flat electricity rate, which is 34 cents per kWh in 2026.
- **Choice:** it applies to a whole calendar year and to all company cars.
- **Proof:** unaltered charging data, for example meter photos, a wallbox log or the car’s own records. A list you made yourself is not enough.

The **New analysis** for company car charging builds the report and the letter. Ask your employer first what they need.

## Settings

<a name="grunddaten"></a>
### Basic data

Enter sender, contacts and flats once. Letterhead, texts and allocation use them. A change applies to all reports immediately.

<a name="messgeraete"></a>
### Meters and sensors

The standard pages calculate with these sensors. On a PC you drag a device onto the right slot, on a phone you tap the slot. The consumption of the last 30 days is shown below as a check.

**Suggestions:** the app offers what your energy dashboard already knows. It finds further devices by name. Check the suggestions before you accept them.

Wherever you choose a device, “Probably a match” is at the top. Below it you see why: for example because it is in the energy dashboard or the name matches. The app also warns if a value only counts per day, is currently unavailable or already assigned.

The app deducts **garden water** from the waste water. This only applies if your supplier accepts the deduction meter.

<a name="preise"></a>
### Prices

- **Current prices** apply to all days without another price.
- **Price change in advance:** the new price applies automatically from its start date.
- **Earlier prices:** without them the app uses today’s price for old months too.
- **Instalment:** shows whether an additional payment is likely.
- **Solar system:** costs, subsidy, power and feed-in tariff, for the payback.
- **Heating:** prices for heating oil, pellets, district heating and a separate heat pump tariff.

If Home Assistant has matching helpers, the app uses them. Otherwise it stores the prices itself.

<a name="automatik"></a>
### Automatic reports

Every report can have its own schedule. Tap the clock at the top, on a phone tap the three dots first. This works in analyses as well as in your own reports.

<a href="../ha_entity_report/app/static/hilfe/bilder/en/automatik.webp"><img src="../ha_entity_report/app/static/hilfe/bilder/en/automatik.webp" alt="Report automation" width="640"></a>

- **How often:** daily, weekly, monthly, quarterly, half-yearly or yearly, with day and time
- **Which period:** for example the last full month, the current year or the last 12 months
- **Format:** PDF, Excel or both, and for utility bills also a separate file for each flat

Under **Reports, Report automation** you find all schedules with their next date. There you can change them, switch them off or create the report immediately. If the app misses a date because Home Assistant was off, it catches up. If you like, Home Assistant notifies you when a report is ready.

<a name="sprache"></a>
### Language

The app follows the language of Home Assistant. Under **Settings, Setup** you can fix it, and set the language of the reports separately. In the designer you can also choose the language for a single report, for example for an English-speaking tenant.

## Data and security

<a name="daten"></a>
### Where is the data?

| What | Where |
|---|---|
| Settings, basic data, costs, designs, schedules, details of home and distribution | in the app’s data folder |
| Finished reports | `/media/auswertungen` |
| Meter photos | `/media/auswertungen/Zaehlerfotos` |
| Readings | in the long-term statistics of Home Assistant |
| Consumption of individual meters in completed months | as a copy in the data folder, so long periods load quickly |

The app sends nothing to the internet on its own. There are exceptions only when you trigger them: an AI service for photo recognition, searching for an address and loading weather data in the solar yield calculator.

<a name="zugriff"></a>
### Who may do what?

The app can only be reached after signing in to Home Assistant and only by administrators. Other users see at most the reports you release for the dashboard. It has no access of its own from outside.

<a name="sicherung"></a>
### Back up and update

A Home Assistant backup includes the app’s data if you select it. Add the media folder too; reports and photos are stored there.

Under **Settings, Setup** you can also download everything you have created in the app as one file and restore it elsewhere. This is how you move to another installation. Photos and finished reports are not in the file, they are in the media folder. If both apps run for a while during the move, do not enter any meter readings in that time. The file contains personal details, do not share it.

Before an update, read the changelog and make a backup.

<a name="probleme"></a>
### If something goes wrong

| Problem | What helps |
|---|---|
| No readings | Check in the settings whether the right sensor is chosen. It needs long-term statistics. |
| A device is missing from the list | The sensor needs a state class in Home Assistant, otherwise there are no statistics. |
| A meter cannot be created | The MQTT integration has to be running. |
| Costs are zero | The unit price is missing. |
| No comparison with last year | There were no readings last year. |
| A page takes long to load the first time | Home Assistant adds up the readings first. After that it is quick, even after a restart. |
| Something is counted twice in the distribution | Drag the meter onto the one it sits behind. |
| An entity does not fit into any report | It has no long-term statistics. The app offers other values of the same device. |
| The letter shows sample addresses | Enter the sender under “Basic data” and choose the recipient in the letterhead. |
| Key figures of “My home” are missing | The MQTT integration has to be running. |
| “AC and heat pumps” is missing from the menu | Select the topic under “Settings, Setup” or add a unit under “My home”. |
| The COP seems too low or too high | Check that the power sensor measures only this unit and that air and water temperature are right. The yellow note on the unit tells you which details are imprecise. |
| A unit shows no COP | Outdoor temperature, power values or manufacturer data are missing. “Help with filling in” guides you. |
| Indoor climate shows no airing | A whole day has to pass after you chose the sensors. |

If that does not help, look at the app’s log.

## About this project

<a name="hinweise"></a>
### What you should know

- **Private hobby project:** There is no company behind it, no customer service and no promised updates.
- **Written by AI:** Most of the code, texts and translations were produced by an AI. The app is tested, but nobody independent has reviewed its security.
- **No warranty:** You use the app at your own risk, unless the law says otherwise. The calibrated meters and your supplier’s bill are what counts.
- **No advice:** Check every statement before you send it. Tax and tenancy law change. If in doubt, ask a tax adviser, the tax office or a tenants’ association.
- **Free of charge:** The app has no ads and reports nothing to the developer.

<a name="datenschutz"></a>
### Privacy

You run the app yourself. Measurements, reports and photos stay on your device. Only if you choose an AI service from Home Assistant for meter photos is the photo sent to that service. If you search for an address in the solar yield calculator, it goes to OpenStreetMap. If you load weather data there or in the promise check, Open-Meteo learns the location rounded to about one kilometre.

Reports and meter photos are stored in the media folder and may contain personal details. If you bill tenants, you are responsible for their data.

<a name="lizenzen"></a>
### Licences

HA Entity Report is free software under the GNU AGPL-3.0. You may use, change and share it. If you offer a changed version over a network, you must give its users the source code.

| Component | Used for | Licence |
|---|---|---|
| aiohttp | web server | Apache-2.0 and MIT |
| ReportLab | PDF reports | BSD-3-Clause |
| XlsxWriter | Excel reports | BSD-2-Clause |
| pypdfium2 with PDFium | page preview | BSD-3-Clause and Apache-2.0 |
| Weather data by Open-Meteo.com, addresses by OpenStreetMap | solar yield, promise check | CC BY 4.0 and ODbL |
| RapidOCR, ONNX Runtime | reading meters from photos | Apache-2.0 and MIT |
| Liberation Fonts | font in PDF reports | SIL OFL 1.1 |

Trademarks such as Home Assistant or Excel belong to their owners. There is no affiliation with them.
