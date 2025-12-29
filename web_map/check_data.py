import json

# Load all data
all_k = json.load(open('all_k_list.json'))
top20 = json.load(open('top20pct_segments.geojson'))
top100 = json.load(open('top100_segments.geojson'))

print('=== All K segments count:', len(all_k))
print('=== Top 20% count:', len(top20['features']))
print('=== Top 100 count:', len(top100['features']))

print('\n=== Top 20% - First 5 by Rank ===')
top20_props = sorted([f['properties'] for f in top20['features']], key=lambda x: x['Rank'])
for p in top20_props[:5]:
    print(f"Rank {int(p['Rank'])}: {p['Street_Name']}, K={p['Fatalities_K']}, Rate={p['Rate_per_1000ft_per_year']:.3f}")

print('\n=== Top 100 - First 5 by Rank ===')
top100_props = sorted([f['properties'] for f in top100['features']], key=lambda x: x['Rank'])
for p in top100_props[:5]:
    print(f"Rank {int(p['Rank'])}: {p['Street_Name']}, K={p['Fatalities_K']}, Rate={p['Rate_per_1000ft_per_year']:.3f}")

print('\n=== All K - First 5 by Rank ===')
all_k_sorted = sorted(all_k, key=lambda x: x['Rank'])
for p in all_k_sorted[:5]:
    print(f"Rank {int(p['Rank'])}: {p['Street_Name']}, K={p['Fatalities_K']}, Rate={p['Rate_per_1000ft_per_year']:.3f}")

print('\n=== All K - First 5 by Fatalities (descending) ===')
all_k_by_k = sorted(all_k, key=lambda x: -x['Fatalities_K'])
for p in all_k_by_k[:5]:
    print(f"Rank {int(p['Rank'])}: {p['Street_Name']}, K={p['Fatalities_K']}, Rate={p['Rate_per_1000ft_per_year']:.3f}")

print('\n=== KEY INSIGHT ===')
print('Rank is based on Rate_per_1000ft_per_year (risk per unit length)')
print('Fatalities is the raw count of deaths')
print('A short segment with 1 death can have higher RATE than a long segment with 4 deaths')

