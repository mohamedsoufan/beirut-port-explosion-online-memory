import csv
import sys
import io
import random
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

X_MAIN = "subset_x_main.csv"
REDDIT = "subset_reddit_clear.csv"

FRAMES = {
    '1': 'Unresolved justice / impunity',
    '2': 'State failure / corruption / collapse',
    '3': 'Personal grief / trauma / loss',
    '4': 'Anniversary remembrance / symbolic memory',
    '5': 'Loss of future / emigration / hopelessness',
    '6': 'Memory fatigue / forgetting / performative remembrance',
}

WAR_TERMS = ['israel', 'war', 'occupation', 'idf', 'invasion',
             'إسرائيل', 'حرب', 'احتلال', 'غزة', 'gaza']

def load(path):
    with open(path, encoding='utf-8') as f:
        return list(csv.DictReader(f))

def year(r):
    try: return r['date'][:4]
    except: return ''

def is_war(r):
    return any(t in r.get('text', '').lower() for t in WAR_TERMS)

def frame_dist(records, title, n_label=None):
    total      = len(records)
    c          = Counter(r['primary_frame_code'] for r in records)
    clear_total= sum(c.get(k, 0) for k in FRAMES)
    print(f"\n{'='*62}")
    print(f"  {title}")
    print(f"  n = {total}{' | ' + n_label if n_label else ''}")
    print(f"{'='*62}")
    print(f"  {'Frame':<48} {'n':>6}  {'%':>5}  Bar")
    print(f"  {'-'*48} {'-'*6}  {'-'*5}  {'-'*20}")
    for code, label in FRAMES.items():
        n   = c.get(code, 0)
        pct = 100 * n // max(clear_total, 1)
        bar = '#' * (pct // 3)
        print(f"  {code}. {label:<46} {n:>6}  {pct:>4}%  {bar}")
    j_sf  = c.get('1', 0) + c.get('2', 0)
    grief = c.get('3', 0)
    print(f"\n  -> Justice + State failure combined : {j_sf} ({100*j_sf//max(clear_total,1)}%)")
    print(f"  -> Personal grief alone             : {grief} ({100*grief//max(clear_total,1)}%)")


x  = load(X_MAIN)
rd = load(REDDIT)
both = x + rd

x_en       = [r for r in x if r['language'] == 'english']
x_ar       = [r for r in x if r['language'] == 'arabic']
x_2025     = [r for r in x if year(r) == '2025']
x_2026_raw = [r for r in x if year(r) == '2026']
x_2026     = [r for r in x_2026_raw if not is_war(r)]

print("\n\n" + "=" * 62)
print("  CORE ANALYSIS — Beirut Explosion Online Memory")
print("=" * 62)

frame_dist(both,
    "1. OVERALL — Lebanon-centered + clear-frame (X + Reddit)",
    f"X={len(x)}, Reddit={len(rd)}")

frame_dist(x,
    "2. X — Lebanon-centered + clear-frame",
    f"EN={len(x_en)}, AR={len(x_ar)}")

rd_posts    = [r for r in rd if r.get('kind') == 'post']
rd_comments = [r for r in rd if r.get('kind') == 'comment']
frame_dist(rd,
    "3. REDDIT — clear-frame",
    f"posts={len(rd_posts)}, comments={len(rd_comments)}")

frame_dist(x_en, "4a. X — English only (Lebanon-centered)")
frame_dist(x_ar, "4b. X — Arabic only (Lebanon-centered)")

frame_dist(x_2025, "5a. TEMPORAL — X 2025 (Lebanon-centered)")
frame_dist(x_2026,
    "5b. TEMPORAL — X 2026 (war/Israel posts excluded)",
    f"excluded={len(x_2026_raw)-len(x_2026)}")

print("\n\n" + "=" * 62)
print("  CORE ANALYSIS COMPLETE")
print("=" * 62)
