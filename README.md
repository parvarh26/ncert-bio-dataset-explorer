# NCERT Biology Dataset Explorer (`RAGUnderPressure` - Tasks 02, 03 & 04)

Verification, cleaning, and TF-IDF retrieval scripts in **Python 3.12.10** for the `ncert-bio-v1` collection (`32` PDFs, `480` physical pages, and `480` unique Page IDs) against `data/manifest.json` and `data/pages.jsonl`.

> **Note:** No PDFs, extracted `.jsonl` files, indexes, or textbook content are committed to this repository. Supply your own local paths to `RAGUnderPressure` and `NCERT_RAG_DATA/`.

## Setup

```bash
python3 --version  # Python 3.12.10
pip install -r requirements.txt
```

## Task 02 - Dataset Verification

```bash
python explore_dataset.py \
  --manifest /path/to/RAGUnderPressure/data/manifest.json \
  --pages /path/to/RAGUnderPressure/data/pages.jsonl \
  --data-root /path/to/parent-of-NCERT_RAG_DATA \
  --verify-sha256
```

## Task 03 - Baseline Extraction, Cleaning & Validation

Run from your `RAGUnderPressure/` folder (adjust `--dataset-root` if `NCERT_RAG_DATA/` lives elsewhere):

```bash
# 1. Baseline extraction (unchanged starter script)
python scripts/extract_pages.py \
  --dataset-root /path/to/NCERT_RAG_DATA \
  --output generated/task03-baseline.jsonl

# 2. Validate baseline passages
python scripts/validate_retrieval.py --passages generated/task03-baseline.jsonl

# 3. Clean running headers/footers, faux-bold duplicate echoes, and soft line wraps
python /path/to/ncert-bio-dataset-explorer/clean_passages.py \
  --input generated/task03-baseline.jsonl \
  --output generated/task03-improved.jsonl \
  --manifest data/manifest.json

# 4. Validate cleaned passages
python scripts/validate_retrieval.py --passages generated/task03-improved.jsonl
```

## Task 04 - TF-IDF & Cosine Similarity Retrieval

```bash
# Run unit tests (synthetic practice check, tie-breaking, no-match empty list, JSONL schema)
python -m unittest -v test_retrieve.py

# Practice dataset check (from RAGUnderPressure/)
python /path/to/ncert-bio-dataset-explorer/retrieve.py \
  --passages examples/retrieval/passages-valid.jsonl \
  --questions examples/retrieval/queries.jsonl \
  --k 1 \
  --output generated/practice-results.jsonl

python scripts/validate_retrieval.py \
  --passages examples/retrieval/passages-valid.jsonl \
  --results generated/practice-results.jsonl

# Full NCERT Biology corpus search (480 Task 03 cleaned passages, top K = 3)
python /path/to/ncert-bio-dataset-explorer/retrieve.py \
  --passages generated/task03-improved.jsonl \
  --questions generated/task04-questions.jsonl \
  --k 3 \
  --output generated/task04-results.jsonl

python scripts/validate_retrieval.py \
  --passages generated/task03-improved.jsonl \
  --results generated/task04-results.jsonl
```
