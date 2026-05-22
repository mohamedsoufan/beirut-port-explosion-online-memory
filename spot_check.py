import csv
import random

random.seed(77)

def load(path):
    with open(path, encoding='utf-8') as f:
        return list(csv.DictReader(f))

x  = load("subset_x_main.csv")
rd = load("subset_reddit_clear.csv")

x_sample  = random.sample(x,  30)
rd_sample = random.sample(rd, 20)

rows = []
for r in x_sample:
    rows.append({
        'source':             'X',
        'language':           r.get('language', ''),
        'primary_frame_code': r['primary_frame_code'],
        'text':               (r.get('text') or '').replace('\n', ' ').strip()[:400],
        'your_code':          '',
        'match':              '',
        'note':               '',
    })

for r in rd_sample:
    rows.append({
        'source':             'Reddit',
        'language':           r.get('language', 'english'),
        'primary_frame_code': r['primary_frame_code'],
        'text':               (r.get('body') or r.get('text') or '').replace('\n', ' ').strip()[:400],
        'your_code':          '',
        'match':              '',
        'note':               '',
    })

random.shuffle(rows)

for i, r in enumerate(rows, 1):
    r['#'] = i

fieldnames = ['#', 'source', 'language', 'primary_frame_code', 'text', 'your_code', 'match', 'note']

with open("spot_check.csv", 'w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print(f"Saved spot_check.csv — {len(rows)} records")
print()
print("Frame codes:")
print("  1 = Unresolved justice / impunity")
print("  2 = State failure / corruption / collapse")
print("  3 = Personal grief / trauma / loss")
print("  4 = Anniversary remembrance / symbolic memory")
print("  5 = Loss of future / emigration / hopelessness")
print("  6 = Memory fatigue / forgetting / performative remembrance")
