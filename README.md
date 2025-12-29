# NYC Pedestrian Fatality Risk Screening Tool

An interactive web-based decision-support tool for identifying high-priority pedestrian safety corridors in New York City.

## 🌐 Live Demo

**[View the Tool →](https://YOUR_USERNAME.github.io/nyc-pedestrian-ksi-screening/)**

## 📋 Overview

This tool provides a systematic approach to screening NYC street segments for pedestrian fatality risk, designed for:
- DOT / DCP transportation planners
- Safety analysts
- Urban planning researchers

### Key Features

- **Priority-Based Screening**: Identifies Top 20% highest-risk street segments
- **Fatality Rate Metric**: Deaths per 1,000 ft per year (2019 + 2023–2024)
- **Compare Mode**: Analyze risk changes between pre-COVID (2019) and post-COVID recovery (2023–2024) periods
- **Interactive Map**: Click segments for detailed location cards
- **Data Quality Transparency**: QA metrics showing match rates and coverage

## 📊 Methodology

### Data Sources
- **Crash Data**: [NYC Open Data - Motor Vehicle Collisions](https://data.cityofnewyork.us/Public-Safety/Motor-Vehicle-Collisions-Crashes/h9gi-nx95)
- **Street Network**: [NYC Open Data - NYC Street Centerline (CSCL)](https://data.cityofnewyork.us/City-Government/NYC-Street-Centerline-CSCL-/exjm-f27b)

### Analysis Period
- **2019**: Pre-COVID baseline
- **2023–2024**: Post-COVID recovery period
- **Excluded**: 2020–2022 (COVID-impacted years with atypical traffic patterns)

### Risk Metric Calculation
```
Risk Rate = Pedestrian Fatalities (K) / Segment Length (ft) × 1,000 / Analysis Years
```

### Spatial Matching
- Crashes matched to nearest centerline segment within 100 ft
- Unmatched crashes excluded from segment-level analysis

## 🖥️ Usage

### Normal Mode (Default)
- View Top 20% highest-risk corridors
- Segments colored by fatality count (1-5+)
- Sort by Risk Rate or Fatalities

### Compare Mode
- Toggle "⚖️ Compare Mode" button
- Segments colored by Rate Change (2019 → 2023–24)
- Identify corridors with increased/decreased priority
- Sort by magnitude of change

### Map Controls
- **All**: Show all segments with fatalities
- **Top 20%**: Show only top 20% by risk rate (default)

## 🗂️ Repository Structure

```
├── docs/                          # GitHub Pages deployment
│   ├── index.html                 # Web application
│   ├── all_k_segments.geojson     # All segments with K>0
│   ├── top20pct_segments.geojson  # Top 20% segments
│   ├── all_k_list.json            # List data for sidebar
│   └── qa_stats.json              # Data quality statistics
├── web_map/                       # Development source
├── prepare_map_data.py            # Data preparation script
├── filter_crashes.py              # Crash data filtering
└── README.md
```

## 🔧 Local Development

### Prerequisites
- Python 3.8+
- Required packages: `geopandas`, `pandas`, `shapely`

### Setup
```bash
# Install dependencies
pip install geopandas pandas shapely

# Prepare data (if regenerating)
python prepare_map_data.py

# Start local server
cd web_map
python serve.py
# Open http://localhost:8000
```

## ⚠️ Disclaimer

This tool is designed for **screening and prioritization purposes only**. It is not intended for:
- Site-specific engineering design
- Regulatory compliance assessment
- Causal analysis of crash factors

Results should be validated with field observations and additional engineering analysis before implementation decisions.

## 📄 License

This project uses publicly available data from NYC Open Data. Code is provided under the MIT License.

## 🙏 Acknowledgments

- NYC Department of Transportation
- NYC Open Data Program
- OpenStreetMap contributors (base map tiles)

