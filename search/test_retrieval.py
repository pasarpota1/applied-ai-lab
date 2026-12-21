"""Run with python -m unittest discover -s search from the repository root."""
import unittest

from retrieval import HERE, NoteIndex, evaluate, read_rows


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.notes = read_rows(HERE / "notes.json")
        self.index = NoteIndex(self.notes)

    def test_body_matches_explain_the_difference(self):
        query = "Who brings fabric for sewing?"
        self.assertEqual(self.index.search(query)[0]["id"], "class")
        self.assertEqual(NoteIndex(self.notes, baseline=True).search(query), [])

    def test_queries_without_evidence_return_nothing(self):
        for query in ("", "is it", "?!", "telescope"):
            self.assertEqual(self.index.search(query), [])

    def test_repeated_terms_do_not_inflate_scores(self):
        self.assertEqual(self.index.search("printer"), self.index.search("PRINTER, printer"))

    def test_rank_limit_and_validation(self):
        self.assertEqual(len(self.index.search("desk", 2)), 2)
        for k in (0, -1, 11, 1.25, True):
            with self.assertRaises(ValueError):
                self.index.search("desk", k)

    def test_input_order_does_not_break_ties(self):
        note = {"title": "A", "body": "Paper", "tags": []}
        pair = [dict(note, id="z"), dict(note, id="a")]
        self.assertEqual([hit["id"] for hit in NoteIndex(pair).search("paper")], ["a", "z"])

    def test_title_weight_outweighs_body_for_equal_lengths(self):
        pair = [
            {"id": "a", "title": "Renovation", "body": "Budget", "tags": []},
            {"id": "b", "title": "Budget", "body": "Renovation", "tags": []},
        ]
        self.assertEqual(NoteIndex(pair).search("budget")[0]["id"], "b")

    def test_rejects_invalid_corpora(self):
        for corpus in ([], [{}], [self.notes[0]] * 2, [dict(self.notes[0], tags="book")]):
            with self.assertRaises(ValueError):
                NoteIndex(corpus)

    def test_target_must_exist(self):
        with self.assertRaises(ValueError):
            evaluate(self.notes, [{"query": "desk", "expected": "invalid"}])

    def test_mrr_counts_nonhits_as_zero(self):
        docs = [dict(id=key, title="shared", body="paper", tags=[]) for key in "abcd"]
        tasks = [dict(query="shared", expected=key) for key in "bd"]
        report = evaluate(docs, tasks)["full"]
        self.assertEqual(report["top1_hits"], 0)
        self.assertEqual(report["top3_hits"], 1)
        self.assertEqual(report["mrr_at_3"], 0.25)

    def test_demo_corpus_has_one_label_per_question(self):
        questions = read_rows(HERE / "questions.json")
        self.assertEqual(len(questions), len({row["query"] for row in questions}))
        report = evaluate(self.notes, questions)
        self.assertGreater(report["full"]["top3_hits"], report["title_tags"]["top3_hits"])


if __name__ == "__main__":
    unittest.main()
