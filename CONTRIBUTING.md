# Contributing to Film-Desk Lab

Small reproductions are especially useful. Try a policy boundary, an ambiguous desk, a paraphrase that BM25 misses or an offset with a combining character. Use invented names and synthetic handbook text. Keep customer content, model keys, environment files, transcripts and unrelated source code private.

## Report a problem

Give the Python version, command, expected action, actual action and the smallest public fixture that reproduces the difference. Identify the relevant desk, day, topic and source. For grader issues, include a single synthetic prediction and the error message.

## Suggest a change

1. Start from the [12 sample cases](lab/cases.jsonl). Document the failure before editing retrieval. Separate question inputs from expected labels.
2. For a fixture, name each edition once, use inclusive start and exclusive end dates and quote the canonical paragraph exactly. Test the day before and day of a changed rule.
3. Keep the command line dependency-free and include a test for the behavior. An intentional fixture change needs an explanation of any revised counts in the tests and documentation.
4. Run the local checks. Inspect the plain-mode comparison for expected failures. Never commit local predictions.
5. Submit only original material that you have permission to share under the [lab terms](LICENSE).

```sh
python3 lab/desk.py compare
python3 lab/desk.py eval
python3 -m unittest discover -s tests -v
```

Use pull requests for small, reproducible changes. Please describe any intentional changes in evaluation behavior or label interpretation.
