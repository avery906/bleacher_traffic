import os
os.environ["POLARS_UNKNOWN_EXTENSION_TYPE_BEHAVIOR"] = "load_as_storage"

from sportsdataverse.nhl import load_nhl_schedules
import pandas as pd

print("Loading NHL schedules for seasons 2010 to 2026...")
polars_df = load_nhl_schedules(seasons=list(range(2010, 2027)))

nhl_schedules_df = polars_df.to_pandas()

output_filename = "nhl_schedules_2010_2026.csv"
nhl_schedules_df.to_csv(output_filename, index=False)

print(f"\nData successfully saved to '{output_filename}'! Shape: {nhl_schedules_df.shape}")