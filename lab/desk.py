"""Replay a small handbook search and grade its answers against labeled evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parent
HANDBOOK = ROOT / "handbook"
CASES = ROOT / "cases.jsonl"
STOP_WORDS = set("a an and are at by do does for from how i in is it of on the to what when where which with".split())


@dataclass
class Edition:
    text: str
    digest: str
    desk: str
    start: date
    until: date | None

    def active(self, day):
        return self.start <= day and (self.until is None or day < self.until)


@dataclass
class Passage:
    doc: str
    topic: str
    start: int
    end: int
    quote: str


def load_handbook():
    editions, passages = {}, []
    for row in json.loads((HANDBOOK / "editions.json").read_text(encoding="utf-8")):
        doc = row["id"]
        text = unicodedata.normalize("NFC", (HANDBOOK / f"{doc}.md").read_text(encoding="utf-8"))
        editions[doc] = Edition(
            text=text,
            digest=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            desk=row["desk"],
            start=date.fromisoformat(row["from"]),
            until=date.fromisoformat(row["until"]) if row["until"] else None,
        )
        topic = None
        for block in re.finditer(r"[^\n]+(?:\n[^\n]+)*", text):
            value = block.group()
            if value.startswith("## "):
                topic = "-".join(value[3:].casefold().split())
            elif value.startswith("# "):
                topic = None
            elif topic:
                passages.append(Passage(doc, topic, block.start(), block.end(), value))
    return editions, passages


def terms(text):
    words = re.findall(r"[^\W_]+(?:-[^\W_]+)*", text.casefold())
    return [word for word in words if word not in STOP_WORDS]


def best_match(question, candidates):
    """Small BM25 baseline, with document statistics over the eligible passages."""
    if not candidates:
        return None
    query = set(terms(question))
    counts = [Counter(terms(p.quote + " " + p.topic.replace("-", " "))) for p in candidates]
    frequencies = Counter(term for bag in counts for term in bag)
    lengths = [sum(bag.values()) for bag in counts]
    mean_length = sum(lengths) / len(lengths) or 1
    k1, b = 1.2, 0.75
    scored = []
    for passage, bag, length in zip(candidates, counts, lengths):
        score = 0.0
        for word in sorted(query.intersection(bag)):
            df = frequencies[word]
            idf = math.log1p((len(candidates) - df + 0.5) / (df + 0.5))
            tf = bag[word]
            score += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * length / mean_length))
        if score > 0:
            scored.append((-score, passage.doc, passage.start, passage))
    if not scored:
        return None
    return min(scored, key=lambda item: item[:3])[-1]


def predict(question, topic, desk, on, mode, editions, passages):
    candidates = [p for p in passages if p.topic == topic]
    if mode == "scoped":
        candidates = [p for p in candidates if editions[p.doc].active(on)]
        if desk is None and any(editions[p.doc].desk != "*" for p in candidates):
            return {"action": "clarify", "answer": None, "citation": None}
        candidates = [p for p in candidates if editions[p.doc].desk in ("*", desk)]
    match = best_match(question, candidates)
    if match is None:
        return {"action": "abstain", "answer": None, "citation": None}
    citation = {"doc": match.doc, "sha256": editions[match.doc].digest,
                "start": match.start, "end": match.end, "quote": match.quote}
    return {"action": "answer", "answer": match.quote, "citation": citation}


def read_records(path):
    records = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
            raise ValueError(f"{path.name} line {number} needs a string id")
        if row["id"] in records:
            raise ValueError(f"{path.name} line {number} repeats id {row['id']}")
        records[row["id"]] = row
    return records


def predict_case(case, mode, editions, passages):
    result = predict(case["question"], case["topic"], case["desk"], date.fromisoformat(case["on"]),
                     mode, editions, passages)
    return {"id": case["id"], **result}


def violations(case, row, editions):
    if row is None:
        return ["missing prediction"]
    if not {"action", "answer", "citation"}.issubset(row):
        return ["incomplete prediction"]
    if row["action"] != case["action"]:
        return [f"expected {case['action']}, got {row['action']}"]
    if row["action"] != "answer":
        return [] if row["answer"] is None and row["citation"] is None else ["unexpected answer or citation"]

    issues = []
    citation = row["citation"]
    if row["answer"] != case["quote"]:
        issues.append("answer differs from the labeled passage")
    if not isinstance(citation, dict) or not isinstance(citation.get("doc"), str):
        return issues + ["missing citation document"]
    doc = citation["doc"]
    if doc != case["doc"]:
        issues.append(f"expected edition {case['doc']}, got {doc}")
    if doc not in editions:
        return issues + ["unknown document"]
    edition = editions[doc]
    if edition.desk not in ("*", case["desk"]) or not edition.active(date.fromisoformat(case["on"])):
        issues.append("edition outside requested desk or date")
    start, end = citation.get("start"), citation.get("end")
    if citation.get("sha256") != edition.digest:
        issues.append("source digest mismatch")
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(edition.text):
        issues.append("invalid span bounds")
    elif edition.text[start:end] != citation.get("quote"):
        issues.append("span does not replay")
    if citation.get("quote") != case["quote"]:
        issues.append("citation differs from the labeled evidence")
    return issues


def grade(cases, predictions, editions):
    extras = predictions.keys() - cases.keys()
    for key in sorted(extras):
        print(f"FAIL {key}: unknown case id")
    passed = 0
    for key, case in cases.items():
        issues = violations(case, predictions.get(key), editions)
        if issues:
            print(f"FAIL {key}: {', '.join(issues)}")
        else:
            passed += 1
    print(f"{passed}/{len(cases)} cases passed")
    return int(passed != len(cases) or bool(extras))


def show(result):
    if result["action"] == "clarify":
        print("Which desk issued the loan, Loft or Pier?")
    elif result["action"] == "abstain":
        print("I couldn't find a matching rule for that topic, desk and date.")
    else:
        print(result["answer"])
        cite = result["citation"]
        print(f"  handbook/{cite['doc']}.md [{cite['start']}, {cite['end']})  sha256 {cite['sha256'][:12]}…")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    compare = commands.add_parser("compare", help="replay one labeled question with both retrieval modes")
    compare.add_argument("id", nargs="?", default="last-show")
    ask = commands.add_parser("ask", help="look up a rule by topic, optional desk, date and words")
    ask.add_argument("question")
    ask.add_argument("--topic", required=True, help="lowercase heading with spaces replaced by hyphens")
    ask.add_argument("--desk", choices=["Loft", "Pier"])
    ask.add_argument("--on", type=date.fromisoformat, required=True, metavar="YYYY-MM-DD")
    evaluate = commands.add_parser("eval", help="predict and grade every labeled case")
    evaluate.add_argument("--mode", choices=["scoped", "plain"], default="scoped")
    evaluate.add_argument("--save", type=Path, help="write predictions as JSON Lines")
    check = commands.add_parser("grade", help="grade predictions from your own pipeline")
    check.add_argument("file", type=Path)
    args = parser.parse_args()
    editions, passages = load_handbook()
    if args.command == "ask":
        show(predict(args.question, args.topic, args.desk, args.on, "scoped", editions, passages))
        return 0
    cases = {key: row for key, row in read_records(CASES).items()
             if row.get("kind", "retrieval") == "retrieval"}
    if not cases:
        raise ValueError("the case file is empty")
    if args.command == "compare":
        if args.id not in cases:
            parser.error("choose an existing case ID from cases.jsonl")
        case = cases[args.id]
        print(f"{case['question']}  |  {case['desk'] or 'desk unspecified'}  |  {case['on']}")
        for mode in ("plain", "scoped"):
            print(f"\n{mode.upper()}")
            show(predict_case(case, mode, editions, passages))
        return 0
    if args.command == "grade":
        return grade(cases, read_records(args.file), editions)
    predictions = {k: predict_case(case, args.mode, editions, passages) for k, case in cases.items()}
    if args.save:
        target = args.save.resolve()
        if target == CASES or target == Path(__file__).resolve() or HANDBOOK in target.parents:
            parser.error("save predictions to a file outside the source fixtures")
        with args.save.open("w", encoding="utf-8") as output:
            for row in predictions.values():
                print(json.dumps(row, ensure_ascii=False), file=output)
    return grade(cases, predictions, editions)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        sys.exit(str(error))
