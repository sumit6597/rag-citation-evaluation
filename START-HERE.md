# Catch an expired citation in two commands

Use Python 3.10 or newer. Extract the ZIP and open a terminal in the folder containing `lab/`. On Windows you can use `py -3` in place of `python3`. Everything runs offline with the standard library.

```sh
python3 lab/desk.py compare
python3 lab/desk.py eval
```

**Which return time can you trust?** On 21 March 2025, plain search returns 18:00 from the [winter handbook](lab/handbook/loft-winter.md). The [manifest](lab/handbook/editions.json) says that edition expired on 1 March. The [spring rule](lab/handbook/loft-spring.md) says **20:00**. The scoped run should report **12/12 cases passed**.

## Try a failure hiding in identical words

Using the [manifest](lab/handbook/editions.json), predict which handbook should be cited for a memory-card question at the Pier on 21 March 2025.

```sh
python3 lab/desk.py compare pier-cards
```

Compare the filenames and character spans under `PLAIN` and `SCOPED`. Both answers say to leave memory cards in a numbered sleeve. Plain cites `loft-spring.md` with span `[140, 192)`. Scoped cites `pier.md` with span `[123, 175)`. The spring edition is active on that date and belongs to the Loft. Only the Pier handbook applies.

Would checking the answer text alone catch this error? Run the grader and find the `FAIL pier-cards` line.

```sh
python3 lab/desk.py eval --mode plain
```

The grader reports `expected edition pier, got loft-spring` and `edition outside requested desk or date`. Checking the source edition catches a desk mismatch even when the answer text matches exactly. Plain mode intentionally exits **1** with five failures and **7/12** passed. Your installation is working if you see this result.

Next, [grade another retriever](README.md#grade-your-own-retriever).
