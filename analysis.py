import csv
from collections import Counter

X_MERGED    = "x_merged.csv"
REDDIT_FILE = "claude_labels.csv"

FRAMES = {
    '1': 'Unresolved justice / impunity',
    '2': 'State failure / corruption / collapse',
    '3': 'Personal grief / trauma / loss',
    '4': 'Anniversary remembrance / symbolic memory',
    '5': 'Loss of future / emigration / hopelessness',
    '6': 'Memory fatigue / forgetting / performative remembrance',
    '7': 'Other / unclear'
}
CLEAR_FRAMES = {k: v for k, v in FRAMES.items() if k != '7'}

def pct(n, total):
    return f"{100*n//total}%" if total else "0%"

def frame_table(records, label):
    total = len(records)
    primary = Counter(r['primary_frame_code'] for r in records)
    print(f"\n{'-'*60}")
    print(f"  {label}  (n={total})")
    print(f"{'-'*60}")
    clear_total = sum(primary.get(c, 0) for c in CLEAR_FRAMES)
    for code, fname in CLEAR_FRAMES.items():
        n = primary.get(code, 0)
        bar = '#' * (n * 30 // max(clear_total, 1))
        print(f"  {code}. {fname:<48} {n:>5} ({pct(n, clear_total)}) {bar}")


print("=" * 60)
print("STEP 1 — BUILDING WORKING SUBSETS")
print("=" * 60)

with open(X_MERGED, encoding='utf-8') as f:
    x_all = list(csv.DictReader(f))

with open(REDDIT_FILE, encoding='utf-8') as f:
    reddit_all = list(csv.DictReader(f))

x_clear      = [r for r in x_all if r['primary_frame_code'] != '7']
x_lebanon    = [r for r in x_all if r['lebanon_centered'] == 'yes']
x_main       = [r for r in x_all if r['primary_frame_code'] != '7'
                                  and r['lebanon_centered'] == 'yes']
reddit_clear = [r for r in reddit_all if r['primary_frame_code'] != '7']

print(f"  X — all records                    : {len(x_all):>6}")
print(f"  X — clear-frame only               : {len(x_clear):>6}")
print(f"  X — Lebanon-centered only          : {len(x_lebanon):>6}")
print(f"  X — Lebanon-centered + clear-frame : {len(x_main):>6}  <- MAIN X SUBSET")
print(f"  Reddit — clear-frame               : {len(reddit_clear):>6}")

for path, rows in [
    ("subset_x_clear.csv",      x_clear),
    ("subset_x_lebanon.csv",    x_lebanon),
    ("subset_x_main.csv",       x_main),
    ("subset_reddit_clear.csv", reddit_clear),
]:
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
print("\n  Subset files saved.")


print("\n" + "=" * 60)
print("STEP 2 — MAIN X ANALYSIS")
print("  Subset: Lebanon-centered + clear-frame")
print("=" * 60)

frame_table(x_main, "X — Lebanon-centered + clear-frame (MAIN SUBSET)")

en = [r for r in x_main if r['language'] == 'english']
ar = [r for r in x_main if r['language'] == 'arabic']
print(f"\n  Language split: English {len(en)} | Arabic {len(ar)}")

frame_table(en, "X MAIN — English only")
frame_table(ar, "X MAIN — Arabic only")

print(f"\n{'-'*60}")
print("  Account type (X main subset)")
print(f"{'-'*60}")
acct  = Counter(r['account_type'] for r in x_main)
total = len(x_main)
for k, n in acct.most_common():
    print(f"  {k:<20} {n:>5} ({pct(n, total)})")


print("\n" + "=" * 60)
print("STEP 3 — REDDIT ANALYSIS")
print("=" * 60)

frame_table(reddit_clear, "Reddit — clear-frame records")

r_posts    = [r for r in reddit_clear if r['kind'] == 'post']
r_comments = [r for r in reddit_clear if r['kind'] == 'comment']
print(f"\n  Posts: {len(r_posts)} | Comments: {len(r_comments)}")
frame_table(r_posts,    "Reddit — posts only")
frame_table(r_comments, "Reddit — comments only")


print("\n" + "=" * 60)
print("STEP 4 — PLATFORM COMPARISON")
print("  Reddit clear-frame  vs  X main subset")
print("=" * 60)

print(f"\n  {'Frame':<48} {'Reddit':>8} {'X':>8}")
print(f"  {'-'*48} {'-'*8} {'-'*8}")

reddit_primary = Counter(r['primary_frame_code'] for r in reddit_clear)
x_primary      = Counter(r['primary_frame_code'] for r in x_main)
r_total        = len(reddit_clear)
x_total        = len(x_main)

for code, fname in CLEAR_FRAMES.items():
    rn = reddit_primary.get(code, 0)
    xn = x_primary.get(code, 0)
    print(f"  {code}. {fname:<46} {pct(rn,r_total):>8} {pct(xn,x_total):>8}")


print("\n" + "=" * 60)
print("STEP 5 — TEMPORAL ANALYSIS (X main subset by year)")
print("=" * 60)

def get_year(r):
    try: return r['date'][:4]
    except: return 'unknown'

years = sorted(set(get_year(r) for r in x_main if get_year(r) != 'unknown'))
print(f"\n  {'Year':<6}", end='')
for code in CLEAR_FRAMES:
    print(f"  {code:>6}", end='')
print(f"  {'Total':>6}")
print(f"  {'-'*6}", end='')
for _ in CLEAR_FRAMES:
    print(f"  {'-'*6}", end='')
print(f"  {'-'*6}")

for yr in years:
    yr_records = [r for r in x_main if get_year(r) == yr]
    yr_primary = Counter(r['primary_frame_code'] for r in yr_records)
    yr_total   = len(yr_records)
    print(f"  {yr:<6}", end='')
    for code in CLEAR_FRAMES:
        n = yr_primary.get(code, 0)
        print(f"  {pct(n, yr_total):>6}", end='')
    print(f"  {yr_total:>6}")

print("\n  Frame codes: 1=Justice  2=StateFailure  3=Grief  4=Anniversary  5=Hopelessness  6=MemFatigue")

print("\n" + "=" * 60)
print("ANALYSIS COMPLETE")
print("=" * 60)
