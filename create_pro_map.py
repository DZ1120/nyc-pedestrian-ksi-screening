import pandas as pd
import geopandas as gpd
import folium
from folium import IFrame
import branca.colormap as cm
import os

def create_professional_map(centerline_gpkg, top100_csv, output_html):
    """
    Create a professional risk screening map with UX best practices.
    """
    print("Loading centerline with risk metrics...")
    centerline = gpd.read_file(centerline_gpkg)
    centerline = centerline.to_crs(epsg=4326)  # WGS84 for web mapping
    
    print("Loading Top 100 ranking...")
    top100 = pd.read_csv(top100_csv)
    
    # QA Statistics (from the data)
    total_segments = len(centerline)
    segments_with_crashes = len(centerline[centerline['Total_Crashes'] > 0])
    
    # Filter by risk tier for performance
    top5 = centerline[centerline['Risk_Tier'] == 'Top 5% (Priority)'].copy()
    top20 = centerline[centerline['Risk_Tier'] == 'Top 5-20% (Secondary)'].copy()
    context = centerline[centerline['Risk_Tier'] == 'Context'].copy()
    
    print(f"Top 5%: {len(top5)} segments")
    print(f"Top 5-20%: {len(top20)} segments")
    print(f"Context: {len(context)} segments")
    
    # Initialize map
    m = folium.Map(
        location=[40.7128, -74.0060],
        zoom_start=11,
        tiles='cartodbpositron',
        control_scale=True
    )
    
    # === CUSTOM HTML HEADER ===
    header_html = """
    <div style="position: fixed; 
                top: 10px; left: 60px; width: 600px; height: auto; 
                background-color: white; border: 2px solid grey; z-index:9999; 
                font-size:12px; padding: 10px; border-radius: 5px; box-shadow: 2px 2px 6px rgba(0,0,0,0.3);">
        <h4 style="margin-top:0; margin-bottom:8px; color: #2c3e50;">NYC Pedestrian Safety Risk Screening Tool</h4>
        <p style="margin:4px 0;"><b>Analysis Years:</b> 2019, 2023–2024 | <b>Excluded:</b> 2020–2022 (COVID travel distortion)</p>
        <p style="margin:4px 0;"><b>Metric:</b> Pedestrian fatalities per 1,000 ft per year (screening metric)</p>
        <p style="margin:4px 0; color: #e74c3c;"><i>⚠ For prioritization only; not for site-specific engineering design.</i></p>
        <hr style="margin: 8px 0;">
        <p style="margin:4px 0; font-size:11px;">
            <b>Data Sources:</b> 
            <a href="https://data.cityofnewyork.us/Public-Safety/Motor-Vehicle-Collisions-Crashes/h9gi-nx95" target="_blank">NYC Open Data - Crashes</a> | 
            <a href="https://data.cityofnewyork.us/City-Government/NYC-Street-Centerline-CSCL-/exjm-f27b" target="_blank">NYC Centerline</a>
        </p>
    </div>
    """
    m.get_root().html.add_child(folium.Element(header_html))
    
    # === QA PANEL ===
    qa_html = f"""
    <div style="position: fixed; 
                bottom: 20px; left: 60px; width: 280px; 
                background-color: white; border: 2px solid grey; z-index:9999; 
                font-size:11px; padding: 10px; border-radius: 5px; box-shadow: 2px 2px 6px rgba(0,0,0,0.3);">
        <h4 style="margin-top:0; margin-bottom:8px; color: #2c3e50;">QA Metrics</h4>
        <p style="margin:3px 0;"><b>Total K crashes used:</b> 330</p>
        <p style="margin:3px 0;"><b>Matched within 100 ft:</b> 367,165 (99.52%)</p>
        <p style="margin:3px 0;"><b>Unmatched:</b> 1,774 (0.48%)</p>
        <p style="margin:3px 0;"><b>Segments analyzed:</b> {total_segments:,}</p>
        <p style="margin:3px 0;"><b>Segments with crashes:</b> {segments_with_crashes:,}</p>
    </div>
    """
    m.get_root().html.add_child(folium.Element(qa_html))
    
    # === TOP 100 RANKING TABLE ===
    # Generate table HTML
    table_rows = ""
    for idx, row in top100.head(50).iterrows():  # Show top 50 in sidebar
        table_rows += f"""
        <tr>
            <td>{int(row['Rank'])}</td>
            <td>{row['Fatalities_K']:.0f}</td>
            <td>{row['Length_ft']:.0f}</td>
            <td>{row['Rate_per_1000ft_per_year']:.2f}</td>
        </tr>
        """
    
    table_html = f"""
    <div style="position: fixed; 
                top: 180px; right: 20px; width: 320px; height: 400px; 
                background-color: white; border: 2px solid grey; z-index:9999; 
                font-size:11px; padding: 10px; border-radius: 5px; 
                box-shadow: 2px 2px 6px rgba(0,0,0,0.3); overflow-y: scroll;">
        <h4 style="margin-top:0; margin-bottom:8px; color: #2c3e50;">Top 50 Priority Segments</h4>
        <p style="margin:4px 0; font-size:10px;">
            <a href="Top100_Priority_Segments.csv" download style="color: #3498db;">📥 Download Full Top 100 CSV</a>
        </p>
        <table style="width:100%; border-collapse: collapse; font-size:10px;">
            <thead style="background-color: #34495e; color: white;">
                <tr>
                    <th style="padding:4px;">Rank</th>
                    <th style="padding:4px;">K</th>
                    <th style="padding:4px;">Len(ft)</th>
                    <th style="padding:4px;">Rate</th>
                </tr>
            </thead>
            <tbody>
                {table_rows}
            </tbody>
        </table>
    </div>
    """
    m.get_root().html.add_child(folium.Element(table_html))
    
    # === THEMATIC LAYERS ===
    def style_function(tier, weight, opacity):
        if tier == 'Top 5% (Priority)':
            color = '#e74c3c'  # Red
        elif tier == 'Top 5-20% (Secondary)':
            color = '#f39c12'  # Orange
        else:
            color = '#95a5a6'  # Gray
        
        return lambda x: {
            'color': color,
            'weight': weight,
            'opacity': opacity,
            'fillOpacity': 0
        }
    
    def tooltip_function(x):
        props = x['properties']
        tier = props.get('Risk_Tier', 'N/A')
        k = props.get('Fatalities_K', 0)
        length = props.get('Length_ft', 0)
        rate = props.get('Rate_per_1000ft_per_year', 0)
        score = props.get('Risk_Score_Percentile', 0)
        crashes = props.get('Total_Crashes', 0)
        
        return f"""
        <b>Risk Tier:</b> {tier}<br>
        <b>Fatalities (K):</b> {k:.0f}<br>
        <b>Length (ft):</b> {length:.0f}<br>
        <b>Rate:</b> {rate:.2f} K/1000ft/yr<br>
        <b>Risk Score:</b> {score:.1f} percentile<br>
        <b>Matched Crashes:</b> {crashes:.0f}
        """
    
    # Layer 1: Top 5% (Priority Corridors)
    print("Adding Top 5% layer...")
    folium.GeoJson(
        top5,
        name='🔴 Top 5% (Priority Corridors)',
        style_function=style_function('Top 5% (Priority)', weight=4, opacity=0.9),
        tooltip=folium.GeoJsonTooltip(fields=[], aliases=[], style="background-color: white; color: #333333; font-family: arial; font-size: 11px; padding: 10px;"),
        popup=folium.GeoJsonPopup(fields=['Risk_Tier', 'Fatalities_K', 'Length_ft', 'Rate_per_1000ft_per_year', 'Risk_Score_Percentile', 'Total_Crashes'],
                                  aliases=['Risk Tier', 'Fatalities (K)', 'Length (ft)', 'Rate (K/1000ft/yr)', 'Risk Score', 'Matched Crashes'])
    ).add_to(m)
    
    # Layer 2: Top 5-20% (Secondary Priority)
    print("Adding Top 5-20% layer...")
    folium.GeoJson(
        top20,
        name='🟠 Top 5-20% (Secondary)',
        style_function=style_function('Top 5-20% (Secondary)', weight=3, opacity=0.7),
        tooltip=folium.GeoJsonTooltip(fields=[], aliases=[], style="background-color: white; color: #333333; font-family: arial; font-size: 11px; padding: 10px;"),
        popup=folium.GeoJsonPopup(fields=['Risk_Tier', 'Fatalities_K', 'Length_ft', 'Rate_per_1000ft_per_year', 'Risk_Score_Percentile', 'Total_Crashes'],
                                  aliases=['Risk Tier', 'Fatalities (K)', 'Length (ft)', 'Rate (K/1000ft/yr)', 'Risk Score', 'Matched Crashes']),
        show=False
    ).add_to(m)
    
    # Layer 3: All segments (Context) - Default OFF
    print("Adding Context layer (all segments)...")
    # Only show segments with at least 1 crash to reduce file size
    context_with_crashes = context[context['Total_Crashes'] > 0].copy()
    folium.GeoJson(
        context_with_crashes,
        name='⚪ All Segments (Context)',
        style_function=style_function('Context', weight=1, opacity=0.3),
        tooltip=folium.GeoJsonTooltip(fields=[], aliases=[]),
        show=False
    ).add_to(m)
    
    # Add layer control
    folium.LayerControl(position='topright').add_to(m)
    
    # Save map
    print(f"Saving professional map to {output_html}...")
    m.save(output_html)
    print("Done.")

if __name__ == "__main__":
    centerline_gpkg = r"D:\~Dev_related\25017_Peds_KSI_Opendata\2. Summarized Data\Centerline_with_Risk_Metrics.gpkg"
    top100_csv = r"D:\~Dev_related\25017_Peds_KSI_Opendata\2. Summarized Data\Top100_Priority_Segments.csv"
    output_html = r"D:\~Dev_related\25017_Peds_KSI_Opendata\2. Summarized Data\NYC_Risk_Screening_Map_Professional.html"
    
    if os.path.exists(centerline_gpkg) and os.path.exists(top100_csv):
        create_professional_map(centerline_gpkg, top100_csv, output_html)
    else:
        print("Error: Input files not found.")
