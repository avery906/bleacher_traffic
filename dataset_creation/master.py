import pandas as pd

# 2. Define a helper function to process any team's schedule CSV
def process_team_games(
    filename,
    date_col,
    date_format,
    home_col,
    home_val,
    home_score_col,
    away_score_col,
):
    df = pd.read_csv(filename)
    df["game_date_dt"] = pd.to_datetime(df[date_col], format=date_format)

    # Filter for home games where the Chicago team is playing at home
    home_games = df[df[home_col] == home_val].copy()

    # Determine game status and win condition
    home_games["game"] = True
    home_games["win"] = (
        home_games[home_score_col] > home_games[away_score_col]
    )

    # Return a lookup dictionary mapping date -> {game: True, win: True/False}
    return (
        home_games.drop_duplicates(subset=["game_date_dt"])
        .set_index("game_date_dt")[["game", "win"]]
        .to_dict(orient="index")
    )


# 3. Build lookup dictionaries for each team
teams_config = {
    "cubs": {
        "filename": "filtered_datasets/cubs_wrigley_home_games_2010_2026.csv",
        "date_col": "game_date",
        "date_format": "%Y-%m-%d",
        "home_col": "home_team_name",
        "home_val": "Chicago Cubs",
        "home_score": "home_score",
        "away_score": "away_score",
    },
    "whitesox": {
        "filename": "filtered_datasets/whitesox_home_games_2010_2026.csv",
        "date_col": "game_date",
        "date_format": "%Y-%m-%d",
        "home_col": "home_team_name",
        "home_val": "Chicago White Sox",
        "home_score": "home_score",
        "away_score": "away_score",
    },
    "bears": {
        "filename": "filtered_datasets/bears_home_games_2010_2026.csv",
        "date_col": "game_date",
        "date_format": "%m/%d/%Y",  # NFL data uses MM/DD/YYYY format
        "home_col": "home_team_abbr",
        "home_val": "CHI",
        "home_score": "home_score",
        "away_score": "visitor_score",  # NFL uses visitor_score instead of away_score
    },
    "blackhawks": {
        "filename": "filtered_datasets/blackhawks_home_games_2010_2026.csv",
        "date_col": "game_date",
        "date_format": "%Y-%m-%d",
        "home_col": "home_team_abbr",
        "home_val": "CHI",
        "home_score": "home_score",
        "away_score": "away_score",
    },
    "bulls": {
        "filename": "filtered_datasets/bulls_home_games_2010_2026.csv",
        "date_col": "game_date",
        "date_format": "%Y-%m-%d",
        "home_col": "home_team_abbreviation",
        "home_val": "CHI",
        "home_score": "home_pts",  # NBA uses home_pts/away_pts
        "away_score": "away_pts",
    },
}


################# L Stations #########################
print("Processing L Stations dataset...")
cta_df = pd.read_csv("cta/CTA_-_Ridership_-_'L'_Station_Entries_-_Daily_Totals_20261027.csv")
cta_df["date_dt"] = pd.to_datetime(cta_df["date"], format="%m/%d/%Y")

cta_filtered = cta_df[cta_df["date_dt"] >= "2010-01-01"].copy()
cta_filtered["day_of_week"] = cta_filtered["date_dt"].dt.day_name()

# Process and map each team's data onto the CTA dataframe
for team, cfg in teams_config.items():
    lookup = process_team_games(
        filename=cfg["filename"],
        date_col=cfg["date_col"],
        date_format=cfg["date_format"],
        home_col=cfg["home_col"],
        home_val=cfg["home_val"],
        home_score_col=cfg["home_score"],
        away_score_col=cfg["away_score"],
    )

    cta_filtered[f"{team}_game"] = cta_filtered["date_dt"].map(
        lambda d: lookup.get(d, {}).get("game", False)
    )
    cta_filtered[f"{team}_win"] = cta_filtered["date_dt"].map(
        lambda d: lookup.get(d, {}).get("win", False)
    )

# --- Verification Check ---
print("\n--- Summary of Unique Game Dates Found in 'L' Dataset (2010+) ---")
for team in teams_config.keys():
    unique_dates = cta_filtered[cta_filtered[f"{team}_game"]][
        "date_dt"
    ].nunique()
    print(f"{team.capitalize()}: {unique_dates} unique game dates matched")

# Sort by date and station_id, then clean up temp column and save
cta_filtered = cta_filtered.sort_values(by=["date_dt", "station_id"])
cta_filtered = cta_filtered.drop(columns=["date_dt"])
cta_filtered.to_csv("CTA_Ridership_All_Teams_2010_Onward.csv", index=False)

print("\nSuccessfully generated and sorted: 'CTA_Ridership_All_Teams_2010_Onward.csv'!\n")


################### Bus ###############################
print("Processing Bus Routes dataset...")
cta_file_path = "cta/CTA_-_Ridership_-_Bus_Routes_-_Daily_Totals_by_Route_20261027.csv"
cta_df = pd.read_csv(cta_file_path)

cta_df["date_dt"] = pd.to_datetime(cta_df["date"], format="%m/%d/%Y")

cta_filtered = cta_df[cta_df["date_dt"] >= "2010-01-01"].copy()
cta_filtered["day_of_week"] = cta_filtered["date_dt"].dt.day_name()

# Process and map each team's data onto the CTA bus dataframe
for team, cfg in teams_config.items():
    lookup = process_team_games(
        filename=cfg["filename"],
        date_col=cfg["date_col"],
        date_format=cfg["date_format"],
        home_col=cfg["home_col"],
        home_val=cfg["home_val"],
        home_score_col=cfg["home_score"],
        away_score_col=cfg["away_score"],
    )

    cta_filtered[f"{team}_game"] = cta_filtered["date_dt"].map(
        lambda d: lookup.get(d, {}).get("game", False)
    )
    cta_filtered[f"{team}_win"] = cta_filtered["date_dt"].map(
        lambda d: lookup.get(d, {}).get("win", False)
    )

# --- Verification Check ---
print("\n--- Summary of Unique Game Dates Found in Bus Dataset (2010+) ---")
for team in teams_config.keys():
    unique_dates = cta_filtered[cta_filtered[f"{team}_game"]][
        "date_dt"
    ].nunique()
    print(f"{team.capitalize()}: {unique_dates} unique game dates matched")

# Sort by date and route, then clean up temp column and save
cta_filtered = cta_filtered.sort_values(by=["date_dt", "route"])
cta_filtered = cta_filtered.drop(columns=["date_dt"])
output_filename = "CTA_Bus_Ridership_All_Teams_2010_Onward.csv"
cta_filtered.to_csv(output_filename, index=False)

print(f"\nSuccessfully generated and sorted: '{output_filename}'!")