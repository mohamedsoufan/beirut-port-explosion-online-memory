import json
import csv
import re
from datetime import datetime
from collections import Counter

INPUT_FILE  = "x_arabic_raw.jsonl"
OUTPUT_FILE = "x_arabic_cleaned.csv"

CUT_ALL = datetime(2020, 8, 4)

ANCHOR_TERMS = [
    'انفجار', 'مرفأ', 'مرفئ', 'بيروت', 'آب', 'نيترات', 'أمونيوم',
    'العدالة', 'ضحايا', 'المرفأ', 'الانفجار',
    'beirut', 'blast', 'explosion', 'august 4', 'port',
]

NOISE_PATTERNS = [
    r'انفجار\s+في\s+(إسرائيل|تل\s*أبيب|أمريكا|باكستان|الهند|أفغانستان)',
    r'(عيد\s*ميلاد|مولود|ولد)\s+في\s+4\s+آب',
]

def parse_date(s):
    try:
        return datetime.strptime(s, '%a %b %d %H:%M:%S +0000 %Y')
    except:
        return None

def normalize_text(text):
    text = re.sub(r'http\S+', '', text)
    text = re.sub(r'@\w+', '', text)
    text = re.sub(r'\s+', ' ', text).strip().lower()
    return text

def is_relevant(text):
    tl = text.lower()
    return any(term in tl for term in ANCHOR_TERMS)

def is_noise(text):
    for pat in NOISE_PATTERNS:
        if re.search(pat, text):
            return True
    return False

# Pass 1: load, deduplicate by ID
raw = []
seen_ids = set()
stats = {'total': 0, 'dupes_id': 0, 'pre_blast': 0,
         'irrelevant': 0, 'noise': 0, 'kept': 0}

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
        if not text.strip():
            continue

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

rows = [{
    'id':           r.get('id', ''),
    'date':         r['_dt'].strftime('%Y-%m-%d'),
    'text':         r.get('text', ''),
    'url':          r.get('url', ''),
    'likeCount':    r.get('likeCount', 0),
    'retweetCount': r.get('retweetCount', 0),
    'replyCount':   r.get('replyCount', 0),
    'quoteCount':   r.get('quoteCount', 0),
    'isRetweet':    r.get('isRetweet', False),
    'isQuote':      r.get('isQuote', False),
    'platform':     'X',
    'language':     'arabic',
} for r in deduped]

with open(OUTPUT_FILE, 'w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(rows)

print("=" * 50)
print("X ARABIC CLEANING REPORT")
print("=" * 50)
print(f"Total raw records        : {stats['total']}")
print(f"Duplicate IDs removed    : {stats['dupes_id']}")
print(f"Pre-blast removed        : {stats['pre_blast']}")
print(f"Irrelevant removed       : {stats['irrelevant']}")
print(f"Noise patterns removed   : {stats['noise']}")
print(f"Duplicate text removed   : {stats['dupes_text']}")
print(f"-" * 50)
print(f"KEPT                     : {stats['kept']}  ->  {OUTPUT_FILE}")

year_counts = Counter(r['_dt'].year for r in deduped)
print()
print("Posts by year:")
for yr in sorted(year_counts):
    bar = '#' * (year_counts[yr] // 20)
    print(f"  {yr}: {year_counts[yr]:>5}  {bar}")
