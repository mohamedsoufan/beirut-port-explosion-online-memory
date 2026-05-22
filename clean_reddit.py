import json
import csv
from pathlib import Path

JSONL_FILE = "reddit_raw.jsonl"
OUTPUT_FILE = "cleaned.csv"

ARABIC_CHARS = set('ابتثجحخدذرزسشصضطظعغفقكلمنهويءآأإةىؤئ')

RELEVANCE_KEYWORDS = [
    'beirut', 'blast', 'explosion', 'august 4', '4 august', 'ammonium',
    'nitrate', 'port explosion', 'justice for beirut', 'hangar',
    'انفجار', 'مرفأ', 'مرفئ', 'بيروت', 'آب', 'نيترات', 'أمونيوم',
    'العدالة', 'ضحايا'
]

def detect_language(text):
    arabic_chars = sum(1 for c in text if c in ARABIC_CHARS)
    ratio = arabic_chars / max(len(text), 1)
    if ratio > 0.3:
        return 'arabic'
    if ratio > 0.05:
        return 'mixed'
    return 'english'

def is_relevant(text):
    text_lower = text.lower()
    return any(k in text_lower for k in RELEVANCE_KEYWORDS)

# Pass 1: load all records, deduplicate, collect relevant post IDs
all_rows = []
seen_ids = set()
stats = {'total': 0, 'duplicates': 0, 'empty': 0, 'irrelevant_posts': 0, 'kept': 0}
relevant_post_ids = set()

with open(JSONL_FILE, encoding='utf-8') as f:
    for line in f:
        row = json.loads(line)
        stats['total'] += 1

        rid = row.get('id', '')
        if rid in seen_ids:
            stats['duplicates'] += 1
            continue
        seen_ids.add(rid)

        title = row.get('title', '') or ''
        body = row.get('body', '') or ''
        full_text = (title + ' ' + body).strip()

        if not full_text or full_text in ('[deleted]', '[removed]', '[deleted] [removed]'):
            continue

        row['_title'] = title
        row['_body'] = body
        row['_full_text'] = full_text
        all_rows.append(row)

        if row.get('kind') == 'post':
            relevant_post_ids.add(rid)

# Pass 2: keep all posts + all comments linked to relevant posts
records = []
for row in all_rows:
    kind = row.get('kind', '')
    full_text = row['_full_text']

    if kind == 'post':
        if not is_relevant(full_text):
            stats['irrelevant_posts'] += 1
            relevant_post_ids.discard(row.get('id', ''))
            continue
    elif kind == 'comment':
        if row.get('postId', '') not in relevant_post_ids:
            continue
        if not row['_body'].strip() or row['_body'].strip() in ('[deleted]', '[removed]'):
            stats['empty'] = stats.get('empty', 0) + 1
            continue

    stats['kept'] += 1
    records.append({
        'id':       row.get('id', ''),
        'kind':     kind,
        'date':     row.get('created_utc', ''),
        'subreddit':row.get('subreddit', ''),
        'query':    row.get('query', ''),
        'author':   row.get('author', ''),
        'score':    row.get('score', 0),
        'title':    row['_title'],
        'body':     row['_body'],
        'text':     full_text[:2000],
        'language': detect_language(full_text),
        'url':      row.get('url', ''),
        'post_id':  row.get('postId', row.get('id', '')),
    })

with open(OUTPUT_FILE, 'w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=records[0].keys())
    writer.writeheader()
    writer.writerows(records)

posts_kept    = sum(1 for r in records if r['kind'] == 'post')
comments_kept = sum(1 for r in records if r['kind'] == 'comment')

print(f"Total records processed : {stats['total']}")
print(f"Duplicates removed      : {stats['duplicates']}")
print(f"Irrelevant posts removed: {stats['irrelevant_posts']}")
print(f"Kept                    : {stats['kept']} ({posts_kept} posts, {comments_kept} comments)")
print(f"Saved to {OUTPUT_FILE}")
