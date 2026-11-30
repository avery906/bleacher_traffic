# Bleacher Traffic

**Authors:** Avery Stubbings, Breanna Slessman, Dwight Britton

## Research Question & Objective

How do home games for Chicago’s five major professional sports franchises relate to public transit ridership across the Chicago Transit Authority (CTA) network?

This project examines five franchises:
* **Chicago Bulls** (NBA)
* **Chicago Bears** (NFL)
* **Chicago Cubs** (MLB)
* **Chicago White Sox** (MLB)
* **Chicago Blackhawks** (NHL)

### Objectives
* Compare CTA rail station and bus route ridership on home-game days against comparable non-game days.
* Measure ridership differences using absolute changes, percentage changes, and consistency across games.
* Identify geographic patterns in ridership changes, particularly around sports venues compared with the broader transit network.

To explore these patterns, the project includes two interactive Streamlit applications that let users filter by team, year, month, and day of the week, compare game-day ridership against non-game baselines, and visualize ridership changes across Chicago's transit network.

## Repository Structure

```text
bleacher_traffic/
│
├── analysis/             # Ridership analysis and comparisons
│
├── app/                  # Streamlit applications
│   ├── app.py            # CTA rail station explorer
│   └── app_bus.py        # CTA bus route explorer
│
├── dataset_creation/     # Data collection and processing scripts
│
├── CTA_BusRoutes.kmz
├── CTA_RailLines.kmz
├── CTA_RailStations.kmz
│
├── CTA_Bus_Ridership_All_Teams_2010_Onward.csv
├── CTA_Ridership_All_Teams_2010_Onward.csv
│
└── README.md
```

## Running the Applications

The applications require Python and Streamlit. From the repository's root directory, navigate to the `app` folder:

```bash
cd app
```

Run the CTA rail station explorer:

```bash
streamlit run app.py
```

Run the CTA bus route explorer:

```bash
streamlit run app_bus.py
```

Each application opens in your web browser and provides interactive filters, ridership comparisons, maps, and data tables.