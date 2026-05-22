import anthropic
import csv
import json
import time
from pathlib import Path

INPUT_FILE      = "cleaned.csv"
OUTPUT_FILE     = "claude_labels.csv"
CHECKPOINT_FILE = "classify_checkpoint.json"

FRAMES = {
    "1": "Unresolved justice / impunity",
    "2": "State failure / corruption / collapse",
    "3": "Personal grief / trauma / loss",
    "4": "Anniversary remembrance / symbolic memory",
    "5": "Loss of future / emigration / hopelessness",
    "6": "Memory fatigue / forgetting / performative remembrance",
    "7": "Other / unclear"
}

SYSTEM_PROMPT = """You are a research assistant classifying Reddit posts and comments about the 2020 Beirut port explosion for an academic study on digital memory.

Assign each text ONE primary frame and optionally ONE secondary frame:

1 = Unresolved justice / impunity
    Focuses on accountability, investigation, punishment, or the absence of consequences for those responsible.

2 = State failure / corruption / collapse
    Connects the explosion to corruption, failed institutions, political dysfunction, or the idea that nothing has changed.

3 = Personal grief / trauma / loss
    Focuses on mourning, fear, death, injury, personal memory of the day, emotional pain, or survivor experience.

4 = Anniversary remembrance / symbolic memory
    Mainly performs remembrance: "never forget", memorial images, candles, tribute posts, anniversary language.

5 = Loss of future / emigration / hopelessness
    Connects the explosion to wanting to leave Lebanon, having no future, loss of hope, or Lebanon becoming unlivable.

6 = Memory fatigue / forgetting / performative remembrance
    Says people only remember once a year, that attention fades, or that remembrance is symbolic without real action.

7 = Other / unclear
    Mentions the explosion but does not clearly fit the above frames.

Rules:
- Read the full text carefully before deciding.
- Choose the frame that best captures the DOMINANT message.
- Only assign a secondary frame if a second theme is clearly present.
- Works in both English and Arabic — classify based on meaning, not language.
- Respond ONLY with valid JSON, no explanation:

{"primary": "3", "secondary": "1"}

If no secondary frame applies:
{"primary": "3", "secondary": null}"""


def classify_record(client, text, post_title=None, kind='post'):
    if kind == 'comment' and post_title:
        prompt = f"Parent post title: {post_title[:200]}\n\nComment to classify:\n{text[:1200]}"
    else:
        prompt = f"Classify this Reddit text:\n\n{text[:1500]}"
    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=50,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}]
        )
        raw = response.content[0].text.strip()
        start, end = raw.find('{'), raw.rfind('}')
        if start == -1 or end == -1:
            return '7', None
        result = json.loads(raw[start:end + 1])
        primary   = str(result.get('primary', '7'))
        secondary = result.get('secondary')
        secondary = str(secondary) if secondary else None
        if primary not in FRAMES:
            primary = '7'
        if secondary and secondary not in FRAMES:
            secondary = None
        return primary, secondary
    except Exception as e:
        print(f"  Error: {e}")
        return '7', None


checkpoint = {}
if Path(CHECKPOINT_FILE).exists():
    with open(CHECKPOINT_FILE, encoding='utf-8') as f:
        checkpoint = json.load(f)
    print(f"Resuming from checkpoint ({len(checkpoint)} already classified)")

client = anthropic.Anthropic()

with open(INPUT_FILE, encoding='utf-8') as f:
    records = list(csv.DictReader(f))

post_titles = {
    r['id']: r.get('title', '')
    for r in records if r.get('kind') == 'post'
}

total = len(records)
print(f"Classifying {total} records...\n")

results = []
for i, row in enumerate(records):
    rid = row['id']

    if rid in checkpoint:
        primary, secondary = checkpoint[rid]
    else:
        kind       = row.get('kind', 'post')
        text       = row.get('text', '') or (row.get('title', '') + ' ' + row.get('body', ''))
        post_title = post_titles.get(row.get('post_id', ''), '') if kind == 'comment' else None
        primary, secondary = classify_record(client, text, post_title=post_title, kind=kind)
        checkpoint[rid] = [primary, secondary]
        time.sleep(0.05)

    if (i + 1) % 100 == 0:
        with open(CHECKPOINT_FILE, 'w', encoding='utf-8') as f:
            json.dump(checkpoint, f)
        print(f"  {i + 1} / {total} classified...")

    row['primary_frame_code']   = primary
    row['primary_frame_label']  = FRAMES.get(primary, 'Other / unclear')
    row['secondary_frame_code'] = secondary or ''
    row['secondary_frame_label']= FRAMES.get(secondary, '') if secondary else ''
    results.append(row)

with open(CHECKPOINT_FILE, 'w', encoding='utf-8') as f:
    json.dump(checkpoint, f)

fieldnames = list(results[0].keys())
with open(OUTPUT_FILE, 'w', encoding='utf-8', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

print(f"\nDone. {total} records classified.")
print(f"Saved to {OUTPUT_FILE}")
