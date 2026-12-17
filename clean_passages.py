"""Task 03 post-processor for cleaning baseline NCERT Biology passages."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

REPRINT_LINE_RE = re.compile(r"^Reprint\s+20\d{2}-\d{2}$", re.IGNORECASE)
PAGE_NUM_RE = re.compile(r"^\d{1,3}$")
HYPHEN_WRAP_RE = re.compile(r"([A-Za-z]{2,})-\n([a-z]{2,})")
SENTENCE_END_RE = re.compile(r"[.!?:)\"'\u2019\u201d]$")
LIST_OR_HEADING_RE = re.compile(
    r"^(?:\d+(?:\.\d+)+|\(\w+\)|[a-zA-Z]\)|[•●\-*]|\d+\.\s|Figure\s+\d|Table\s+\d|UNIT\s+\d+|Chapter\s+\d+|SUMMARY|EXERCISES)"
)


def collapse_faux_bold_duplicates(lines: list[str]) -> list[str]:
    """Remove consecutive identical lines and overprinted bold-span echoes."""
    deduped: list[str] = []
    for raw in lines:
        norm = re.sub(r"\s+", " ", raw).strip()
        if REPRINT_LINE_RE.fullmatch(norm):
            continue
        if not norm:
            if deduped and deduped[-1] != "":
                deduped.append("")
            continue
        if deduped:
            prev = re.sub(r"\s+", " ", deduped[-1]).strip()
            if norm == prev:
                continue
            if len(norm) >= 8 and prev.endswith(norm):
                continue
            words = prev.split(" ")
            overlap_found = False
            for k in range(min(len(words), 10), 0, -1):
                suffix = " ".join(words[-k:])
                min_len = 6 if k == 1 else 10
                if len(suffix) >= min_len and norm.startswith(suffix + " "):
                    remainder = norm[len(suffix) :].lstrip()
                    deduped[-1] = f"{prev} {remainder}".strip()
                    overlap_found = True
                    break
            if overlap_found:
                continue
        deduped.append(norm)
    return deduped


def normalize_title(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\s*:\s*", ":", value)).strip().upper()


def strip_running_headers_and_footers(lines: list[str], chapter_titles: set[str]) -> list[str]:
    """Remove repeating top chapter/subject headers, page numbers, and trailing counters."""
    out = list(lines)
    while out:
        last = re.sub(r"\s+", " ", out[-1]).strip()
        if not last or REPRINT_LINE_RE.fullmatch(last) or PAGE_NUM_RE.fullmatch(last):
            out.pop()
        else:
            break

    # Strip up to 3 leading running header/page-number lines without dropping section titles like SUMMARY
    for _ in range(3):
        if not out:
            break
        first = re.sub(r"\s+", " ", out[0]).strip()
        if not first:
            out.pop(0)
            continue
        upper = normalize_title(first)
        if PAGE_NUM_RE.fullmatch(first) or upper == "BIOLOGY" or upper in chapter_titles:
            out.pop(0)
        else:
            break
    return out


def rejoin_wrapped_text(lines: list[str]) -> str:
    """Rejoin soft mid-word hyphenations and mid-sentence hard line wraps."""
    joined = HYPHEN_WRAP_RE.sub(r"\1\2", "\n".join(lines))
    paragraphs: list[str] = []
    buf: list[str] = []

    for line in joined.splitlines():
        stripped = re.sub(r"\s+", " ", line).strip()
        if not stripped:
            if buf:
                paragraphs.append(" ".join(buf))
                buf = []
            continue
        if buf and LIST_OR_HEADING_RE.match(stripped):
            paragraphs.append(" ".join(buf))
            buf = [stripped]
            continue
        if buf and not SENTENCE_END_RE.search(buf[-1]):
            buf.append(stripped)
        elif buf:
            paragraphs.append(" ".join(buf))
            buf = [stripped]
        else:
            buf = [stripped]

    if buf:
        paragraphs.append(" ".join(buf))
    return "\n\n".join(paragraphs)


def clean_passage_text(text: str, chapter_titles: set[str]) -> str:
    """Apply all Task 03 cleaning passes to one baseline passage string."""
    lines = collapse_faux_bold_duplicates(text.splitlines())
    lines = strip_running_headers_and_footers(lines, chapter_titles)
    cleaned = rejoin_wrapped_text(lines).strip()
    return cleaned if cleaned else text.strip()


def load_chapter_titles(manifest_path: Path) -> set[str]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    titles: set[str] = set()
    for doc in manifest.get("documents", []):
        title = str(doc.get("chapter_title") or doc.get("title") or "").strip()
        if title:
            titles.add(normalize_title(title))
    return titles


def run_cleaning(input_path: Path, output_path: Path, manifest_path: Path) -> dict[str, int]:
    chapter_titles = load_chapter_titles(manifest_path)
    records = [json.loads(line) for line in input_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    output_path.parent.mkdir(parents=True, exist_ok=True)

    changed = 0
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in records:
            cleaned_text = clean_passage_text(row["text"], chapter_titles)
            if cleaned_text != row["text"]:
                changed += 1
            out_row = {
                "passage_id": row["passage_id"],
                "document_id": row["document_id"],
                "physical_page_number": row["physical_page_number"],
                "text": cleaned_text,
                "source_page_ids": row["source_page_ids"],
            }
            handle.write(json.dumps(out_row, ensure_ascii=False) + "\n")

    return {"total": len(records), "changed": changed}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="Baseline passages JSONL path")
    parser.add_argument("--output", type=Path, required=True, help="Cleaned output JSONL path")
    parser.add_argument("--manifest", type=Path, required=True, help="Official manifest.json path")
    args = parser.parse_args()

    stats = run_cleaning(args.input, args.output, args.manifest)
    print(f"Processed passages: {stats['total']}, modified: {stats['changed']}")
    print(f"Output: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
