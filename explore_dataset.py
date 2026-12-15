#!/usr/bin/env python3
"""Explore and verify the NCERT Biology dataset (manifest.json, pages.jsonl, and local PDFs)."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import pymupdf


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify NCERT Biology PDF counts, SHA-256 checksums, and Page ID registry."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("data/manifest.json"),
        help="Path to public data/manifest.json",
    )
    parser.add_argument(
        "--pages",
        type=Path,
        default=Path("data/pages.jsonl"),
        help="Path to public data/pages.jsonl",
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=Path("."),
        help="Directory containing NCERT_RAG_DATA/",
    )
    parser.add_argument(
        "--verify-sha256",
        action="store_true",
        help="Also verify each PDF file SHA-256 against manifest.json",
    )
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    args = parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    documents = manifest["documents"]

    pages_by_doc: dict[str, list[int]] = {}
    all_page_ids: list[str] = []
    with args.pages.open(encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line:
                continue
            entry = json.loads(line)
            all_page_ids.append(entry["page_id"])
            pages_by_doc.setdefault(entry["document_id"], []).append(
                entry["physical_page_number"]
            )

    class_stats: dict[int, dict[str, int]] = {
        11: {"pdfs": 0, "pages": 0},
        12: {"pdfs": 0, "pages": 0},
    }
    problems: list[str] = []

    for doc in documents:
        doc_id = doc["document_id"]
        cls = int(doc["class"])
        expected_pages = int(doc["physical_page_count"])
        pdf_path = args.data_root / doc["relative_path"]

        if not pdf_path.is_file():
            problems.append(f"MISSING PDF [{doc_id}]: {pdf_path}")
            continue

        with pymupdf.open(pdf_path) as pdf:
            actual_pages = len(pdf)

        class_stats.setdefault(cls, {"pdfs": 0, "pages": 0})
        class_stats[cls]["pdfs"] += 1
        class_stats[cls]["pages"] += actual_pages

        if actual_pages != expected_pages:
            problems.append(
                f"PAGE COUNT MISMATCH [{doc_id}] ({pdf_path.name}): "
                f"expected={expected_pages}, actual={actual_pages}"
            )

        if args.verify_sha256 and sha256_file(pdf_path) != doc["sha256"]:
            problems.append(f"SHA256 MISMATCH [{doc_id}] ({pdf_path.name})")

        positions = pages_by_doc.get(doc_id, [])
        expected_seq = list(range(1, expected_pages + 1))
        pos_counts = Counter(positions)
        missing_pos = [p for p in expected_seq if pos_counts[p] == 0]
        dup_pos = [p for p, c in sorted(pos_counts.items()) if c > 1]
        extra_pos = [p for p in sorted(pos_counts) if p not in set(expected_seq)]
        if missing_pos or dup_pos or extra_pos:
            problems.append(
                f"PAGE REGISTRY ERROR [{doc_id}]: missing={missing_pos}, "
                f"duplicates={dup_pos}, out_of_range={extra_pos}"
            )

    page_id_counts = Counter(all_page_ids)
    dup_ids = [pid for pid, cnt in page_id_counts.items() if cnt > 1]
    if dup_ids:
        problems.append(f"DUPLICATE PAGE IDS ({len(dup_ids)}): {dup_ids[:5]}")

    total_pdfs = sum(s["pdfs"] for s in class_stats.values())
    total_pages = sum(s["pages"] for s in class_stats.values())

    print(f"Dataset version: {manifest.get('corpus_version')}")
    print(f"Manifest chapters: {len(documents)}")
    for cls in sorted(class_stats):
        print(
            f"Class {cls}: PDFs opened = {class_stats[cls]['pdfs']}, "
            f"Physical pages counted = {class_stats[cls]['pages']}"
        )
    print(f"Total: PDFs opened = {total_pdfs}, Physical pages counted = {total_pages}")
    print(f"Total registry rows: {len(all_page_ids)}, Unique Page IDs: {len(page_id_counts)}")
    print(f"Problems detected: {len(problems)}")
    for idx, prob in enumerate(problems[:20], 1):
        print(f"  {idx}. {prob}")
    if len(problems) > 20:
        print(f"  ... ({len(problems) - 20} more omitted)")

    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
