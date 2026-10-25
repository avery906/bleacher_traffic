import pandas as pd

# 1. Load the NFL NGS dataset saved earlier
input_filename = "nfl_ngs_schedules_2010_2026.csv"
print(f"Loading data from {input_filename}...")
df = pd.read_csv(input_filename)

# 2. Filter for games where Chicago Bears are the home team (home_team_abbr == 'CHI')
bears_home_df = df[df['home_team_abbr'] == 'CHI'].copy()

# 3. Define the exact columns you want to keep for the NFL dataset
desired_columns = [
    'season',
    'season_type',
    'week',
    'game_date',
    'home_team_abbr',
    'visitor_team_abbr',
    'home_display_name',
    'visitor_display_name',
    'home_score',
    'visitor_score'
]

# Keep only the columns that actually exist in the dataframe
valid_columns = [col for col in desired_columns if col in bears_home_df.columns]
filtered_df = bears_home_df[valid_columns].copy()

# 4. Convert game_date to datetime to guarantee precise chronological sorting
filtered_df['game_date_dt'] = pd.to_datetime(filtered_df['game_date'])

# Sort chronologically by the datetime column, then drop the temporary sorting helper
filtered_df = filtered_df.sort_values(by='game_date_dt', ascending=True)
filtered_df = filtered_df.drop(columns=['game_date_dt'])

# 5. Save the filtered and sorted data to a new CSV file
output_filename = "bears_home_games_2010_2026.csv"
filtered_df.to_csv(output_filename, index=False)

print(f"\nFiltered down to {len(filtered_df)} Bears home games, strictly sorted by date!")
print(f"Saved successfully to '{output_filename}'")

# Optional: Print the first few rows to verify the sorting and structure
print("\nPreview of sorted and filtered data:")
print(filtered_df.head())