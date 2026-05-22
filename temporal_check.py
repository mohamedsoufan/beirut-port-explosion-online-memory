import csv
from collections import Counter

SUBSET_FILE = "subset_x_main.csv"

with open(SUBSET_FILE, encoding='utf-8') as f:
    records = list(csv.DictReader(f))

def get_year(r):
    try: return r['date'][:4]
    except: return 'unknown'

years = ['2024', '2025', '2026']

FRAMES = {
    '1': 'Justice/impunity',
    '2': 'State failure',
    '3': 'Grief/trauma',
    '4': 'Anniversary',
    '5': 'Hopelessness',
    '6': 'Mem.fatigue',
}

print("=" * 65)
print("TEMPORAL SHIFT DIAGNOSTIC")
print("=" * 65)

print("\n1. RECORD COUNT BY YEAR")
year_counts = Counter(get_year(r) for r in records)
total = len(records)
for yr in years:
    n   = year_counts.get(yr, 0)
    bar = '#' * (n // 50)
    print(f"   {yr}: {n:>5} ({100*n//total}%)  {bar}")

print("\n2. LANGUAGE MIX BY YEAR")
print(f"   {'Year':<6}  {'English':>10}  {'Arabic':>10}  {'%Arabic':>10}")
for yr in years:
    yr_recs = [r for r in records if get_year(r) == yr]
    en   = sum(1 for r in yr_recs if r['language'] == 'english')
    ar   = sum(1 for r in yr_recs if r['language'] == 'arabic')
    yr_t = len(yr_recs)
    print(f"   {yr:<6}  {en:>10}  {ar:>10}  {100*ar//max(yr_t,1):>9}%")

print("\n3. ACCOUNT TYPE BY YEAR")
print(f"   {'Year':<6}  {'ordinary':>10}  {'media':>10}  {'political':>10}  {'ngo':>10}")
for yr in years:
    yr_recs = [r for r in records if get_year(r) == yr]
    yr_t    = len(yr_recs)
    acct    = Counter(r['account_type'] for r in yr_recs)
    def p(k): return f"{100*acct.get(k,0)//max(yr_t,1)}%"
    print(f"   {yr:<6}  {p('ordinary'):>10}  {p('media'):>10}  {p('political'):>10}  {p('ngo-activist'):>10}")

print("\n4. WAR CONTAMINATION CHECK (2026 records)")
WAR_TERMS = ['israel', 'war', 'occupation', 'idf', 'invasion',
             'إسرائيل', 'حرب', 'احتلال', 'غزة', 'gaza']
recs_2026 = [r for r in records if get_year(r) == '2026']
war_hits  = [r for r in recs_2026
             if any(t in r.get('text', '').lower() for t in WAR_TERMS)]
print(f"   2026 records        : {len(recs_2026)}")
print(f"   With war terms      : {len(war_hits)} ({100*len(war_hits)//max(len(recs_2026),1)}%)")
print(f"   Without war terms   : {len(recs_2026)-len(war_hits)} ({100*(len(recs_2026)-len(war_hits))//max(len(recs_2026),1)}%)")

def frame_pct(recs):
    total = len(recs)
    c = Counter(r['primary_frame_code'] for r in recs)
    return {code: f"{100*c.get(code,0)//max(total,1)}%" for code in FRAMES}

war_frames    = frame_pct(war_hits)
nonwar_frames = frame_pct([r for r in recs_2026 if r not in war_hits])
print(f"\n   {'Frame':<18} {'2026 w/war':>12} {'2026 no war':>12}")
print(f"   {'-'*18} {'-'*12} {'-'*12}")
for code, label in FRAMES.items():
    print(f"   {label:<18} {war_frames[code]:>12} {nonwar_frames[code]:>12}")

print("\n5. FRAME TREND — WAR POSTS EXCLUDED FROM 2026")
print(f"   {'Year':<6}", end='')
for label in FRAMES.values(): print(f"  {label[:8]:>10}", end='')
print(f"  {'n':>6}")
print(f"   {'-'*6}", end='')
for _ in FRAMES: print(f"  {'-'*10}", end='')
print(f"  {'-'*6}")

war_ids = {r['id'] for r in war_hits}
for yr in years:
    if yr == '2026':
        yr_recs = [r for r in records if get_year(r) == yr and r['id'] not in war_ids]
        label   = '2026*'
    else:
        yr_recs = [r for r in records if get_year(r) == yr]
        label   = yr
    yr_t = len(yr_recs)
    c    = Counter(r['primary_frame_code'] for r in yr_recs)
    print(f"   {label:<6}", end='')
    for code in FRAMES:
        print(f"  {100*c.get(code,0)//max(yr_t,1):>9}%", end='')
    print(f"  {yr_t:>6}")

print("\n   * = war-contaminated posts removed from 2026")
print("\n" + "=" * 65)
print("DIAGNOSTIC COMPLETE")
print("=" * 65)
