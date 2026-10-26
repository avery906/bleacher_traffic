# Bleacher Traffic: Quantifying Public Transit Surges Across Chicago’s Major Sports Franchises

## Project Overview

This project investigates how Chicago Transit Authority (CTA) ridership changes on home-game days for Chicago’s five major sports franchises:

- Chicago Bulls (NBA)
- Chicago Bears (NFL)
- Chicago White Sox (MLB)
- Chicago Cubs (MLB)
- Chicago Blackhawks (NHL)

We will compare daily station entries and bus-route ridership on home-game days with ridership on comparable non-game days. Our goals are to estimate the magnitude and consistency of game-day ridership changes, identify stations and routes with the largest increases, and investigate whether ridership changes differ across teams and are concentrated near their venues.

Because daily ridership is influenced by factors beyond sporting events, we will interpret our findings as associations rather than definitive evidence of causation.

## Research Questions

1. How does CTA ridership differ on home-game days compared with comparable non-game days?
2. Which stations and bus routes experience the largest absolute and relative increases?
3. How consistent are ridership increases across games for each team and location?
4. How do ridership patterns differ across the five franchises?
5. Are ridership increases concentrated at stations near team venues, or do they extend to other parts of the transit system?

## Data Sources

### CTA Ridership

Daily station-entry and bus-route ridership data will be collected from the Chicago Data Portal.

### Game Schedules

| Teams | Planned source |
|---|---|
| Bulls and Blackhawks | SportsDataverse |
| Bears | nflverse |
| Cubs and White Sox | Retrosheet |

The exact analysis period will be determined after inspecting data availability and quality. We aim to analyze approximately five years of data, subject to coverage and comparability.

### Additional Data

Where feasible, we may collect information about:

- Holidays and calendar characteristics
- Weather conditions
- Transit service disruptions and station closures
- Concerts, festivals, and other major venue events
- Game start times and attendance
- Station and venue coordinates, and bus-route information

These sources will help us investigate potential confounding factors and interpret observed ridership changes.

## Analysis Plan

### 1. Defining a Ridership Surge

A **ridership surge** is an increase in observed daily ridership relative to expected ridership on comparable non-game days. We will not define a surge using a fixed rider-count threshold before inspecting the data.

We will use three primary metrics.

#### Absolute Ridership Change

`Absolute change = Game-day ridership − Baseline ridership`

Measures the additional number of station entries or route riders relative to the baseline.

#### Percentage Ridership Change

`Percentage change = (Absolute change / Baseline ridership) × 100`

Measures the increase relative to typical ridership, allowing comparisons between locations of different sizes. Percentage changes must be interpreted cautiously when baseline ridership is low or zero.

#### Standardized Ridership Change

`Standardized change = (Game-day ridership − Baseline mean) / Baseline standard deviation`

Measures how unusual the observed ridership is relative to normal variation on comparable non-game days. This metric will be used only when sufficient baseline observations are available and the baseline variability makes the calculation meaningful.

We will also measure **consistency**, defined as the proportion of eligible game dates on which ridership exceeds its matched baseline.

These metrics are complementary. Absolute changes identify locations with large increases in rider counts, percentage changes identify proportional increases, standardized changes describe unusual observations, and consistency indicates whether patterns recur across games.

Final surge classifications, minimum sample-size requirements, and any thresholds will be established after data inspection and documented before interpreting team-specific results.

### 2. Baseline Comparisons

Our primary baseline will use non-game dates that fall on the **same weekday within the same month and year** as each home-game date.

For each station or route, we will:

1. Identify eligible home-game dates.
2. Identify comparable non-game dates.
3. Calculate baseline mean and median ridership.
4. Calculate absolute and percentage changes for each game date.
5. Calculate standardized changes where appropriate.
6. Summarize the distribution and consistency of changes across games.

We will record the number of eligible comparison dates and games contributing to each estimate. Results with insufficient baseline observations will be flagged rather than treated as reliable estimates.

Where feasible, we will perform sensitivity analyses using broader comparison sets or alternative exclusion rules to determine whether our findings depend on the baseline definition.

### 3. Comparing Teams and Locations

We will investigate four main comparisons:

**Team-level differences**
- Typical absolute ridership changes
- Typical percentage changes
- Consistency of positive changes across games
- Number and distribution of stations and routes experiencing increases

**Station and route rankings**
- Locations with the largest typical absolute increases
- Locations with the largest relative increases
- Locations with the most consistent positive changes

**Geographic patterns**
- Changes at stations near venues compared with more distant stations
- Spatial clusters of elevated ridership changes
- Differences between venue areas and the broader transit network

**Sensitivity to confounding factors**
- Whether results change after excluding overlapping games or major service disruptions
- Whether findings are robust to alternative baseline definitions
- Whether a small number of unusual game dates dominate the results

Team comparisons will account for differences in venue, season, schedule, and typical ridership levels. Rankings will include observation counts where practical, and a large increase on a single date will not automatically be considered a consistent pattern.

## Potential Confounding Factors

| Factor | Potential effect | Planned handling |
|---|---|---|
| Weekday vs. weekend | Different commuting and leisure travel patterns | Match by weekday; examine weekends separately where feasible |
| Seasonality | Ridership varies throughout the year | Compare within the same month and year |
| Holidays | Unusual travel patterns | Flag holidays; exclude or analyze separately where appropriate |
| Weather | Conditions can affect transit use and event attendance | Collect weather data if feasible; document limitations otherwise |
| Overlapping games | Multiple games may contribute to the same day's ridership | Flag dates with multiple games and analyze separately or exclude where appropriate |
| Other venue events | Concerts and festivals may increase ridership | Identify known events and conduct sensitivity checks where feasible |
| Service disruptions | Closures and suspensions may change ridership | Flag affected dates and locations; exclude severely disrupted observations when justified |
| Station changes | Renamings, openings, or closures may affect comparability | Standardize identifiers and document changes |
| Game characteristics | Timing and attendance may affect travel demand | Record start times and attendance where available |

The Bulls and Blackhawks share the United Center, making overlapping events and venue-specific effects particularly important. Daily data may not allow us to separate the effects of simultaneous games or other events at the same venue.

We will distinguish between factors that can be addressed through matching, factors that can be investigated through sensitivity analyses, and factors that remain limitations because suitable data are unavailable.

## Initial Visualizations

We plan to develop the following visualizations.

### 1. Ridership Changes by Team

Bar charts comparing typical absolute and percentage changes across the five franchises.

**Purpose:** Compare the magnitude of observed ridership changes across teams.

### 2. Highest-Increase Stations and Routes

Ranked horizontal bar charts showing locations with the largest typical absolute and relative increases.

**Purpose:** Identify locations where game-day ridership changes are most pronounced.

### 3. Distribution of Game-Day Changes

Box plots showing the distribution of ridership changes across games, teams, or location categories.

**Purpose:** Distinguish consistent patterns from results driven by a few unusually large observations.

### 4. Absolute vs. Relative Change

A scatter plot comparing absolute and percentage ridership changes for stations or routes.

**Purpose:** Identify locations with large increases in rider counts, large proportional increases, or both.

### 5. Geographic Distribution of Station Changes

A map showing station-level ridership changes relative to venue locations.

**Purpose:** Investigate whether increases are concentrated near venues or extend across the transit network.

Where feasible, plots will include uncertainty intervals, observation counts, or other context necessary to interpret the results. Absolute and relative changes will be shown separately because they measure different things.

## Data Validation and Cleaning

Before conducting the main analysis, we will:

- Verify date coverage and consistency across datasets.
- Standardize dates, time zones, team names, game statuses, and venue identifiers.
- Confirm that scheduled games were actually played and identify postponed or cancelled games.
- Identify duplicate records and investigate missing values.
- Determine whether missing observations represent unavailable data, service closures, or actual zero ridership.
- Reconcile station and route identifiers across years.
- Document station openings, closures, renamings, and relevant service changes.
- Confirm the aggregation level and meaning of each ridership field.
- Count eligible games and baseline dates after applying matching and exclusion rules.

We will maintain the raw datasets separately from cleaned datasets and document cleaning decisions so that the analysis can be reproduced.

## Limitations

Several limitations may affect the interpretation of our findings.

- **Daily aggregation:** Daily ridership totals cannot isolate the hours immediately before or after a game.
- **Route-level bus data:** Route totals include riders traveling across different parts of a route and cannot identify which stops experienced increased boarding activity.
- **Confounding events:** Other games, concerts, festivals, and unrelated events may affect ridership.
- **Unobserved conditions:** Weather, attendance, service disruptions, and other factors may not be fully captured.
- **Baseline availability:** Some games may have too few comparable non-game dates to support reliable estimates.
- **Cross-team comparability:** Teams differ in venue, season, schedule, and typical audience size.
- **Multiple comparisons:** Examining many stations and routes increases the likelihood of observing unusually large changes by chance.

We will report these limitations alongside the findings and avoid interpreting descriptive comparisons as proof that games caused observed changes.

## Reproducibility

The repository will contain the code and documentation needed to reproduce data preparation, analysis, and visualizations.

Planned components include:

- Data collection and source documentation
- Data-cleaning and standardization scripts
- Processed game schedules and ridership datasets, where sharing is permitted
- Analysis scripts and visualization code
- Documentation of baseline definitions, exclusions, and metric calculations
- A final report describing methods, findings, limitations, and future research directions

Raw data will be stored separately from derived datasets. Data will only be committed or shared where permitted by the source's terms and applicable licensing requirements.

## Project Timeline

| Dates | Milestone |
|---|---|
| Oct. 22–28 | Finalize the analysis period; inspect data; establish the shared repository |
| Oct. 29–Nov. 5 | Clean and standardize datasets; map venues to nearby stations and routes; merge schedules and ridership |
| Nov. 6–14 | Finalize metrics and baselines; conduct comparisons; investigate anomalies |
| Nov. 15–21 | Finalize visualizations; interpret results; draft the report and presentation |
| By Nov. 24 | Complete the analysis, rehearse the presentation, and submit slides |
| By Dec. 1 | Complete final revisions and submit the report with repository and reproduction instructions |

## Expected Outcomes

We aim to identify CTA stations and bus routes with the largest and most consistent ridership increases on home-game days, compare patterns across Chicago's five major sports franchises, and investigate how these patterns relate to venue proximity and other contextual factors.

The final deliverables will include a written report, supporting visualizations, and a documented repository containing the code and instructions needed to reproduce the analysis.
