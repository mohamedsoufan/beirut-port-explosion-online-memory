import anthropic
import csv
import json
import time
import re
import sys
from pathlib import Path
from collections import Counter

sys.stdout.reconfigure(line_buffering=True)

# Usage:
#   python classify_x.py x_english_recent.csv x_english_labeled.csv english
#   python classify_x.py x_arabic_cleaned.csv x_arabic_labeled.csv arabic

if len(sys.argv) == 4:
    INPUT_FILE  = sys.argv[1]
    OUTPUT_FILE = sys.argv[2]
    LANGUAGE    = sys.argv[3]
else:
    INPUT_FILE  = "x_english_recent.csv"
    OUTPUT_FILE = "x_english_labeled.csv"
    LANGUAGE    = "english"

CHECKPOINT_FILE = f"classify_x_checkpoint_{LANGUAGE}.json"

FRAMES = {
    "1": "Unresolved justice / impunity",
    "2": "State failure / corruption / collapse",
    "3": "Personal grief / trauma / loss",
    "4": "Anniversary remembrance / symbolic memory",
    "5": "Loss of future / emigration / hopelessness",
    "6": "Memory fatigue / forgetting / performative remembrance",
    "7": "Other / unclear"
}

LEBANON_CENTERED = {
    "yes":     "Lebanon-centered",
    "no":      "Not Lebanon-centered",
    "unclear": "Unclear"
}

ACCOUNT_TYPES = {
    "ordinary":     "Ordinary user",
    "media":        "Media / journalist",
    "ngo-activist": "NGO / activist",
    "political":    "Political / government",
    "unclear":      "Unclear"
}

SYSTEM_PROMPT = """You are a research assistant classifying tweets about the 2020 Beirut port explosion for an academic study on digital memory.

For each tweet, assign ALL of the following:

A) MEMORY FRAME (primary + optional secondary)
1 = Unresolved justice / impunity — accountability, investigation, punishment, absence of consequences
2 = State failure / corruption / collapse — corruption, failed institutions, political dysfunction, nothing changed
3 = Personal grief / trauma / loss — mourning, fear, death, injury, personal memory, emotional pain
4 = Anniversary remembrance / symbolic memory — "never forget", tributes, candles, anniversary language
5 = Loss of future / emigration / hopelessness — leaving Lebanon, no future, loss of hope
6 = Memory fatigue / forgetting / performative remembrance — attention fades, only remember once a year, empty ritual
7 = Other / unclear — mentions explosion but does not clearly fit the above

B) LEBANON-CENTERED
yes     = Post is written from a Lebanese perspective, focuses on Lebanese society, victims, or actors
no      = International/outsider perspective, using Beirut as a reference point for another argument
unclear = Cannot determine

C) ACCOUNT TYPE (infer from username + tweet content)
ordinary     = Regular individual user
media        = Journalist, news outlet, reporter
ngo-activist = NGO, human rights org, civil society, activist group
political    = Politician, political party, government official
unclear      = Cannot determine

Rules:
- Works in both English and Arabic — classify based on meaning.
- For account type, the username is provided — use it as a strong signal.
- Respond ONLY with valid JSON, exactly this format:

{"primary": "2", "secondary": "1", "lebanon_centered": "yes", "account_type": "ordinary"}

If no secondary frame applies use null:
{"primary": "2", "secondary": null, "lebanon_centered": "yes", "account_type": "ordinary"}"""


def extract_username(url):
    match = re.search(r'x\.com/([^/]+)/', url or '')
    return match.group(1) if match else ''


def classify_tweet(client, text, username):
    prompt = f"Username: @{username}\n\nTweet:\n{text[:1200]}"
    delays = [5, 15, 30, 60]
    for attempt, delay in enumerate(delays + [None]):
        try:
            response = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=80,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}]
            )
            raw = response.content[0].text.strip()
            start, end = raw.find('{'), raw.rfind('}')
            if start == -1 or end == -1:
                return '7', None, 'unclear', 'unclear'
            result = json.loads(raw[start:end + 1])

            primary   = str(result.get('primary', '7'))
            secondary = result.get('secondary')
            secondary = str(secondary) if secondary else None
            lc        = result.get('lebanon_centered', 'unclear').lower()
            acct      = result.get('account_type', 'unclear').lower()

            if primary not in FRAMES:                  primary = '7'
            if secondary and secondary not in FRAMES:  secondary = None
            if lc not in LEBANON_CENTERED:             lc = 'unclear'
            if acct not in ACCOUNT_TYPES:              acct = 'unclear'

            return primary, secondary, lc, acct

        except Exception as e:
            err = str(e)
            if '529' in err or 'overloaded' in err.lower():
                if delay is not None:
                    print(f"  API overloaded — retrying in {delay}s...", flush=True)
                    time.sleep(delay)
                    continue
            print(f"  Error: {e}", flush=True)
            return '7', None, 'unclear', 'unclear'
    return '7', None, 'unclear', 'unclear'


checkpoint = {}
if Path(CHECKPOINT_FILE).exists():
    with open(CHECKPOINT_FILE, encoding='utf-8') as f:
        checkpoint = json.load(f)
    print(f"Resuming from checkpoint ({len(checkpoint)} already classified)")

client = anthropic.Anthropic()

with open(INPUT_FILE, encoding='utf-8') as f:
    records = list(csv.DictReader(f))

total = len(records)
print(f"Classifying {total} {LANGUAGE} X posts...\n")

results = []
for i, row in enumerate(records):
    rid = row['id']

    if rid in checkpoint:
        primary, secondary, lc, acct = checkpoint[rid]
    else:
        username = extract_username(row.get('url', ''))
        text     = row.get('text', '')
        primary, secondary, lc, acct = classify_tweet(client, text, username)
        checkpoint[rid] = [primary, secondary, lc, acct]
        time.sleep(0.05)

    if (i + 1) % 50 == 0:
        with open(CHECKPOINT_FILE, 'w', encoding='utf-8') as f:
            json.dump(checkpoint, f)
        print(f"  {i + 1} / {total} classified...", flush=True)

    row['primary_frame_code']    = primary
    row['primary_frame_label']   = FRAMES.get(primary, 'Other / unclear')
    row['secondary_frame_code']  = secondary or ''
    row['secondary_frame_label'] = FRAMES.get(secondary, '') if secondary else ''
    row['lebanon_centered']      = lc
    row['account_type']          = acct
    results.append(row)

with open(CHECKPOINT_FILE, 'w', encoding='utf-8') as f:
    json.dump(checkpoint, f)

fieldnames = list(results[0].keys())
with open(OUTPUT_FILE, 'w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

print(f"\nDone. {total} posts classified.")
print(f"Saved to {OUTPUT_FILE}")

primary_dist = Counter(r['primary_frame_code'] for r in results)
lc_dist      = Counter(r['lebanon_centered'] for r in results)
acct_dist    = Counter(r['account_type'] for r in results)

print("\nMemory frame distribution:")
for code, label in FRAMES.items():
    n = primary_dist.get(code, 0)
    print(f"  {code}. {label:<48} {n:>5} ({100*n//total}%)")

print("\nLebanon-centered:")
for k, label in LEBANON_CENTERED.items():
    n = lc_dist.get(k, 0)
    print(f"  {label:<30} {n:>5} ({100*n//total}%)")

print("\nAccount type:")
for k, label in ACCOUNT_TYPES.items():
    n = acct_dist.get(k, 0)
    print(f"  {label:<30} {n:>5} ({100*n//total}%)")
