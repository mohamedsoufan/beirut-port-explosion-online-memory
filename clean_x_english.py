import json
import csv
import re
from datetime import datetime
from collections import Counter

INPUT_FILE    = "x_english_raw.jsonl"
OUTPUT_FULL   = "x_english_cleaned.csv"
OUTPUT_RECENT = "x_english_recent.csv"

CUT_ALL    = datetime(2020, 8, 4)
CUT_RECENT = datetime(2024, 8, 4)

ANCHOR_TERMS = [
    'beirut', 'بيروت',
    'port explosion', 'port blast',
    'august 4', '4 august',
    'ammonium nitrate',
    'hangar 12',
    'justice for beirut',
    'مرفأ', 'انفجار المرفأ', 'انفجار بيروت',
]

NOISE_PATTERNS = [
    r'\bbeit shemesh\b',
    r'\bafghanistan\b',
    r'\bchina\b',
    r'\btexas\b',
    r'\bindia\b',
    r'\bpakistan\b',
    r'\baugust 4(th)?\s+(birthday|born|happy|celebration|anniversary of [^l])',
]

def parse_date(s):
    try:
        return datetime.strptime(s, '%a %b %d %H:%M:%S +0000 %Y')
    except:
        return None

def normalize_text(text):
    text = re.sub(r'http\S+', '', text)
    text = re.sub(r'\s+', ' ', text).strip().lower()
    return text

def is_relevant(text):
    tl = text.lower()
    return any(term in tl for term in ANCHOR_TERMS)

def is_noise(text):
    tl = text.lower()
    for pat in NOISE_PATTERNS:
        if re.search(pat, tl):
            return True
    return False

# Pass 1: load, parse dates, deduplicate by ID
raw = []
seen_ids = set()
stats = {
    'total': 0, 'dupes_id': 0, 'pre_blast': 0,
    'irrelevant': 0, 'noise': 0, 'kept': 0
}

with open(INPUT_FILE, encoding='utf-8') as f:
    for line in f:
        row = json.loads(line)
        stats['total'] += 1

        rid = row.get('id', '')
        if rid in seen_ids:
            stats['dupes_id'] += 1
            continue
        seen_ids.add(rid)

        dt = parse_date(row.get('createdAt', ''))
        if not dt or dt < CUT_ALL:
            stats['pre_blast'] += 1
            continue

        text = row.get('text', '') or ''
        if not is_relevant(text):
            stats['irrelevant'] += 1
            continue

        if is_noise(text):
            stats['noise'] += 1
            continue

        row['_dt']   = dt
        row['_norm'] = normalize_text(text)
        raw.append(row)

# Pass 2: deduplicate by normalized text (bot/spam detection)
norm_counts = Counter(r['_norm'] for r in raw)
seen_norms  = set()
deduped     = []
dupes_text  = 0

for row in raw:
    norm = row['_norm']
    if norm_counts[norm] > 3:
        if norm in seen_norms:
            dupes_text += 1
            continue
        seen_norms.add(norm)
    deduped.append(row)

stats['dupes_text'] = dupes_text
stats['kept']       = len(deduped)

FIELDS = ['id', 'date', 'text', 'url', 'likeCount', 'retweetCount',
          'replyCount', 'quoteCount', 'isRetweet', 'isQuote', 'platform', 'language']

def make_row(row):
    return {
        'id':           row.get('id', ''),
        'date':         row['_dt'].strftime('%Y-%m-%d'),
        'text':         row.get('text', ''),
        'url':          row.get('url', ''),
        'likeCount':    row.get('likeCount', 0),
        'retweetCount': row.get('retweetCount', 0),
        'replyCount':   row.get('replyCount', 0),
        'quoteCount':   row.get('quoteCount', 0),
        'isRetweet':    row.get('isRetweet', False),
        'isQuote':      row.get('isQuote', False),
        'platform':     'X',
        'language':     'english',
    }

full_rows   = [make_row(r) for r in deduped]
recent_rows = [make_row(r) for r in deduped if r['_dt'] >= CUT_RECENT]

for path, rows in [(OUTPUT_FULL, full_rows), (OUTPUT_RECENT, recent_rows)]:
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

print("=" * 50)
print("X ENGLISH CLEANING REPORT")
print("=" * 50)
print(f"Total raw records          : {stats['total']}")
print(f"Duplicate IDs removed      : {stats['dupes_id']}")
print(f"Pre-blast (< 2020-08-04)   : {stats['pre_blast']}")
print(f"Irrelevant (no anchor)     : {stats['irrelevant']}")
print(f"Noise patterns removed     : {stats['noise']}")
print(f"Duplicate text removed     : {stats['dupes_text']}")
print(f"-" * 50)
print(f"KEPT (full dataset)        : {stats['kept']}  ->  {OUTPUT_FULL}")
print(f"KEPT (recent >= 2024-08-04): {len(recent_rows)}  ->  {OUTPUT_RECENT}")

year_counts = Counter(r['_dt'].year for r in deduped)
print()
print("Posts by year:")
for yr in sorted(year_counts):
    bar = '#' * (year_counts[yr] // 20)
    print(f"  {yr}: {year_counts[yr]:>5}  {bar}")
