#!/usr/bin/env python3
"""Task 04 TF-IDF and cosine similarity retriever for NCERT Biology passages."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass(frozen=True)
class PassageRecord:
    """Validated passage entry loaded from JSONL."""

    passage_id: str
    document_id: str
    text: str
    source_page_ids: list[str]
    physical_page_number: int | None = None


@dataclass(frozen=True)
class SearchHit:
    """Single ranked retrieval hit for one query."""

    rank: int
    score: float
    passage: PassageRecord


class TfidfRetriever:
    """In-memory TF-IDF index over passage texts using cosine similarity ranking."""

    def __init__(self, passages: list[PassageRecord]) -> None:
        if not passages:
            raise ValueError("Cannot build TF-IDF index from an empty passage collection.")
        self.passages = passages
        self.vectorizer = TfidfVectorizer(lowercase=True, stop_words="english")
        self.matrix = self.vectorizer.fit_transform([p.text for p in passages])

    def search(self, question: str, k: int = 3) -> list[SearchHit]:
        """Return up to k positive-scoring passages sorted by descending cosine similarity."""
        if k <= 0 or not question.strip():
            return []

        query_vec = self.vectorizer.transform([question])
        scores = cosine_similarity(query_vec, self.matrix).ravel()

        scored_indices = [
            (float(scores[idx]), idx)
            for idx in range(len(self.passages))
            if float(scores[idx]) > 0.0
        ]
        # Highest similarity first, breaking exact ties deterministically by passage_id.
        scored_indices.sort(key=lambda item: (-item[0], self.passages[item[1]].passage_id))

        hits: list[SearchHit] = []
        for rank, (score, idx) in enumerate(scored_indices[:k], start=1):
            hits.append(SearchHit(rank=rank, score=score, passage=self.passages[idx]))
        return hits


def load_passages(path: Path) -> list[PassageRecord]:
    """Load and validate passage records from UTF-8 JSONL."""
    passages: list[PassageRecord] = []
    seen_ids: set[str] = set()
    with path.open(encoding="utf-8") as fh:
        for line_num, raw in enumerate(fh, start=1):
            line = raw.strip()
            if not line:
                continue
            row = json.loads(line)
            pid = row.get("passage_id")
            if not isinstance(pid, str) or not pid.strip():
                raise ValueError(f"{path}:{line_num}: passage_id must be a nonblank string.")
            if pid in seen_ids:
                raise ValueError(f"{path}:{line_num}: duplicate passage_id '{pid}'.")
            seen_ids.add(pid)

            text = row.get("text")
            if not isinstance(text, str) or not text.strip():
                raise ValueError(f"{path}:{line_num}: text must be a nonblank string.")

            doc_id = row.get("document_id")
            if not isinstance(doc_id, str) or not doc_id.strip():
                raise ValueError(f"{path}:{line_num}: document_id must be a nonblank string.")

            page_ids = row.get("source_page_ids")
            if not isinstance(page_ids, list) or not page_ids:
                raise ValueError(f"{path}:{line_num}: source_page_ids must be a non-empty list.")

            passages.append(
                PassageRecord(
                    passage_id=pid,
                    document_id=doc_id,
                    text=text,
                    source_page_ids=[str(item) for item in page_ids],
                    physical_page_number=row.get("physical_page_number"),
                )
            )
    return passages


def load_questions(path: Path) -> list[tuple[str, str]]:
    """Load (question_id, question_text) pairs from UTF-8 JSONL."""
    questions: list[tuple[str, str]] = []
    seen_ids: set[str] = set()
    with path.open(encoding="utf-8") as fh:
        for line_num, raw in enumerate(fh, start=1):
            line = raw.strip()
            if not line:
                continue
            row = json.loads(line)
            qid = row.get("question_id")
            qtext = row.get("question")
            if not isinstance(qid, str) or not qid.strip():
                raise ValueError(f"{path}:{line_num}: question_id must be a nonblank string.")
            if qid in seen_ids:
                raise ValueError(f"{path}:{line_num}: duplicate question_id '{qid}'.")
            if not isinstance(qtext, str) or not qtext.strip():
                raise ValueError(f"{path}:{line_num}: question must be a nonblank string.")
            seen_ids.add(qid)
            questions.append((qid, qtext))
    return questions


def format_preview(text: str, max_chars: int) -> str:
    """Return a single-line truncated preview for terminal inspection."""
    compact = " ".join(text.split())
    if len(compact) <= max_chars:
        return compact
    return compact[: max(0, max_chars - 3)].rstrip() + "..."


def write_results(results: list[tuple[str, list[SearchHit]]], output_path: Path) -> None:
    """Write ranked results in the Retrieval Contract JSONL format."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as fh:
        for qid, hits in results:
            row = {
                "question_id": qid,
                "passage_ids": [hit.passage.passage_id for hit in hits],
            }
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--passages", type=Path, required=True, help="Passages JSONL path")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--questions", type=Path, help="Questions JSONL path")
    group.add_argument("--query", type=str, help="Single ad-hoc question string")
    parser.add_argument("--question-id", default="adhoc-001", help="Question ID when using --query")
    parser.add_argument("--k", type=int, default=3, help="Max top-K passages per question")
    parser.add_argument("--output", type=Path, help="Optional output JSONL path for ranked results")
    parser.add_argument(
        "--preview-chars",
        type=int,
        default=160,
        help="Max characters for terminal passage text previews",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    passages = load_passages(args.passages)
    retriever = TfidfRetriever(passages)

    if args.questions is not None:
        questions = load_questions(args.questions)
    else:
        questions = [(args.question_id, args.query)]

    results: list[tuple[str, list[SearchHit]]] = []
    for qid, qtext in questions:
        hits = retriever.search(qtext, k=args.k)
        results.append((qid, hits))

        print(f"\n[{qid}] {qtext}")
        if not hits:
            print("  -> [] (no passage matched with cosine similarity > 0)")
            continue
        for hit in hits:
            p = hit.passage
            pages = ", ".join(p.source_page_ids)
            preview = format_preview(p.text, args.preview_chars)
            print(
                f"  Rank {hit.rank} | score={hit.score:.4f} | id={p.passage_id} "
                f"| doc={p.document_id} | pages=[{pages}]"
            )
            print(f"    preview: {preview}")

    if args.output is not None:
        write_results(results, args.output)
        print(f"\nWrote {len(results)} ranked query result(s) to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
