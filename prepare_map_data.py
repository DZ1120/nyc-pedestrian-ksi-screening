"""
数据准备脚本：为专业版地图生成 GeoJSON 和 JSON 数据文件
输出文件会放在 /web_map 目录下
"""

import pandas as pd
import geopandas as gpd
import numpy as np
import json
import os

def prepare_map_data():
    # === 路径配置 ===
    mapped_csv = r"D:\~Dev_related\25017_Peds_KSI_Opendata\2. Summarized Data\Motor_Vehicle_Collisions_-_Crashes_Mapped.csv"
    centerline_shp = r"D:\~Dev_related\25017_Peds_KSI_Opendata\NYC_Centerline_20250522\geo_export_afeb978c-bd19-430e-9999-6417824a9aae.shp"
    output_dir = r"D:\~Dev_related\25017_Peds_KSI_Opendata\web_map"
    
    os.makedirs(output_dir, exist_ok=True)
    
    print("=" * 60)
    print("加载数据...")
    print("=" * 60)
    
    # 加载碰撞数据
    print("加载碰撞数据...")
    df = pd.read_csv(mapped_csv, low_memory=False)
    print(f"总记录数: {len(df):,}")
    
    # 加载道路网络
    print("加载道路网络...")
    centerline = gpd.read_file(centerline_shp)
    centerline = centerline.to_crs(epsg=2263)  # NAD83 NY State Plane (feet)
    centerline['Length_ft'] = centerline.geometry.length
    print(f"路段总数: {len(centerline):,}")
    
    # === QA 统计 ===
    print("\n" + "=" * 60)
    print("QA 统计")
    print("=" * 60)
    
    df['index_right'] = df['index_right'].fillna(-1).astype(int)
    total_crashes = len(df)
    matched_crashes = len(df[df['index_right'] != -1])
    unmatched_crashes = total_crashes - matched_crashes
    
    qa_stats = {
        'total_crashes': int(total_crashes),
        'matched_crashes': int(matched_crashes),
        'matched_pct': round((matched_crashes / total_crashes) * 100, 2),
        'unmatched_pct': round((unmatched_crashes / total_crashes) * 100, 2),
        'median_dist_ft': round(df[df['index_right'] != -1]['dist_ft'].median(), 1) if 'dist_ft' in df.columns else 0
    }
    
    print(f"总碰撞数: {qa_stats['total_crashes']:,}")
    print(f"匹配成功: {qa_stats['matched_crashes']:,} ({qa_stats['matched_pct']:.2f}%)")
    print(f"未匹配: {unmatched_crashes:,} ({qa_stats['unmatched_pct']:.2f}%)")
    
    # === 按年份分组分析 ===
    print("\n" + "=" * 60)
    print("按年份分析")
    print("=" * 60)
    
    # 解析年份
    df['YEAR'] = pd.to_datetime(df['CRASH DATE'], errors='coerce').dt.year
    
    # 只保留匹配的记录用于分析
    df_matched = df[df['index_right'] != -1].copy()
    
    # 分别计算2019年和2023-2024年的统计
    df_2019 = df_matched[df_matched['YEAR'] == 2019]
    df_2023_2024 = df_matched[df_matched['YEAR'].isin([2023, 2024])]
    
    print(f"2019年碰撞: {len(df_2019):,}")
    print(f"2023-2024碰撞: {len(df_2023_2024):,}")
    
    # === 计算路段级别统计 ===
    print("\n" + "=" * 60)
    print("计算路段统计...")
    print("=" * 60)
    
    # 总体统计 (所有年份)
    segment_all = df_matched.groupby('index_right').agg(
        Total_Crashes=('COLLISION_ID', 'count'),
        Fatalities_K=('NUMBER OF PEDESTRIANS KILLED', 'sum'),
        Injuries_P=('NUMBER OF PEDESTRIANS INJURED', 'sum')
    ).reset_index()
    
    # 2019年统计
    segment_2019 = df_2019.groupby('index_right').agg(
        Crashes_2019=('COLLISION_ID', 'count'),
        K_2019=('NUMBER OF PEDESTRIANS KILLED', 'sum')
    ).reset_index()
    
    # 2023-2024统计
    segment_2023_2024 = df_2023_2024.groupby('index_right').agg(
        Crashes_2023_2024=('COLLISION_ID', 'count'),
        K_2023_2024=('NUMBER OF PEDESTRIANS KILLED', 'sum')
    ).reset_index()
    
    # 年份分布（用于小条形图）
    year_dist = df_matched.groupby(['index_right', 'YEAR']).size().unstack(fill_value=0)
    year_dist.columns = [f'YearDist_{int(y)}' for y in year_dist.columns]
    year_dist = year_dist.reset_index()
    
    # 合并到centerline
    centerline = centerline.join(segment_all.set_index('index_right'), how='left')
    centerline = centerline.join(segment_2019.set_index('index_right'), how='left')
    centerline = centerline.join(segment_2023_2024.set_index('index_right'), how='left')
    centerline = centerline.join(year_dist.set_index('index_right'), how='left')
    
    # 填充NaN
    fill_cols = ['Total_Crashes', 'Fatalities_K', 'Injuries_P', 
                 'Crashes_2019', 'K_2019', 'Crashes_2023_2024', 'K_2023_2024']
    for col in fill_cols:
        if col in centerline.columns:
            centerline[col] = centerline[col].fillna(0)
    
    # 年份列填充
    for col in centerline.columns:
        if col.startswith('YearDist_'):
            centerline[col] = centerline[col].fillna(0)
    
    # === 计算风险指标 ===
    print("\n计算风险指标...")
    
    years_total = 3  # 2019 + 2023 + 2024
    
    # 总体风险率
    centerline['Rate_per_1000ft_per_year'] = (centerline['Fatalities_K'] / centerline['Length_ft']) * 1000 / years_total
    centerline['Rate_per_1000ft_per_year'] = centerline['Rate_per_1000ft_per_year'].replace([np.inf, -np.inf], 0)
    
    # 2019风险率 (1年)
    centerline['Rate_2019'] = (centerline['K_2019'] / centerline['Length_ft']) * 1000
    centerline['Rate_2019'] = centerline['Rate_2019'].replace([np.inf, -np.inf], 0)
    
    # 2023-2024风险率 (2年)
    centerline['Rate_2023_2024'] = (centerline['K_2023_2024'] / centerline['Length_ft']) * 1000 / 2
    centerline['Rate_2023_2024'] = centerline['Rate_2023_2024'].replace([np.inf, -np.inf], 0)
    
    # 风险变化 (Delta)
    centerline['Delta_Rate'] = centerline['Rate_2023_2024'] - centerline['Rate_2019']
    
    # 风险百分位数
    centerline['Risk_Percentile'] = centerline['Rate_per_1000ft_per_year'].rank(pct=True) * 100
    
    # 风险层级
    def assign_tier(pct):
        if pct >= 95:
            return 'Top 5%'
        elif pct >= 80:
            return 'Top 5-20%'
        elif pct >= 50:
            return 'Top 20-50%'
        else:
            return 'Below 50%'
    
    centerline['Risk_Tier'] = centerline['Risk_Percentile'].apply(assign_tier)
    
    # === 生成排名 ===
    print("\n生成优先级排名...")
    
    # 只对有死亡事故的路段排名
    ranked = centerline[centerline['Fatalities_K'] > 0].copy()
    ranked = ranked.sort_values('Rate_per_1000ft_per_year', ascending=False)
    ranked['Rank'] = range(1, len(ranked) + 1)
    
    # 2019排名
    ranked_2019 = centerline[centerline['K_2019'] > 0].copy()
    ranked_2019 = ranked_2019.sort_values('Rate_2019', ascending=False)
    ranked_2019['Rank_2019'] = range(1, len(ranked_2019) + 1)
    
    # 2023-2024排名
    ranked_2023_2024 = centerline[centerline['K_2023_2024'] > 0].copy()
    ranked_2023_2024 = ranked_2023_2024.sort_values('Rate_2023_2024', ascending=False)
    ranked_2023_2024['Rank_2023_2024'] = range(1, len(ranked_2023_2024) + 1)
    
    # 合并排名
    centerline = centerline.join(ranked[['Rank']].set_index(ranked.index))
    centerline = centerline.join(ranked_2019[['Rank_2019']].set_index(ranked_2019.index))
    centerline = centerline.join(ranked_2023_2024[['Rank_2023_2024']].set_index(ranked_2023_2024.index))
    
    # 排名变化
    centerline['Rank_Change'] = centerline['Rank_2019'] - centerline['Rank_2023_2024']
    
    print(f"有死亡事故的路段: {len(ranked):,}")
    
    # === 准备输出数据 ===
    print("\n" + "=" * 60)
    print("准备输出数据...")
    print("=" * 60)
    
    # 转换为WGS84
    centerline_wgs = centerline.to_crs(epsg=4326)
    
    # 提取街道名称（如果有）
    name_cols = ['full_stree', 'street_nam', 'stname_lab', 'st_label', 'ST_LABEL', 'FULL_STREE', 'STREET']
    street_col = None
    for col in name_cols:
        if col in centerline_wgs.columns:
            street_col = col
            break
    
    if street_col:
        centerline_wgs['Street_Name'] = centerline_wgs[street_col].fillna('Unknown')
    else:
        centerline_wgs['Street_Name'] = 'Street Segment'
    
    # 提取Borough（如果有）
    boro_cols = ['boroughcod', 'borough_in', 'borocode', 'BOROCODE', 'borough', 'BOROUGH']
    boro_col = None
    for col in boro_cols:
        if col in centerline_wgs.columns:
            boro_col = col
            break
    
    if boro_col:
        boro_map = {'1': 'Manhattan', '2': 'Bronx', '3': 'Brooklyn', '4': 'Queens', '5': 'Staten Island',
                    1: 'Manhattan', 2: 'Bronx', 3: 'Brooklyn', 4: 'Queens', 5: 'Staten Island'}
        centerline_wgs['Borough'] = centerline_wgs[boro_col].map(boro_map).fillna('Unknown')
    else:
        centerline_wgs['Borough'] = 'NYC'
    
    # === 准备输出列 ===
    output_cols = ['geometry', 'Rank', 'Risk_Tier', 'Street_Name', 'Borough',
                   'Fatalities_K', 'Length_ft', 'Rate_per_1000ft_per_year', 'Risk_Percentile',
                   'Total_Crashes', 'K_2019', 'K_2023_2024', 'Rate_2019', 'Rate_2023_2024',
                   'Delta_Rate', 'Rank_2019', 'Rank_2023_2024', 'Rank_Change']
    
    # 添加年份分布列（重命名为Crashes_前缀便于前端使用）
    year_cols = [col for col in centerline_wgs.columns if col.startswith('YearDist_')]
    for col in year_cols:
        new_col = col.replace('YearDist_', 'Crashes_')
        centerline_wgs[new_col] = centerline_wgs[col]
        output_cols.append(new_col)
    
    # === 输出 ALL (所有有K的路段) GeoJSON ===
    print("生成 All Segments (K>0) GeoJSON...")
    
    all_k_segments = centerline_wgs[centerline_wgs['Fatalities_K'] > 0].copy()
    all_k_segments = all_k_segments.sort_values('Rank')
    
    # 只保留存在的列
    available_cols = [col for col in output_cols if col in all_k_segments.columns]
    all_k_export = all_k_segments[available_cols].copy()
    
    # 四舍五入数值
    round_cols = ['Rate_per_1000ft_per_year', 'Risk_Percentile', 'Rate_2019', 'Rate_2023_2024', 'Delta_Rate', 'Length_ft']
    for col in round_cols:
        if col in all_k_export.columns:
            all_k_export[col] = all_k_export[col].round(2)
    
    all_k_export.to_file(os.path.join(output_dir, 'all_k_segments.geojson'), driver='GeoJSON')
    print(f"已保存: all_k_segments.geojson ({len(all_k_export)} 路段)")
    
    # === 输出 Top 20% GeoJSON ===
    print("生成 Top 20% GeoJSON...")
    
    # 计算Top 20%的数量
    total_k_segments = len(all_k_segments)
    top20pct_count = int(total_k_segments * 0.2)
    
    # 取排名前20%的路段
    top20pct = all_k_segments.head(top20pct_count).copy()
    top20pct_export = top20pct[available_cols].copy()
    
    for col in round_cols:
        if col in top20pct_export.columns:
            top20pct_export[col] = top20pct_export[col].round(2)
    
    top20pct_export.to_file(os.path.join(output_dir, 'top20pct_segments.geojson'), driver='GeoJSON')
    print(f"已保存: top20pct_segments.geojson ({len(top20pct_export)} 路段，占总数的20%)")
    
    # === 输出 Top 100 GeoJSON ===
    print("生成 Top 100 GeoJSON...")
    
    top100 = all_k_segments.head(100).copy()
    top100_export = top100[available_cols].copy()
    
    for col in round_cols:
        if col in top100_export.columns:
            top100_export[col] = top100_export[col].round(2)
    
    top100_export.to_file(os.path.join(output_dir, 'top100_segments.geojson'), driver='GeoJSON')
    print(f"已保存: top100_segments.geojson ({len(top100_export)} 路段)")
    
    # === 输出 All K 列表 JSON (用于前端列表显示) ===
    print("生成 All K 列表 JSON...")
    
    # 包含年份分布数据用于前端条形图显示
    list_cols = ['Rank', 'Street_Name', 'Borough', 'Risk_Tier', 'Fatalities_K', 
                 'Length_ft', 'Rate_per_1000ft_per_year', 'Risk_Percentile',
                 'Total_Crashes', 'K_2019', 'K_2023_2024', 
                 'Delta_Rate', 'Rank_Change',
                 'Crashes_2019', 'Crashes_2023', 'Crashes_2024']
    list_cols = [col for col in list_cols if col in all_k_segments.columns]
    
    all_k_list = all_k_segments[list_cols].copy()
    all_k_list = all_k_list.fillna(0)
    
    # 计算边界框用于地图定位
    bounds = []
    for idx, row in all_k_segments.iterrows():
        geom = row.geometry
        b = geom.bounds  # (minx, miny, maxx, maxy)
        center_lat = (b[1] + b[3]) / 2
        center_lon = (b[0] + b[2]) / 2
        bounds.append({
            'minLat': round(b[1], 6),
            'minLon': round(b[0], 6),
            'maxLat': round(b[3], 6),
            'maxLon': round(b[2], 6),
            'centerLat': round(center_lat, 6),
            'centerLon': round(center_lon, 6)
        })
    
    all_k_list['bounds'] = bounds
    
    # 转换为JSON格式
    all_k_json = all_k_list.to_dict(orient='records')
    
    with open(os.path.join(output_dir, 'all_k_list.json'), 'w', encoding='utf-8') as f:
        json.dump(all_k_json, f, ensure_ascii=False, indent=2)
    print(f"已保存: all_k_list.json ({len(all_k_json)} 条记录)")
    
    # === 输出 QA 统计 JSON ===
    print("生成 QA 统计 JSON...")
    
    # 添加年份统计
    qa_stats['crashes_2019'] = int(len(df_2019))
    qa_stats['crashes_2023_2024'] = int(len(df_2023_2024))
    qa_stats['total_K'] = int(centerline['Fatalities_K'].sum())
    qa_stats['K_2019'] = int(centerline['K_2019'].sum())
    qa_stats['K_2023_2024'] = int(centerline['K_2023_2024'].sum())
    qa_stats['segments_with_K'] = int(len(all_k_segments))  # 所有有K的路段数
    qa_stats['top20pct_count'] = int(top20pct_count)  # Top 20%的路段数
    qa_stats['top100_count'] = min(100, len(all_k_segments))  # Top 100的路段数
    
    with open(os.path.join(output_dir, 'qa_stats.json'), 'w', encoding='utf-8') as f:
        json.dump(qa_stats, f, indent=2)
    print(f"已保存: qa_stats.json")
    
    # === 生成简化版全部中心线 GeoJSON (背景参考层) ===
    print("\n" + "=" * 60)
    print("生成简化版全部中心线 GeoJSON (背景参考层)...")
    print("=" * 60)
    
    # 只保留几何数据，简化属性
    centerline_simple = centerline[['geometry']].copy()
    centerline_simple = centerline_simple.to_crs(epsg=4326)  # 转换为WGS84
    
    # 简化几何以减小文件大小 (tolerance in degrees, ~10 meters)
    centerline_simple['geometry'] = centerline_simple['geometry'].simplify(tolerance=0.0001)
    
    # 导出
    all_centerline_path = os.path.join(output_dir, "all_centerline.geojson")
    centerline_simple.to_file(all_centerline_path, driver='GeoJSON')
    print(f"已保存: all_centerline.geojson ({len(centerline_simple):,} segments)")
    
    # === 汇总 ===
    print("\n" + "=" * 60)
    print("Done! Output files:")
    print("=" * 60)
    print(f"  [DIR] {output_dir}")
    print(f"  +-- all_k_segments.geojson   ({len(all_k_export):,} segments, all K>0)")
    print(f"  +-- top20pct_segments.geojson ({len(top20pct_export):,} segments, top 20%)")
    print(f"  +-- top100_segments.geojson  ({len(top100_export):,} segments, top 100)")
    print(f"  +-- all_centerline.geojson   ({len(centerline_simple):,} segments, background)")
    print(f"  +-- all_k_list.json          ({len(all_k_json):,} records)")
    print(f"  +-- qa_stats.json")
    print("\nNext: Open index.html in web_map folder with a browser")
    
    return qa_stats

if __name__ == "__main__":
    prepare_map_data()

