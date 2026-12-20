# Catch an expired citation in two commands

Use Python 3.10 or newer. Extract the ZIP and open a terminal in the folder containing `lab/`. On Windows you can use `py -3` in place of `python3`. Everything runs offline with the standard library.

```sh
python3 lab/desk.py compare
python3 lab/desk.py eval
```

**Which return time can you trust?** On 21 March 2025, plain search returns 18:00 from the [winter handbook](lab/handbook/loft-winter.md). The [manifest](lab/handbook/editions.json) says that edition expired on 1 March. The [spring rule](lab/handbook/loft-spring.md) says **20:00**. The scoped run should report **12/12 cases passed**.

## Try a failure hiding in identical words

```sh
python3 lab/desk.py compare pier-cards
python3 lab/desk.py eval --mode plain
```

Both citations say to leave memory cards in a numbered sleeve. Only the Pier handbook applies. Plain mode intentionally exits **1** with five failures and **7/12** passed. Your installation is working if you see this result.

Next, [grade another retriever](README.md#grade-your-own-retriever).
