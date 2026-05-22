import csv
import sys
import io
import random
from collections import Counter

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
random.seed(42)

X_MAIN  = "subset_x_main.csv"
REDDIT  = "subset_reddit_clear.csv"
OUT_TXT = "final_results.txt"
OUT_EX  = "representative_examples.csv"

FRAMES = {
    '1': 'Unresolved justice / impunity',
    '2': 'State failure / corruption / collapse',
    '3': 'Personal grief / trauma / loss',
    '4': 'Anniversary remembrance / symbolic memory',
    '5': 'Loss of future / emigration / hopelessness',
    '6': 'Memory fatigue / forgetting / performative remembrance',
}

WAR_PRIMARY = [
    'israel just bombed', 'idf strike', 'israeli airstrike', 'israeli attack',
    'israeli occupation', 'israel is causing', 'israel bombed central beirut',
    'breaking: israel', 'israeli forces', 'israeli warplanes',
    'قصف إسرائيلي', 'الغارة الإسرائيلية', 'اسرائيل قصفت',
    'القصف الاسرائيلي', 'سلاح الجو الإسرائيلي',
]

WAR_SOFT = [
    'israel', 'war', 'idf', 'occupation', 'invasion', 'displaced',
    'إسرائيل', 'حرب', 'احتلال', 'نازح', 'غزة', 'gaza',
]

BLAST_ANCHOR = [
    'beirut blast', 'beirut explosion', 'port explosion', 'august 4',
    'انفجار مرفأ', 'انفجار المرفأ', 'انفجار بيروت', '4 آب', '٤ آب',
    'ammonium', 'نيترات', 'عنبر', 'hangar',
    'justice for beirut', 'العدالة لبيروت',
    'بيطار', 'bitar', 'tarek bitar', 'طارق البيطار',
]

def is_war_primary(text):
    tl = text.lower()
    return any(p in tl for p in WAR_PRIMARY)

def is_war_soft(text):
    tl = text.lower()
    return any(p in tl for p in WAR_SOFT)

def is_blast_centered(text):
    tl = text.lower()
    return any(a in tl for a in BLAST_ANCHOR)

def engagement(r):
    try:
        return (int(r.get('likeCount') or r.get('score') or 0) +
                int(r.get('retweetCount') or 0) * 2)
    except:
        return 0

def clean_text(r):
    return (r.get('text') or r.get('body') or '').replace('\n', ' ').strip()

def load(path):
    with open(path, encoding='utf-8') as f:
        return list(csv.DictReader(f))

x    = load(X_MAIN)
rd   = load(REDDIT)
both = x + rd

assert all(r['primary_frame_code'] != '7' for r in x),  "X subset contains frame 7"
assert all(r['primary_frame_code'] != '7' for r in rd), "Reddit subset contains frame 7"
assert all(r['lebanon_centered'] == 'yes' for r in x),  "X subset contains non-Lebanon records"

total_both = len(both)
total_x    = len(x)
total_rd   = len(rd)
x_en       = [r for r in x if r['language'] == 'english']
x_ar       = [r for r in x if r['language'] == 'arabic']

lines = []
def out(s=''):
    lines.append(s)
    print(s)

out("=" * 65)
out("FINAL RESULTS — Beirut Explosion Online Memory Study")
out("=" * 65)

out("\n-- DENOMINATOR VERIFICATION --")
out(f"  X main subset   : {total_x} records (Lebanon-centered, clear-frame)")
out(f"  Reddit subset   : {total_rd} records (r/Lebanon, clear-frame)")
out(f"  Combined total  : {total_both} records")
out(f"  X English       : {len(x_en)}")
out(f"  X Arabic        : {len(x_ar)}")

out("\n-- HEADLINE TABLE --")
out(f"  {'Finding':<45} {'Result':>8}")
out(f"  {'-'*45} {'-'*8}")

rows_headline = [
    ("Overall: Justice + State failure",   both, None),
    ("Overall: Personal grief",            both, '3'),
    ("Reddit:  Justice + State failure",   rd,   None),
    ("X:       Justice + State failure",   x,    None),
    ("X EN:    Justice + State failure",   x_en, None),
    ("X AR:    Justice + State failure",   x_ar, None),
]

for label, recs, single_frame in rows_headline:
    c = Counter(r['primary_frame_code'] for r in recs)
    t = len(recs)
    n = c.get(single_frame, 0) if single_frame else c.get('1', 0) + c.get('2', 0)
    out(f"  {label:<45} {100*n//t:>7}%")

out("\n-- FULL FRAME DISTRIBUTION (combined, clear-frame, Lebanon-centered) --")
out(f"  n = {total_both}")
out(f"  {'Frame':<50} {'n':>6}  {'%':>5}  Bar")
out(f"  {'-'*50} {'-'*6}  {'-'*5}  {'-'*20}")
c_both = Counter(r['primary_frame_code'] for r in both)
for code, label in FRAMES.items():
    n   = c_both.get(code, 0)
    pct = 100 * n // total_both
    bar = '#' * (pct // 3)
    out(f"  {code}. {label:<48} {n:>6}  {pct:>4}%  {bar}")

out("\n" + "=" * 65)
out("REPRESENTATIVE EXAMPLES — 10 per frame (blast-centered, clean)")
out("=" * 65)

example_rows = []

for code in FRAMES:
    label = FRAMES[code]
    pool  = [r for r in both if r['primary_frame_code'] == code]

    tier1 = [r for r in pool
             if is_blast_centered(clean_text(r))
             and not is_war_primary(clean_text(r))
             and not is_war_soft(clean_text(r))]

    tier2 = [r for r in pool
             if is_blast_centered(clean_text(r))
             and not is_war_primary(clean_text(r))
             and is_war_soft(clean_text(r))]

    tier3 = [r for r in pool if is_war_primary(clean_text(r))]

    out(f"\n{'-'*65}")
    out(f"  FRAME {code}: {label}")
    out(f"  Total: {len(pool)} | Clean: {len(tier1)} | Soft-flag: {len(tier2)} | Contaminated: {len(tier3)}")
    out(f"{'-'*65}")

    t1_sorted = sorted(tier1, key=engagement, reverse=True)[:40]
    sample    = random.sample(t1_sorted, min(10, len(t1_sorted)))
    if len(sample) < 10:
        gap    = 10 - len(sample)
        sample += sorted(tier2, key=engagement, reverse=True)[:gap]
    sample = sorted(sample, key=engagement, reverse=True)

    for i, r in enumerate(sample, 1):
        text  = clean_text(r)
        src   = r.get('platform', 'Reddit')
        lang  = r.get('language', 'en')
        eng   = engagement(r)
        flag  = ' [SOFT WAR MENTION]' if (r in tier2) else ''
        short = text[:300] + '...' if len(text) > 300 else text
        out(f"\n  [{i}] {src} | {lang} | engagement={eng}{flag}")
        out(f"  {short}")
        example_rows.append({
            'frame_code':        code,
            'frame_label':       label,
            'rank':              i,
            'platform':          src,
            'language':          lang,
            'engagement':        eng,
            'contamination_flag':'soft_war' if r in tier2 else 'clean',
            'text':              text[:500],
            'url':               r.get('url', ''),
        })

    if tier3:
        out(f"\n  [CONTAMINATED — do not quote] {len(tier3)} posts")
        for r in sorted(tier3, key=engagement, reverse=True)[:3]:
            out(f"    [{engagement(r)}] {clean_text(r)[:150]}...")

with open(OUT_EX, 'w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=example_rows[0].keys())
    writer.writeheader()
    writer.writerows(example_rows)

with open(OUT_TXT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))

out(f"\n{'='*65}")
out(f"Saved: {OUT_TXT}")
out(f"Saved: {OUT_EX}")
out(f"{'='*65}")
