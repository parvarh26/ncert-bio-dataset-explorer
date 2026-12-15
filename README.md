# NCERT Biology Dataset Explorer (`RAGUnderPressure` — Task 02)

Verification script in **Python 3.12.10** for checking the `ncert-bio-v1` collection (`32` PDFs, `480` physical pages, and `480` unique Page IDs) against `data/manifest.json` and `data/pages.jsonl`.

> **Note:** No PDFs or textbook content are committed to this repository. Supply your own local paths to `data/manifest.json`, `data/pages.jsonl`, and the parent directory containing `NCERT_RAG_DATA/`.

## Setup

```bash
python3 --version  # Python 3.12.10
pip install -r requirements.txt
```

## Run

Run against your local `NCERT_RAG_DATA` parent directory and the `RAGUnderPressure/data/` files:

```bash
python explore_dataset.py \
  --manifest /path/to/RAGUnderPressure/data/manifest.json \
  --pages /path/to/RAGUnderPressure/data/pages.jsonl \
  --data-root /path/to/parent-of-NCERT_RAG_DATA \
  --verify-sha256
```

Test missing-file reporting by pointing `--data-root` at an empty folder:

```bash
mkdir -p /tmp/empty_root
python explore_dataset.py \
  --manifest /path/to/RAGUnderPressure/data/manifest.json \
  --pages /path/to/RAGUnderPressure/data/pages.jsonl \
  --data-root /tmp/empty_root
```
