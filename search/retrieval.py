"""Offline field-aware note retrieval with JSON output for tool callers."""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEIGHTS = {"title": 3.0, "tags": 2.0, "body": 1.0}
STOP = frozenset(
    "a an and are at be can do does for from how i in is it of on or our should "
    "the to we what when where which who why with".split()
)


def terms(text: str) -> list[str]:
    return [t for t in re.findall(r"[^\W_]+", text.casefold()) if t not in STOP]


def read_rows(path: Path) -> list[dict]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise ValueError("Expected a nonempty JSON array of objects")
    return rows


class NoteIndex:
    """Index postings once; score only the documents matching each query term."""

    def __init__(self, notes: list[dict], *, baseline: bool = False):
        if not notes:
            raise ValueError("At least one note is required")
        self.notes = {}
        self.postings = defaultdict(dict)
        fields = ("title", "tags") if baseline else tuple(WEIGHTS)
        counts = {}
        totals = Counter()
        for note in notes:
            if any(not isinstance(note.get(f), str) or not note[f].strip()
                   for f in ("id", "title", "body")):
                raise ValueError("Each note needs a nonempty id, title and body")
            tags = note.get("tags")
            if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
                raise ValueError("tags must be a list of strings")
            doc_id = note["id"]
            if doc_id in self.notes:
                raise ValueError(f"Duplicate note: {doc_id}")
            self.notes[doc_id] = note
            counts[doc_id] = {}
            for f in fields:
                tf = Counter(terms(" ".join(tags) if f == "tags" else note[f]))
                counts[doc_id][f] = tf
                totals[f] += sum(tf.values())

        # Normalize each field before combining its frequency with the others.
        n = len(notes)
        b, k1 = 0.75, 1.2
        for doc_id, by_field in counts.items():
            combined = Counter()
            for f, tf in by_field.items():
                if not tf:
                    continue
                divisor = 1 - b + b * sum(tf.values()) / (totals[f] / n)
                for term, count in tf.items():
                    combined[term] += WEIGHTS[f] * count / divisor
            for term, freq in combined.items():
                self.postings[term][doc_id] = (k1 + 1) * freq / (k1 + freq)

        self.idf = {
            term: math.log1p((n - len(docs) + 0.5) / (len(docs) + 0.5))
            for term, docs in self.postings.items()
        }

    def search(self, query: str, k: int = 3) -> list[dict]:
        if type(k) is not int or not 1 <= k <= 10:
            raise ValueError("k must be an integer between 1 and 10")
        scores = Counter()
        for token in sorted(set(terms(query))):
            for doc_id, strength in self.postings.get(token, {}).items():
                scores[doc_id] += self.idf[token] * strength
        ranked = sorted(scores, key=lambda key: (-scores[key], key))[:k]
        return [
            {"id": key, "title": self.notes[key]["title"],
             "excerpt": self.notes[key]["body"][:300], "score": round(scores[key], 6)}
            for key in ranked
        ]


def evaluate(notes: list[dict], questions: list[dict]) -> dict:
    if not questions:
        raise ValueError("At least one question is required")
    report = {"notes": len(notes), "questions": len(questions)}
    for name in ("title_tags", "full"):
        index = NoteIndex(notes, baseline=name == "title_tags")
        ranks, misses = [], []
        for row in questions:
            query, target = row.get("query"), row.get("expected")
            if not isinstance(query, str) or not query.strip() or target not in index.notes:
                raise ValueError("Each question needs a query and a known expected note id")
            ids = [hit["id"] for hit in index.search(query)]
            if target in ids:
                ranks.append(ids.index(target) + 1)
            else:
                misses.append(query)
        report[name] = {
            "top1_hits": ranks.count(1), "top3_hits": len(ranks),
            "mrr_at_3": round(sum(1 / rank for rank in ranks) / len(questions), 4),
            "misses": misses,
        }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--notes", type=Path, default=HERE / "notes.json")
    commands = parser.add_subparsers(dest="command", required=True)
    ask = commands.add_parser("ask", help="Return ranked JSON excerpts")
    ask.add_argument("query")
    ask.add_argument("-k", type=int, default=3)
    ask.add_argument("--baseline", action="store_true")
    check = commands.add_parser("evaluate", help="Compare both indexes on the same questions")
    check.add_argument("--questions", type=Path, default=HERE / "questions.json")
    args = parser.parse_args()
    try:
        notes = read_rows(args.notes)
        if args.command == "ask":
            result = NoteIndex(notes, baseline=args.baseline).search(args.query, args.k)
        else:
            result = evaluate(notes, read_rows(args.questions))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
