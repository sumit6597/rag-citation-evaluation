# RAG citation evaluation in Python

**Your retriever found the exact quote. It still gave the wrong answer.**

A film crew asks when to return a projector to the Loft on 21 March 2025. The winter handbook says **18:00**. It expired on 1 March. The spring rule says **20:00**. This offline lab shows why checking the quoted words alone misses a policy error.

[Try the Free Demo](https://sumit6597.github.io/rag-citation-evaluation/#demo) · [Download the free lab](https://atlancey.gumroad.com/l/oyhuvf) · [Start here](START-HERE.md) · [Contribute](CONTRIBUTING.md)

## Practice in your browser

**[Play AI Detective](https://sumit6597.github.io/rag-citation-evaluation/ai-detective.html)**. Help a film club check five cases, from a missing lens cap to an unsupported insurance claim. Make rules for a lookup assistant, run the 12 tests, then keep an offline copy. No code or account required.

[Catch a one-day refund bug](https://sumit6597.github.io/rag-citation-evaluation/rag-playground.html) or [fix a citation that opens the wrong handbook](https://sumit6597.github.io/rag-citation-evaluation/rag-citation-playground.html). Predict the failure, choose a fix and see every test result. Both exercises run in your browser without an account or API key.

## Run the example

Use Python 3.10 or newer. The CLI uses the standard library and runs without Docker, network access or an API key.

```sh
git clone https://github.com/sumit6597/rag-citation-evaluation.git
cd rag-citation-evaluation
python3 lab/desk.py compare
python3 lab/desk.py eval
```

If you downloaded the ZIP, extract it first and run the two Python commands from the folder containing `lab/`.

| Retrieval | Answer | Edition and character span | Passes |
| --- | --- | --- | --- |
| BM25 within the topic | 18:00 | [Winter](lab/handbook/loft-winter.md) `[48,114)` | 7/12 |
| Same ranking after date and desk filters | 20:00 | [Spring](lab/handbook/loft-spring.md) `[48,121)` | 12/12 |

The answers above are for one question. The pass counts cover all [12 labeled lookups](lab/cases.jsonl), including clarification and abstention. You can reproduce both scores. The plain run below intentionally exits with status **1** and five failures.

```sh
python3 lab/desk.py eval --mode plain
```

![Question, plain and scoped retrieval, and the independent grader](assets/architecture.svg)

The [retriever](lab/desk.py) uses an explicit topic and a small lexical ranker. The scoped path uses the [edition calendar](lab/handbook/editions.json) to exclude ineligible text before scoring. A desk-specific rule with an unspecified desk prompts clarification. No matching evidence yields abstention. Results describe this small extractive fixture. Evaluate domain-specific intent and generated claims separately.

## Three useful ways to break a test

| Try this | Why it matters |
| --- | --- |
| `python3 lab/desk.py compare pier-cards` | The exact same sentence appears at two desks. Plain search picks the wrong copy. |
| `python3 lab/desk.py compare archive-night` | Winter was correct on 28 February. Always picking the newest edition fails a history check. |
| `python3 lab/desk.py compare which-desk` | A missing desk should prompt a question. Compare with `rain-check`, where there is no rule at all. |

Change only the date to test the inclusive start and exclusive end of an edition.

```sh
python3 lab/desk.py ask "When is the Moonbeam due back?" --topic moonbeam-return --desk Loft --on 2025-02-28
python3 lab/desk.py ask "When is the Moonbeam due back?" --topic moonbeam-return --desk Loft --on 2025-03-01
```

## Grade your own retriever

Index the four files in [lab/handbook](lab/handbook) with their desks and effective dates. Keep the labels hidden while predicting. Here is a minimal way to export query inputs and save reference output to study.

```sh
python3 lab/desk.py eval --save predictions.jsonl
python3 lab/desk.py grade predictions.jsonl
```

```python
import json
from pathlib import Path

for line in Path("lab/cases.jsonl").read_text(encoding="utf-8").splitlines():
    row = json.loads(line)
    query = {k: row[k] for k in ("question", "topic", "desk", "on")}
    print(json.dumps({"id": row["id"], "query": query}))
```

Pass just `query` to your pipeline. Use the ID only to join predictions. Save one JSON object per line in `my-answers.jsonl`.

* Include `id`, `action`, `answer` and `citation`. For `clarify` and `abstain`, both answer and citation must be JSON `null`.
* For `answer`, return an exact paragraph. Include `doc` (the filename stem), `sha256`, `start`, `end` and `quote` under `citation`. Normalize the entire Markdown file to NFC with LF newlines. Hash its UTF-8 bytes. Use zero-based Unicode code-point offsets including headings and whitespace, with an exclusive end.
* Run `python3 lab/desk.py grade my-answers.jsonl`. Missing, duplicate and unexpected IDs fail the run. Try changing one digest to see how the grader catches tampering.

Run `python3 -m unittest discover -s tests -v` before changing the parser or labels. The [workflow](.github/workflows/test.yml) also checks the expected five failures, the effective-date boundary and rejection of corrupted spans.

## Using the technique in a support service

The free [lab terms](LICENSE) let you run and adapt this exercise and share the original free ZIP at no charge. Use the [Production RAG Starter Kit — $49](https://atlancey.gumroad.com/l/whcocj) when you need to index your own Markdown, TXT and text PDFs with FastAPI and pgvector, replay a stored source revision or convert a downvote into a service regression. It includes commercial use and free v1.x updates.

Educators who recommend the kit to developers can [apply for a direct affiliate link](https://atlancey.gumroad.com/affiliates). Approved partners earn 20% on qualifying paid kit referrals. Disclose the commission beside your link. The free lab is available to everyone without a referral.
