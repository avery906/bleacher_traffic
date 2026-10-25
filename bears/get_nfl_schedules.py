import pandas as pd

print("Loading NFL NGS schedules for seasons 2010 to 2026...")

dfs = []
base_url = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/nfl_ngs_schedules/ngs_schedule_{}.parquet"

# Loop through seasons 2010 through 2026
for season in range(2010, 2027):
    url = base_url.format(season)
    try:
        print(f"Fetching season {season}...")
        df_season = pd.read_parquet(url)
        dfs.append(df_season)
    except Exception as e:
        print(f"Could not load season {season}: {e}")

# Concatenate all seasons into a single DataFrame
if dfs:
    nfl_ngs_df = pd.concat(dfs, ignore_index=True)
    
    # Save to CSV
    output_filename = "nfl_ngs_schedules_2010_2026.csv"
    nfl_ngs_df.to_csv(output_filename, index=False)
    
    print(f"\nData successfully saved to '{output_filename}'! Shape: {nfl_ngs_df.shape}")
else:
    print("No data was loaded.")