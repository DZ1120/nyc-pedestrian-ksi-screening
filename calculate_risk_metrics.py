import pandas as pd
import geopandas as gpd
import numpy as np
import os

def calculate_risk_metrics(crash_csv, centerline_shp, output_csv):
    """
    Calculate risk metrics for street segments and generate Top 100 ranking.
    Metric: Pedestrian fatalities per 1,000 ft per year
    Years analyzed: 2019, 2023, 2024 (3 years total)
    """
    print("Loading crash data...")
    df = pd.read_csv(crash_csv, low_memory=False)
    
    print("Loading centerline data...")
    centerline = gpd.read_file(centerline_shp)
    centerline = centerline.to_crs(epsg=2263)  # NAD83 NY State Plane (ft)
    
    # Calculate segment lengths in feet
    centerline['Length_ft'] = centerline.geometry.length
    
    print("Aggregating crash metrics by segment...")
    # Fill NaN for unmatched segments
    df['index_right'] = df['index_right'].fillna(-1).astype(int)
    
    # Aggregate by segment
    segment_stats = df.groupby('index_right').agg(
        Total_Crashes=('COLLISION_ID', 'count'),
        Fatalities_K=('NUMBER OF PEDESTRIANS KILLED', 'sum'),
        Injuries_P=('NUMBER OF PEDESTRIANS INJURED', 'sum')
    ).reset_index()
    
    # Remove unmatched (-1)
    segment_stats = segment_stats[segment_stats['index_right'] != -1]
    
    # Join to centerline
    centerline = centerline.join(segment_stats.set_index('index_right'))
    centerline[['Total_Crashes', 'Fatalities_K', 'Injuries_P']] = centerline[['Total_Crashes', 'Fatalities_K', 'Injuries_P']].fillna(0)
    
    # Calculate risk metric
    years_analyzed = 3  # 2019, 2023, 2024
    centerline['Rate_per_1000ft_per_year'] = (centerline['Fatalities_K'] / centerline['Length_ft']) * 1000 / years_analyzed
    
    # Handle infinite/NaN values (segments with 0 length)
    centerline['Rate_per_1000ft_per_year'] = centerline['Rate_per_1000ft_per_year'].replace([np.inf, -np.inf], 0)
    
    # Calculate risk score percentile (0-100)
    centerline['Risk_Score_Percentile'] = centerline['Rate_per_1000ft_per_year'].rank(pct=True) * 100
    
    # Assign risk tiers
    def assign_tier(percentile):
        if percentile >= 95:
            return 'Top 5% (Priority)'
        elif percentile >= 80:
            return 'Top 5-20% (Secondary)'
        elif percentile >= 50:
            return 'Top 20-50%'
        else:
            return 'Below 50%'
    
    centerline['Risk_Tier'] = centerline['Risk_Score_Percentile'].apply(assign_tier)
    
    # Filter to segments with at least one fatality for ranking
    ranked = centerline[centerline['Fatalities_K'] > 0].copy()
    ranked = ranked.sort_values('Rate_per_1000ft_per_year', ascending=False)
    
    # Add rank
    ranked['Rank'] = range(1, len(ranked) + 1)
    
    # Select top 100
    top100 = ranked.head(100)
    
    # Prepare export columns
    export_cols = ['Rank', 'Risk_Tier', 'Fatalities_K', 'Length_ft', 
                   'Rate_per_1000ft_per_year', 'Risk_Score_Percentile', 'Total_Crashes']
    
    top100_export = top100[export_cols].copy()
    top100_export.columns = ['Rank', 'Risk_Tier', 'Fatalities_K', 'Length_ft', 
                             'Rate_per_1000ft_per_year', 'Risk_Score_Percentile', 'Matched_Crashes']
    
    print(f"Saving Top 100 to {output_csv}...")
    top100_export.to_csv(output_csv, index=False)
    
    print("\nTop 10 Preview:")
    print(top100_export.head(10).to_string(index=False))
    
    print(f"\nRisk Tier Distribution:")
    print(centerline['Risk_Tier'].value_counts())
    
    # Save full centerline with metrics for map generation
    centerline_output = output_csv.replace('Top100_Priority_Segments.csv', 'Centerline_with_Risk_Metrics.gpkg')
    print(f"\nSaving full centerline with metrics to {centerline_output}...")
    centerline.to_file(centerline_output, driver='GPKG')
    
    print("Done.")
    
    # Return QA stats
    total_crashes = len(df)
    matched_crashes = len(df[df['index_right'] != -1])
    unmatched_crashes = total_crashes - matched_crashes
    
    qa_stats = {
        'total_crashes': total_crashes,
        'matched_crashes': matched_crashes,
        'matched_pct': (matched_crashes / total_crashes) * 100,
        'unmatched_pct': (unmatched_crashes / total_crashes) * 100
    }
    
    return qa_stats

if __name__ == "__main__":
    crash_csv = r"D:\~Dev_related\25017_Peds_KSI_Opendata\2. Summarized Data\Motor_Vehicle_Collisions_-_Crashes_Mapped.csv"
    centerline_shp = r"D:\~Dev_related\25017_Peds_KSI_Opendata\NYC_Centerline_20250522\geo_export_afeb978c-bd19-430e-9999-6417824a9aae.shp"
    output_csv = r"D:\~Dev_related\25017_Peds_KSI_Opendata\2. Summarized Data\Top100_Priority_Segments.csv"
    
    if os.path.exists(crash_csv) and os.path.exists(centerline_shp):
        qa_stats = calculate_risk_metrics(crash_csv, centerline_shp, output_csv)
        print(f"\n=== QA Statistics ===")
        print(f"Total crashes: {qa_stats['total_crashes']}")
        print(f"Matched: {qa_stats['matched_crashes']} ({qa_stats['matched_pct']:.2f}%)")
        print(f"Unmatched: {qa_stats['total_crashes'] - qa_stats['matched_crashes']} ({qa_stats['unmatched_pct']:.2f}%)")
    else:
        print("Error: Input files not found.")
