import pandas as pd

input_filename = "nba_schedules_2010_2026.csv"
print(f"Loading data from {input_filename}...")
df = pd.read_csv(input_filename)

bulls_home_df = df[df['home_team_abbreviation'] == 'CHI'].copy()

desired_columns = [
    'season_type',
    'game_date',
    'home_team_abbreviation',
    'away_team_abbreviation',
    'home_team_name',
    'away_team_name',
    'home_pts',
    'away_pts'
]

valid_columns = [col for col in desired_columns if col in bulls_home_df.columns]
filtered_df = bulls_home_df[valid_columns]

filtered_df = filtered_df.sort_values(by=['game_date'], ascending=True)

output_filename = "bulls_home_games_2010_2026.csv"
filtered_df.to_csv(output_filename, index=False)

print(f"\nFiltered down to {len(filtered_df)} Bulls home games, sorted by date!")
print(f"Saved successfully to '{output_filename}'")

# Optional: Print the first few rows to verify the sorting and structure
print("\nPreview of sorted and filtered data:")
print(filtered_df.head())