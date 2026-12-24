"""Unit tests for the Task 04 TF-IDF + cosine similarity retriever."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from retrieve import PassageRecord, TfidfRetriever, load_passages, load_questions, write_results


def make_passage(pid: str, text: str, doc_id: str = "kebo101") -> PassageRecord:
    return PassageRecord(
        passage_id=pid,
        document_id=doc_id,
        text=text,
        source_page_ids=[f"ncert-bio-v1-C11-BIO-CH01-{doc_id}-P0001"],
    )


class TfidfRetrieverTests(unittest.TestCase):
    def test_synthetic_practice_matches_top_hits(self) -> None:
        passages = [
            make_passage("sample-001", "Synthetic note about leaf cells."),
            make_passage("sample-002", "Synthetic bridge spanning two adjacent source pages."),
            make_passage("sample-003", "Synthetic overlapping note."),
        ]
        retriever = TfidfRetriever(passages)

        q1_hits = retriever.search("Which synthetic passage mentions leaf cells?", k=1)
        self.assertEqual([h.passage.passage_id for h in q1_hits], ["sample-001"])
        self.assertGreater(q1_hits[0].score, 0.0)

        q2_hits = retriever.search("Which synthetic passage describes a bridge between two pages?", k=1)
        self.assertEqual([h.passage.passage_id for h in q2_hits], ["sample-002"])

    def test_unfamiliar_query_returns_empty_list(self) -> None:
        passages = [
            make_passage("p1", "Mitochondria produce ATP during aerobic respiration."),
            make_passage("p2", "Chloroplasts carry out photosynthesis in plant cells."),
        ]
        retriever = TfidfRetriever(passages)
        self.assertEqual(retriever.search("zzyzxium quantumflux", k=3), [])

    def test_tie_breaking_uses_passage_id(self) -> None:
        passages = [
            make_passage("p-002", "Mitochondria generate ATP molecules."),
            make_passage("p-001", "Mitochondria generate ATP molecules."),
        ]
        retriever = TfidfRetriever(passages)
        hits = retriever.search("Mitochondria ATP", k=2)
        self.assertEqual([h.passage.passage_id for h in hits], ["p-001", "p-002"])
        self.assertAlmostEqual(hits[0].score, hits[1].score, places=12)

    def test_fewer_than_k_positive_hits_returned(self) -> None:
        passages = [
            make_passage("p1", "Ribosomes synthesize proteins."),
            make_passage("p2", "Lysosomes contain hydrolytic enzymes."),
            make_passage("p3", "Golgi apparatus packages secreted proteins."),
        ]
        retriever = TfidfRetriever(passages)
        hits = retriever.search("ribosomes", k=3)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].passage.passage_id, "p1")

    def test_jsonl_roundtrip_and_output_schema(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            p_path = root / "passages.jsonl"
            q_path = root / "questions.jsonl"
            out_path = root / "results.jsonl"

            p_path.write_text(
                json.dumps(
                    {
                        "passage_id": "p1",
                        "document_id": "kebo101",
                        "text": "Cell membrane controls transport.",
                        "source_page_ids": ["ncert-bio-v1-C11-BIO-CH01-kebo101-P0001"],
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            q_path.write_text(
                json.dumps({"question_id": "q1", "question": "What controls transport?"}) + "\n",
                encoding="utf-8",
            )

            retriever = TfidfRetriever(load_passages(p_path))
            questions = load_questions(q_path)
            results = [(qid, retriever.search(text, k=3)) for qid, text in questions]
            write_results(results, out_path)

            saved = [json.loads(line) for line in out_path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(saved, [{"question_id": "q1", "passage_ids": ["p1"]}])


if __name__ == "__main__":
    unittest.main()
