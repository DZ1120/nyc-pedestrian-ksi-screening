# NYC Pedestrian Safety Priority Screening Tool v2.0

一个专业的行人安全优先级筛选工具，用于识别纽约市高风险的行人走廊。

## 🚀 快速启动

### 方式1：使用Python服务器（推荐）
```bash
cd web_map
python serve.py
```
浏览器会自动打开 http://localhost:8000

### 方式2：直接打开HTML
由于浏览器CORS限制，直接打开HTML文件可能无法加载数据。请使用方式1或其他本地服务器。

---

## 📐 功能架构

### 顶部控制条 (Control Bar)
- **Years**: 2019 + 2023–2024 (固定显示)
- **Metric**: K per 1,000 ft / year
- **Toggle**: Segments / Intersections (路口功能待开发)
- **Compare Mode**: 2019 vs 2023-2024 对比模式
- **Download**: 下载Top 100 CSV
- **Method**: 方法说明
- **Data**: 数据来源链接

### 左侧边栏：优先级列表 (Priority List)
- Top 20 / Top 100 切换
- 搜索功能（按街道名称或区县）
- 点击任意条目 → 地图自动缩放到该路段

### 中央：交互式地图
- Top 5% 路段：红色粗线 (高优先级)
- Top 5-20% 路段：橙色细线 (次优先级)
- 点击路段显示详细信息卡片
- 暗色地图底图

### 右侧边栏：位置卡片 (Location Card)
选中路段后显示：
- **Risk Tier**: 整体筛选优先级 (Top 5%, Top 5-20%, etc.)
- **Fatalities (K)**: 死亡人数 (2019 + 2023–2024 合计)
- **Length (ft)**: 路段长度 (单位: 英尺)
- **Overall Rate**: 整体风险率 (K / 1,000 ft / year)
- **Risk Percentile**: 风险百分位数
- **Year Distribution Chart**: 年份分布条形图 (按2019, 2023, 2024)
- **Period Comparison Section**:
  - Rate 2019 / Rate 2023–24: 各时期的归一化费率
  - K Count: 各时期死亡数对比条
  - **ΔRate (absolute)**: 绝对费率变化 (Rate_2023_2024 − Rate_2019)
    - 正值 = 费率增加 (风险恶化)
    - 负值 = 费率降低 (风险改善)
  - **Rank Change**: 排名变化 (Rank_2019 − Rank_2023_2024)
    - ▲ 正值 = 相对风险在2023-24增加
    - ▼ 负值 = 相对风险在2023-24降低
  - Rank 2019 / Rank 2023–24: 各时期的排名位置

### Quick Start 折叠条
页面顶部可折叠的说明区域，包含：
- 工具介绍
- "K" 指标说明
- 排除2020-2022年的原因
- 风险层级解读
- 免责声明

### QA 面板
右下角浮动面板显示数据质量指标：
- **Total K**: 使用的死亡总数
- **K 2019**: 2019年死亡数
- **K 2023–24**: 2023-2024年死亡数
- **Matched**: 匹配成功率 (≤100ft)
- **Unmatched**: 未匹配率

---

## 🎯 对比模式 (Compare Mode)

独特功能：COVID前后对比分析

激活后显示：
- **Pre-COVID baseline** (2019)
- **Post-COVID recovery** (2023–2024)
- **ΔRisk**: 风险变化幅度
- **Rank Change**: 排名变化

---

## 📁 文件结构

```
web_map/
├── index.html                # 主页面 (Leaflet + Vanilla JS)
├── serve.py                  # Python本地服务器
├── all_k_segments.geojson    # 所有K>0路段 (完整数据)
├── top20pct_segments.geojson # Top 20% 路段 (默认显示)
├── top100_segments.geojson   # Top 100 路段
├── all_k_list.json           # 列表数据 (含bounds)
├── qa_stats.json             # QA统计数据
└── README.md                 # 本文档
```

---

## 📊 数据说明

### 分析单位
- **Analysis Unit**: 街道中心线路段 (Street centerline segments)
- **Geometry Unit**: 英尺 (feet, 使用 EPSG:2263 处理)
- **Event Definition**: 仅行人死亡 (K-only, pedestrian fatalities)

### 时间周期
- **Baseline**: 2019 (1 year) — COVID前基准
- **Post-COVID**: 2023–2024 (2 years) — 恢复期
- **Excluded**: 2020–2022 (COVID导致出行模式异常)

### 核心风险指标
```
Rate_per_1000ft_per_year = K / ((Length_ft / 1000) × years)
单位: K per 1,000 ft per year
```

### 时期特定指标
- **Rate_2019**: 2019年归一化费率 (K_2019 / length / 1 year)
- **Rate_2023_2024**: 2023-24年归一化费率 (K_2023_2024 / length / 2 years)
- **Delta_Rate**: 绝对费率差 (Rate_2023_2024 − Rate_2019), **非相对百分比变化**
- **Rank_Change**: 排名变化 (Rank_2019 − Rank_2023_2024)
  - 正值 = 相对风险在2023-24增加
  - 负值 = 相对风险在2023-24降低

### 风险层级
- **Top 5%**: 最高风险，优先干预
- **Top 5-20%**: 次优先级考虑
- **Below 20%**: 较低风险

### 数据来源
- [NYC Open Data - Motor Vehicle Collisions](https://data.cityofnewyork.us/Public-Safety/Motor-Vehicle-Collisions-Crashes/h9gi-nx95)
- [NYC Street Centerline (CSCL)](https://data.cityofnewyork.us/City-Government/NYC-Street-Centerline-CSCL-/exjm-f27b)

---

## ⚠️ 免责声明

**For prioritization only — not for site-specific engineering design.**

本工具仅用于优先级筛选，不适用于具体工程设计决策。

---

## 🔧 数据重新生成

如需重新生成数据文件，运行：
```bash
python prepare_map_data.py
```

前置条件：
1. 已运行 `assign_crashes_to_centerline.py` 生成 `Motor_Vehicle_Collisions_-_Crashes_Mapped.csv`
2. NYC Centerline shapefile 位于正确路径

---

## 技术栈

- **前端**: Leaflet.js + Vanilla JavaScript
- **数据处理**: Python (pandas, geopandas)
- **地图底图**: CARTO Dark
- **字体**: IBM Plex Sans / Mono

