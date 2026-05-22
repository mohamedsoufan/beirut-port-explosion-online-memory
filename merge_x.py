import csv
from collections import Counter

EN_FILE  = "x_english_labeled.csv"
AR_FILE  = "x_arabic_labeled.csv"
OUT_FILE = "x_merged.csv"

with open(EN_FILE, encoding='utf-8') as f:
    en_records = list(csv.DictReader(f))

with open(AR_FILE, encoding='utf-8') as f:
    ar_records = list(csv.DictReader(f))

seen_ids = set()
merged   = []
dupes    = 0

for row in en_records + ar_records:
    rid = row.get('id', '')
    if rid in seen_ids:
        dupes += 1
        continue
    seen_ids.add(rid)
    merged.append(row)

fieldnames = list(merged[0].keys())
with open(OUT_FILE, 'w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(merged)

total = len(merged)

FRAMES = {
    '1': 'Unresolved justice / impunity',
    '2': 'State failure / corruption / collapse',
    '3': 'Personal grief / trauma / loss',
    '4': 'Anniversary remembrance / symbolic memory',
    '5': 'Loss of future / emigration / hopelessness',
    '6': 'Memory fatigue / forgetting / performative remembrance',
    '7': 'Other / unclear'
}

primary = Counter(r['primary_frame_code'] for r in merged)
lc      = Counter(r['lebanon_centered'] for r in merged)
acct    = Counter(r['account_type'] for r in merged)
lang    = Counter(r['language'] for r in merged)

print("=" * 55)
print("MERGED X DATASET SUMMARY")
print("=" * 55)
print(f"English records    : {len(en_records)}")
print(f"Arabic records     : {len(ar_records)}")
print(f"Cross-dupes removed: {dupes}")
print(f"Total merged       : {total}")
print()
print("Language split:")
for k, n in lang.most_common():
    print(f"  {k:<10} {n:>6} ({100*n//total}%)")
print()
print("Memory frames (combined):")
for code, label in FRAMES.items():
    n = primary.get(code, 0)
    bar = '#' * (n // 50)
    print(f"  {code}. {label:<48} {n:>5} ({100*n//total}%) {bar}")
print()
print("Lebanon-centered:")
for k, n in lc.most_common():
    print(f"  {k:<12} {n:>6} ({100*n//total}%)")
print()
print("Account type:")
for k, n in acct.most_common():
    print(f"  {k:<15} {n:>6} ({100*n//total}%)")
print()
print(f"Saved to {OUT_FILE}")
