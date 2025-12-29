import pandas as pd
import geopandas as gpd
import folium
from folium import IFrame
import branca.colormap as cm
import os

def create_professional_map_v2(centerline_gpkg, top100_csv, output_html, qa_stats):
    """
    Create a professional risk screening map with UX best practices - Version 2.
    
    Key improvements:
    - 3 clear entry points (year explanation, metric definition, disclaimer)
    - Priority-based layers with proper styling
    - Professional 6-field tooltips
    - QA metrics panel with actual statistics
    - Top 100 ranking table with CSV download
    - Reproducibility links
    """
    print("Loading centerline with risk metrics...")
    centerline = gpd.read_file(centerline_gpkg)
    centerline = centerline.to_crs(epsg=4326)  # WGS84 for web mapping
    
    # Select only necessary columns and ensure proper data types
    essential_cols = ['geometry', 'Risk_Tier', 'Fatalities_K', 'Length_ft', 
                      'Rate_per_1000ft_per_year', 'Risk_Score_Percentile', 'Total_Crashes']
    
    # Keep only essential columns that exist
    available_cols = [col for col in essential_cols if col in centerline.columns]
    centerline = centerline[available_cols].copy()
    
    # Fill NaN values
    for col in ['Fatalities_K', 'Length_ft', 'Rate_per_1000ft_per_year', 
                'Risk_Score_Percentile', 'Total_Crashes']:
        if col in centerline.columns:
            centerline[col] = centerline[col].fillna(0)
    
    if 'Risk_Tier' in centerline.columns:
        centerline['Risk_Tier'] = centerline['Risk_Tier'].fillna('Below 50%')
    
    print("Loading Top 100 ranking...")
    top100 = pd.read_csv(top100_csv)
    
    # Filter by risk tier for performance
    top5 = centerline[centerline['Risk_Tier'] == 'Top 5% (Priority)'].copy()
    top20 = centerline[centerline['Risk_Tier'] == 'Top 5-20% (Secondary)'].copy()
    
    # For context layer, only show segments with crashes to reduce file size
    context = centerline[
        (centerline['Risk_Tier'].isin(['Top 20-50%', 'Below 50%'])) & 
        (centerline['Total_Crashes'] > 0)
    ].copy()
    
    print(f"Top 5%: {len(top5)} segments")
    print(f"Top 5-20%: {len(top20)} segments")
    print(f"Context (with crashes): {len(context)} segments")
    
    # Initialize map
    m = folium.Map(
        location=[40.7128, -74.0060],
        zoom_start=11,
        tiles='cartodbpositron',
        control_scale=True
    )
    
    # === ENTRY POINT 1: YEAR EXPLANATION CARD ===
    year_card_html = """
    <div style="position: fixed; 
                top: 10px; left: 60px; width: 320px; 
                background-color: white; border: 2px solid #3498db; z-index:9999; 
                font-size:12px; padding: 12px; border-radius: 8px; 
                box-shadow: 3px 3px 10px rgba(0,0,0,0.2);">
        <h4 style="margin-top:0; margin-bottom:8px; color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 5px;">
            📅 Analysis Years
        </h4>
        <p style="margin:4px 0; line-height: 1.5;">
            <b>Analysis years:</b> 2019, 2023–2024
        </p>
        <p style="margin:4px 0; line-height: 1.5; color: #e74c3c;">
            <b>Excluded:</b> 2020–2022 (COVID travel distortion)
        </p>
    </div>
    """
    m.get_root().html.add_child(folium.Element(year_card_html))
    
    # === ENTRY POINT 2: METRIC DEFINITION CARD ===
    metric_card_html = """
    <div style="position: fixed; 
                top: 130px; left: 60px; width: 320px; 
                background-color: white; border: 2px solid #27ae60; z-index:9999; 
                font-size:12px; padding: 12px; border-radius: 8px; 
                box-shadow: 3px 3px 10px rgba(0,0,0,0.2);">
        <h4 style="margin-top:0; margin-bottom:8px; color: #2c3e50; border-bottom: 2px solid #27ae60; padding-bottom: 5px;">
            📊 Screening Metric
        </h4>
        <p style="margin:4px 0; line-height: 1.5;">
            <b>Metric:</b> Pedestrian fatalities per 1,000 ft per year (screening metric)
        </p>
    </div>
    """
    m.get_root().html.add_child(folium.Element(metric_card_html))
    
    # === ENTRY POINT 3: DISCLAIMER CARD ===
    disclaimer_card_html = """
    <div style="position: fixed; 
                top: 230px; left: 60px; width: 320px; 
                background-color: #fff3cd; border: 2px solid #f39c12; z-index:9999; 
                font-size:12px; padding: 12px; border-radius: 8px; 
                box-shadow: 3px 3px 10px rgba(0,0,0,0.2);">
        <h4 style="margin-top:0; margin-bottom:8px; color: #856404; border-bottom: 2px solid #f39c12; padding-bottom: 5px;">
            ⚠️ Important Notice
        </h4>
        <p style="margin:4px 0; line-height: 1.5; color: #856404;">
            <i><b>For prioritization only;</b> not for site-specific engineering design.</i>
        </p>
    </div>
    """
    m.get_root().html.add_child(folium.Element(disclaimer_card_html))
    
    # === QA METRICS PANEL ===
    qa_html = f"""
    <div style="position: fixed; 
                bottom: 20px; left: 60px; width: 320px; 
                background-color: white; border: 2px solid #9b59b6; z-index:9999; 
                font-size:11px; padding: 12px; border-radius: 8px; 
                box-shadow: 3px 3px 10px rgba(0,0,0,0.2);">
        <h4 style="margin-top:0; margin-bottom:8px; color: #2c3e50; border-bottom: 2px solid #9b59b6; padding-bottom: 5px;">
            🔍 QA Metrics
        </h4>
        <p style="margin:3px 0; line-height: 1.6;"><b>Total K crashes used:</b> {qa_stats['total_crashes']:,}</p>
        <p style="margin:3px 0; line-height: 1.6;"><b>Matched within 100 ft:</b> {qa_stats['matched_crashes']:,} ({qa_stats['matched_pct']:.2f}%)</p>
        <p style="margin:3px 0; line-height: 1.6;"><b>Unmatched:</b> {qa_stats['total_crashes'] - qa_stats['matched_crashes']:,} ({qa_stats['unmatched_pct']:.2f}%)</p>
    </div>
    """
    m.get_root().html.add_child(folium.Element(qa_html))
    
    # === REPRODUCIBILITY LINKS (in header) ===
    repro_links_html = """
    <div style="position: fixed; 
                top: 10px; right: 360px; width: 280px; 
                background-color: #ecf0f1; border: 2px solid #34495e; z-index:9999; 
                font-size:11px; padding: 10px; border-radius: 8px; 
                box-shadow: 3px 3px 10px rgba(0,0,0,0.2);">
        <h4 style="margin-top:0; margin-bottom:8px; color: #2c3e50;">🔗 Reproducibility</h4>
        <p style="margin:4px 0;">
            <a href="https://github.com/yourusername/nyc-ped-safety" target="_blank" style="color: #3498db; text-decoration: none;">
                📂 View Code / Method (GitHub)
            </a>
        </p>
        <p style="margin:4px 0;">
            <a href="https://data.cityofnewyork.us/Public-Safety/Motor-Vehicle-Collisions-Crashes/h9gi-nx95" target="_blank" style="color: #3498db; text-decoration: none;">
                📊 NYC Open Data - Crashes
            </a>
        </p>
        <p style="margin:4px 0;">
            <a href="https://data.cityofnewyork.us/City-Government/NYC-Street-Centerline-CSCL-/exjm-f27b" target="_blank" style="color: #3498db; text-decoration: none;">
                🗺️ NYC Centerline
            </a>
        </p>
    </div>
    """
    m.get_root().html.add_child(folium.Element(repro_links_html))
    
    # === TOP 100 RANKING TABLE ===
    table_rows = ""
    for idx, row in top100.head(50).iterrows():
        table_rows += f"""
        <tr style="border-bottom: 1px solid #ddd;">
            <td style="padding:4px; text-align: center;">{int(row['Rank'])}</td>
            <td style="padding:4px; text-align: center;">{row['Fatalities_K']:.0f}</td>
            <td style="padding:4px; text-align: center;">{row['Length_ft']:.0f}</td>
            <td style="padding:4px; text-align: center;">{row['Rate_per_1000ft_per_year']:.2f}</td>
        </tr>
        """
    
    table_html = f"""
    <div style="position: fixed; 
                top: 100px; right: 20px; width: 320px; height: 500px; 
                background-color: white; border: 2px solid #e74c3c; z-index:9999; 
                font-size:11px; padding: 12px; border-radius: 8px; 
                box-shadow: 3px 3px 10px rgba(0,0,0,0.2); overflow-y: scroll;">
        <h4 style="margin-top:0; margin-bottom:8px; color: #2c3e50; border-bottom: 2px solid #e74c3c; padding-bottom: 5px;">
            🏆 Top 50 Priority Segments
        </h4>
        <p style="margin:8px 0; font-size:10px;">
            <a href="Top100_Priority_Segments.csv" download style="color: #3498db; text-decoration: none; font-weight: bold;">
                📥 Download Full Top 100 CSV
            </a>
        </p>
        <table style="width:100%; border-collapse: collapse; font-size:10px;">
            <thead style="background-color: #34495e; color: white; position: sticky; top: 0;">
                <tr>
                    <th style="padding:6px; text-align: center;">Rank</th>
                    <th style="padding:6px; text-align: center;">K</th>
                    <th style="padding:6px; text-align: center;">Len(ft)</th>
                    <th style="padding:6px; text-align: center;">Rate</th>
                </tr>
            </thead>
            <tbody>
                {table_rows}
            </tbody>
        </table>
    </div>
    """
    m.get_root().html.add_child(folium.Element(table_html))
    
    # === THEMATIC LAYERS WITH PRIORITY-BASED STYLING ===
    
    # Layer 1: Top 5% (Priority Corridors) - Thick, opaque
    print("Adding Top 5% layer...")
    folium.GeoJson(
        top5,
        name='🔴 Top 5% (Priority Corridors)',
        style_function=lambda x: {
            'color': '#e74c3c',
            'weight': 6,
            'opacity': 0.9,
            'fillOpacity': 0
        },
        tooltip=folium.GeoJsonTooltip(
            fields=['Risk_Tier', 'Fatalities_K', 'Length_ft', 'Rate_per_1000ft_per_year', 'Risk_Score_Percentile', 'Total_Crashes'],
            aliases=['Risk Tier', 'Fatalities (K)', 'Length (ft)', 'Rate (K/1000ft/yr)', 'Risk Score (percentile)', 'Matched Crashes'],
            style="background-color: white; color: #333333; font-family: arial; font-size: 12px; padding: 10px; border-radius: 5px;"
        ),
        show=True
    ).add_to(m)
    
    # Layer 2: Top 5-20% (Secondary Priority) - Medium thickness
    print("Adding Top 5-20% layer...")
    folium.GeoJson(
        top20,
        name='🟠 Top 5-20% (Secondary)',
        style_function=lambda x: {
            'color': '#f39c12',
            'weight': 4,
            'opacity': 0.7,
            'fillOpacity': 0
        },
        tooltip=folium.GeoJsonTooltip(
            fields=['Risk_Tier', 'Fatalities_K', 'Length_ft', 'Rate_per_1000ft_per_year', 'Risk_Score_Percentile', 'Total_Crashes'],
            aliases=['Risk Tier', 'Fatalities (K)', 'Length (ft)', 'Rate (K/1000ft/yr)', 'Risk Score (percentile)', 'Matched Crashes'],
            style="background-color: white; color: #333333; font-family: arial; font-size: 12px; padding: 10px; border-radius: 5px;"
        ),
        show=True
    ).add_to(m)
    
    # Layer 3: All segments (Context) - Thin, transparent, DEFAULT OFF
    print("Adding Context layer (all segments with crashes)...")
    folium.GeoJson(
        context,
        name='⚪ All Segments (Context)',
        style_function=lambda x: {
            'color': '#95a5a6',
            'weight': 2,
            'opacity': 0.4,
            'fillOpacity': 0
        },
        tooltip=folium.GeoJsonTooltip(
            fields=['Risk_Tier', 'Fatalities_K', 'Length_ft', 'Rate_per_1000ft_per_year', 'Risk_Score_Percentile', 'Total_Crashes'],
            aliases=['Risk Tier', 'Fatalities (K)', 'Length (ft)', 'Rate (K/1000ft/yr)', 'Risk Score (percentile)', 'Matched Crashes'],
            style="background-color: white; color: #333333; font-family: arial; font-size: 11px; padding: 8px; border-radius: 5px;"
        ),
        show=False  # DEFAULT OFF for performance
    ).add_to(m)
    
    # Add layer control
    folium.LayerControl(position='topright', collapsed=False).add_to(m)
    
    # Save map
    print(f"Saving professional map to {output_html}...")
    m.save(output_html)
    print("Done.")
    print(f"\n✅ Professional map created successfully!")
    print(f"📂 Location: {output_html}")

if __name__ == "__main__":
    centerline_gpkg = r"D:\~Dev_related\25017_Peds_KSI_Opendata\2. Summarized Data\Centerline_with_Risk_Metrics.gpkg"
    top100_csv = r"D:\~Dev_related\25017_Peds_KSI_Opendata\2. Summarized Data\Top100_Priority_Segments.csv"
    output_html = r"D:\~Dev_related\25017_Peds_KSI_Opendata\2. Summarized Data\NYC_Professional_Risk_Map_v2.html"
    
    # QA stats from previous run
    qa_stats = {
        'total_crashes': 368939,
        'matched_crashes': 367165,
        'matched_pct': 99.52,
        'unmatched_pct': 0.48
    }
    
    if os.path.exists(centerline_gpkg) and os.path.exists(top100_csv):
        create_professional_map_v2(centerline_gpkg, top100_csv, output_html, qa_stats)
    else:
        print("Error: Input files not found.")
