import pandas as pd
import os

def filter_crashes(input_file, output_file, years):
    print(f"Reading {input_file} and filtering for years: {years}")
    
    # Use chunking to handle large file
    chunk_size = 100000
    first_chunk = True
    
    # Read CRASH DATE and COLLISION_ID (as a proxy to count correctly) to filter
    # But we need all columns for the output
    
    count = 0
    for chunk in pd.read_csv(input_file, chunksize=chunk_size, low_memory=False):
        # Convert CRASH DATE to datetime
        chunk['CRASH DATE'] = pd.to_datetime(chunk['CRASH DATE'])
        
        # Filter by year
        filtered_chunk = chunk[chunk['CRASH DATE'].dt.year.isin(years)]
        
        # Convert back to string format if needed (optional, pandas usually preserves)
        # However, it's better to keep it as it was in the original CSV
        # We can re-read the dates or just format them back to MM/DD/YYYY
        filtered_chunk.loc[:, 'CRASH DATE'] = filtered_chunk['CRASH DATE'].dt.strftime('%m/%d/%Y')
        
        # Write to CSV
        if first_chunk:
            filtered_chunk.to_csv(output_file, index=False, mode='w')
            first_chunk = False
        else:
            filtered_chunk.to_csv(output_file, index=False, mode='a', header=False)
        
        count += len(filtered_chunk)
        print(f"Processed chunk, total filtered rows so far: {count}")

    print(f"Filtering complete. Saved {count} rows to {output_file}")

if __name__ == "__main__":
    input_csv = r"D:\~Dev_related\25017_Peds_KSI_Opendata\Motor_Vehicle_Collisions_-_Crashes_20251212.csv"
    output_csv = r"D:\~Dev_related\25017_Peds_KSI_Opendata\Motor_Vehicle_Collisions_-_Crashes_2019_2023_2024.csv"
    target_years = [2019, 2023, 2024]
    
    if os.path.exists(input_csv):
        filter_crashes(input_csv, output_csv, target_years)
    else:
        print(f"Error: Input file {input_csv} not found.")
