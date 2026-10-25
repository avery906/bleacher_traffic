import os
os.environ["POLARS_UNKNOWN_EXTENSION_TYPE_BEHAVIOR"] = "load_as_storage"

from sportsdataverse.nba import load_nba_stats_schedules
import pandas as pd

# Note: hoopR / sportsdataverse-py takes the STARTING year of the season argument
polars_df = load_nba_stats_schedules(seasons=list(range(2010, 2027)))

nhl_schedules_df = polars_df.to_pandas()

output_filename = "nba_schedules_2010_2026.csv"
nhl_schedules_df.to_csv(output_filename, index=False)

print(f"\nData successfully saved to '{output_filename}'! Shape: {nhl_schedules_df.shape}")