# Online Remembrance of the Beirut Port Explosion

Replication code for: *Online Remembrance of the Beirut Port Explosion: Unresolved Justice and State Failure in Reddit and X Discourse*

## Overview

This repository contains the data processing and analysis pipeline for a study examining how the 2020 Beirut port explosion is remembered in Lebanon-centered online discourse on X (formerly Twitter) and Reddit. The study analyzes 7,191 records collected between August 2024 and May 2026, classified into six memory frames using LLM-assisted coding.

**Main finding:** Unresolved justice and state failure together account for 71.7% of the corpus; personal grief accounts for 11.8%.

## Pipeline

Run scripts in the following order:

| Script | Input | Output | Description |
|---|---|---|---|
| `clean_reddit.py` | `reddit_raw.jsonl` | `cleaned.csv` | Clean and filter Reddit data |
| `classify_reddit.py` | `cleaned.csv` | `claude_labels.csv` | Classify Reddit records |
| `clean_x_english.py` | `x_english_raw.jsonl` | `x_english_recent.csv` | Clean English X data |
| `clean_x_arabic.py` | `x_arabic_raw.jsonl` | `x_arabic_cleaned.csv` | Clean Arabic X data |
| `classify_x.py` | cleaned X files | labeled X files | Classify X records |
| `merge_x.py` | labeled X files | `x_merged.csv` | Merge English + Arabic X |
| `analysis.py` | merged files | subset CSVs | Build analytical subsets |
| `core_analysis.py` | subset CSVs | — | Core frame distribution analysis |
| `temporal_check.py` | `subset_x_main.csv` | — | Temporal and war-contamination check |
| `final_results.py` | subset CSVs | `final_results.txt`, `representative_examples.csv` | Final results and examples |
| `spot_check.py` | subset CSVs | `spot_check.csv` | Generate manual validation sample |

## Requirements

```
pip install -r requirements.txt
```

An [Anthropic API key](https://console.anthropic.com/) is required for `classify_reddit.py` and `classify_x.py`. Set it as an environment variable:

```
export ANTHROPIC_API_KEY=your_key_here
```

## Data

Raw data files (`reddit_raw.jsonl`, `x_english_raw.jsonl`, `x_arabic_raw.jsonl`) are not included in this repository. Data were collected from Reddit (r/Lebanon) and X using the [Apify](https://apify.com/) scraping infrastructure.

## Classification model

Frame labels were assigned using `claude-haiku-4-5-20251001`. Both Reddit and X classification scripts support checkpoint-based resumption, so interrupted runs can be restarted without reprocessing completed records.

## Memory frames

| Code | Label |
|---|---|
| 1 | Unresolved justice / impunity |
| 2 | State failure / corruption / collapse |
| 3 | Personal grief / trauma / loss |
| 4 | Anniversary remembrance / symbolic memory |
| 5 | Loss of future / emigration / hopelessness |
| 6 | Memory fatigue / forgetting / performative remembrance |
| 7 | Other / unclear (excluded from main analysis) |
