import pandas as pd
import geopandas as gpd
from shapely.geometry import Point
import os

def assign_crashes_to_centerline(crash_csv, centerline_shp, output_csv, threshold_ft=100):
    print("Loading Centerline data...")
    centerline = gpd.read_file(centerline_shp)
    if centerline.crs is None:
        # Assuming NYC Centerline is usually in 2263 or 4326. 
        # The .prj file exists, so geopandas should pick it up.
        pass
    centerline = centerline.to_crs(epsg=2263)
    
    print("Loading Crash data...")
    # Use low_memory=False to avoid DtypeWarning
    crashes_df = pd.read_csv(crash_csv, low_memory=False)
    
    # Drop rows with missing lat/long
    initial_count = len(crashes_df)
    crashes_df = crashes_df.dropna(subset=['LATITUDE', 'LONGITUDE'])
    valid_coord_count = len(crashes_df)
    print(f"Dropped {initial_count - valid_coord_count} rows with missing coordinates.")

    # Convert to GeoDataFrame
    geometry = [Point(xy) for xy in zip(crashes_df['LONGITUDE'], crashes_df['LATITUDE'])]
    crashes_gdf = gpd.GeoDataFrame(crashes_df, geometry=geometry, crs="EPSG:4326")
    crashes_gdf = crashes_gdf.to_crs(epsg=2263)

    print(f"Performing nearest spatial join (threshold: {threshold_ft} ft)...")
    # sjoin_nearest requires geopandas >= 0.10.0
    # max_distance is in CRS units (feet for 2263)
    # distance_col will store the distance to the nearest segment
    matched = gpd.sjoin_nearest(
        crashes_gdf, 
        centerline, 
        max_distance=threshold_ft, 
        distance_col='dist_ft', 
        how='left'
    )

    # Calculate statistics
    total_valid = len(matched)
    unmatched = matched['index_right'].isna().sum()
    unmatched_pct = (unmatched / total_valid) * 100
    
    # dist_ft will be NaN for unmatched
    dist_stats = matched['dist_ft'].describe(percentiles=[.25, .5, .75, .9, .95])

    print("\nMatching Statistics:")
    print(f"Total crashes with valid coordinates: {total_valid}")
    print(f"Unmatched (beyond {threshold_ft} ft): {unmatched} ({unmatched_pct:.2f}%)")
    print("\nDistance distribution (ft) for matched records:")
    print(dist_stats)

    print(f"\nSaving results to {output_csv}...")
    # Drop the geometry column before saving to CSV if you want a pure CSV, 
    # but keeping it might be useful. The prompt asks for a CSV.
    # Also index_right is the index in centerline, which might be confusing.
    # Keep relevant columns from centerline. 
    # Usually centerline has 'PHYSICALID' or 'B7_SCID' or 'SegmentID'.
    # We'll keep all joined columns and let the user decide.
    matched_df = pd.DataFrame(matched.drop(columns='geometry'))
    matched_df.to_csv(output_csv, index=False)
    print("Done.")

if __name__ == "__main__":
    crash_input = r"D:\~Dev_related\25017_Peds_KSI_Opendata\2. Summarized Data\Motor_Vehicle_Collisions_-_Crashes_2019_2023_2024.csv"
    centerline_input = r"D:\~Dev_related\25017_Peds_KSI_Opendata\NYC_Centerline_20250522\geo_export_afeb978c-bd19-430e-9999-6417824a9aae.shp"
    output_mapped = r"D:\~Dev_related\25017_Peds_KSI_Opendata\2. Summarized Data\Motor_Vehicle_Collisions_-_Crashes_Mapped.csv"
    
    if os.path.exists(crash_input) and os.path.exists(centerline_input):
        assign_crashes_to_centerline(crash_input, centerline_input, output_mapped)
    else:
        print("Error: Input files not found. Check paths.")
