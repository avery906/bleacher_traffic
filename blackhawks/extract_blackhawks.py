import pandas as pd

# 1. Load the dataset you saved earlier
input_filename = "nhl_schedules_2010_2026.csv"
print(f"Loading data from {input_filename}...")
df = pd.read_csv(input_filename)

# 2. Filter for games where Chicago Blackhawks are the home team
blackhawks_home_df = df[df['home_team_abbr'] == 'CHI'].copy()

# 3. Define the exact columns you want to keep
desired_columns = [
    'game_type',
    'game_date',
    'game_time',
    'home_team_abbr',
    'away_team_abbr',
    'home_team_name',
    'away_team_name',
    'home_score',
    'away_score'
]

# Keep only the columns that exist in the dataframe
valid_columns = [col for col in desired_columns if col in blackhawks_home_df.columns]
filtered_df = blackhawks_home_df[valid_columns]

# 4. Sort chronologically by game_date (and game_time as a secondary sort if needed)
filtered_df = filtered_df.sort_values(by=['game_date', 'game_time'], ascending=True)

# 5. Save the filtered and sorted data to a new CSV file
output_filename = "blackhawks_home_games_2010_2026.csv"
filtered_df.to_csv(output_filename, index=False)

print(f"\nFiltered down to {len(filtered_df)} home games, sorted by date!")
print(f"Saved successfully to '{output_filename}'")

# Optional: Print the first few rows to verify the sorting
print("\nPreview of sorted and filtered data:")
print(filtered_df.head())