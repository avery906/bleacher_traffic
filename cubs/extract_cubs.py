import pandas as pd

# 1. Load the MLB dataset saved earlier
input_filename = "mlb_schedules_2010_2026.csv"
print(f"Loading data from {input_filename}...")
df = pd.read_csv(input_filename)

# 2. Filter for Cubs home games where the venue is Wrigley Field
cubs_home_df = df[
    (df['home_team_name'] == 'Chicago Cubs') & 
    (df['venue_name'].str.contains('Wrigley', case=False, na=False))
].copy()

# 3. Define the exact columns you want to keep
desired_columns = [
    'game_pk',
    'game_date',
    'game_datetime',
    'season',
    'game_type',
    'detailed_state',
    'home_team_name',
    'away_team_name',
    'home_score',
    'away_score',
    'venue_name',
    'series_description'
]

valid_columns = [col for col in desired_columns if col in cubs_home_df.columns]
filtered_df = cubs_home_df[valid_columns].copy()

# 4. Convert game_date to datetime to guarantee precise chronological sorting
filtered_df['game_date_dt'] = pd.to_datetime(filtered_df['game_date'])
filtered_df = filtered_df.sort_values(by='game_date_dt', ascending=True)
filtered_df = filtered_df.drop(columns=['game_date_dt'])

# 5. Save the filtered and sorted data to a new CSV file
output_filename = "cubs_wrigley_home_games_2010_2026.csv"
filtered_df.to_csv(output_filename, index=False)

print(f"\nFiltered down to {len(filtered_df)} Cubs home games at Wrigley Field, strictly sorted by date!")
print(f"Saved successfully to '{output_filename}'")

# Optional: Print the first few rows to verify
print("\nPreview of sorted and filtered data:")
print(filtered_df.head())