# evalkit

evalkit tests how well an AI model can fix broken Python code. It gives the model small
programs with bugs in them, checks each fix with pytest, and prints a score.

It's a small learning project: all the code is in one file, `evalkit.py`.

> **Made with Claude.** This project was built with
> [Claude Code](https://claude.com/claude-code), Anthropic's AI coding assistant, which wrote
> the code, the tasks and this README under its author's direction. Claude is not the model
> being tested: that is a model hosted by Groq, set in `evalkit.py`.

## What it does

For each task, evalkit:

1. Sends the model a description of what the program should do, along with the buggy code.
   The description doesn't say what is wrong.
2. Lets the model run Python code to look for the bugs and try out a fix.
3. Puts the model's fixed files in the `work/` folder and runs the task's tests on them.
4. If the tests fail, sends the pytest output back so the model can try again, up to 3
   attempts in total.
5. Prints the scores and saves them to `results.json`.

A task can be a single function, a longer program, or a folder of files that use each other.

## The run-code tool

The model can't run anything by itself: it only reads and writes text. So evalkit gives it a
tool called `run_python`, which runs code on your computer:

1. The model replies with some Python code it wants to run, instead of a fix.
2. evalkit runs that code in the `work/` folder, which holds a copy of the task's files.
3. evalkit sends back whatever the code printed, including any error.
4. The model runs more code, or sends its fix.

This lets it work the way a person would: run the program, see what's wrong, try a change, and
check it before answering. This loop is the basic idea behind AI agents.

For example, in `10-room-bookings` the model can run the program and see a time printed as
`9:0` instead of `9:00`, which points it to one of the bugs.

The rules:

- The model chooses whether to use the tool, up to 10 times in each attempt. This is set with
  `tool_choice`, an option of the API: `"auto"` means the model decides.
- With `FORCE_FIRST_TOOL_CALL` on, the first request of each attempt uses `"required"`, so the
  model has to run code once before it can send a fix. It's off by default.
- Once its calls run out, `tool_choice` is `"none"`, so it's told its reply has to be the fix.
  It can still try to call the tool, and Groq then rejects the reply.
- Code that takes longer than 10 seconds is stopped.
- The tests aren't in the folder while the model is working.
- It can edit the files to try something out, and the edits stay until the attempt ends. The
  files in its final reply are what get tested.
- If its final reply contains no files to test, for example because Groq rejected it or it has
  no `=== path ===` lines, the files it edited in `work/` are tested instead. That way a fix it
  already made isn't lost. If it edited nothing, the attempt fails.
- Everything it runs is printed, with the output, so you can follow what it did.

To see whether the tool helps, run the same task with `USE_TOOL` set to `True` and then `False`
in `evalkit.py`, and compare the scores. Do this several times, because the model's answers vary.

### What the model did with it

These are the first runs with the tool on: 14 runs in one day, mostly of `10-room-bookings`,
changing one thing at a time. They're all in `results.json`.

**How the model works.** In each attempt it made several tool calls to find out what was wrong,
and only then sent one fix. A tool call isn't a fix: tool calls are the model investigating, and
nothing is tested. An attempt is the fix it sends in its reply, which is what pytest checks. So
`tool_calls: 5` with `PASS (attempt 1)` means five runs of code, then one fix that passed. A good
run of `10-room-bookings` with `openai/gpt-oss-120b` looked like this:

```
Attempt 1
  ├─ tool call 1: run main()                       → saw "9:0", and a booking that overlaps
  │                                                  another one was accepted
  ├─ tool call 2: imports only                      → wasted
  ├─ tool call 3: rewrite both files, run main()    → "9:00", overlapping booking refused
  └─ stops with 7 calls left, sends its fix → pytest: 6 passed → PASS on attempt 1
```

**The runs, in order.** Each change to the harness is explained further down.

| Model | Settings | Task | Results |
|---|---|---|---|
| gpt-oss-20b | 5 calls | `10-room-bookings` | PASS, PASS, and a FAIL with a change we later undid |
| gpt-oss-20b | 10 calls | `10-room-bookings` | PASS (0 calls), PASS on attempt 2 (20 calls), PASS (6 calls) |
| gpt-oss-20b | 10 calls, temperature 0.2, first call forced | `10-room-bookings` | FAIL: replies cut off twice, and a fix it had checked was lost |
| gpt-oss-20b | 10 calls, temperature 1, first call forced | `10-room-bookings` | ERROR: Groq couldn't parse the model's output |
| gpt-oss-120b | 10 calls, temperature 1, first call forced | `10-room-bookings` | PASS (5 calls) |
| gpt-oss-120b | 10 calls, temperature 1 | `10-room-bookings` | PASS (3 calls) |
| gpt-oss-120b | 10 calls, temperature 1 | `07`, `08`, `09` | PASS (10 calls), PASS (2 calls), PASS on attempt 2 (13 calls) |
| gpt-oss-120b | the same, with the `work/` fallback | `09-shop-invoice` | PASS (3 calls) |

**What we noticed:**

- **One or two calls do the useful work.** Running the program shows the bugs, and reading the
  file shows the cause. Other calls do nothing (only imports, or only a comment), repeat an
  earlier call, or run code that fails with an error.
- **Editing files through `run_python` is where most effort is wasted.** The model wrote edits
  in a "patch" format that Python can't run (`SyntaxError`), used a regular expression that
  deleted most of a file, and edited copies in a temporary folder. It also assumed that imports
  from one run were still there in the next (`NameError`).
- **Groq often rejected tool calls before they ran**, usually with "Failed to parse tool call
  arguments as JSON". The 20b model did this a lot, sometimes 5 times in one attempt. The 120b
  model did it less, and only on the larger tasks.
- **With 5 calls, the model never checked its fix.** It always used all 5 and sent its fix
  without seeing it work. With 10, it sometimes edited the files, ran the program again and
  stopped early once the output was right. The 120b model did that most often.
- **It sometimes doesn't use the tool at all.** One 20b run passed with 0 calls, by reading the
  code. With the 120b model it always ran the program first, without being forced to.
- **The model mattered more than the settings.** Changing the temperature and forcing the first
  call made little difference. Moving from the 20b to the 120b model removed most of the
  rejected calls and lost attempts.
- **The tool hasn't improved the scores yet.** Without the tool, the 20b model passed these
  tasks on the first try in earlier runs. The tasks are too easy to show what the tool adds.

**What we changed in the harness, and why:**

1. **`MAX_TOOL_CALLS` from 5 to 10.** With 5, the model ran out just before it could check its
   fix. With 10 it sometimes checked, but also wasted more calls. Running the code costs
   nothing, but each tool call is still a request to Groq.
2. **`tool_choice: "none"` on the last chance.** The model sometimes called the tool after its
   calls ran out, and the attempt was lost with no fix. This tells Groq tool calls aren't
   allowed, but Groq rejects the reply rather than preventing the call, so it wasn't enough.
3. **`FORCE_FIRST_TOOL_CALL`**, which uses `tool_choice: "required"` for the first request, so
   the model must run code before it can send a fix. It helped the 20b model, which sometimes
   skipped the tool, but the 120b model ran the program first anyway, so it's off by default.
4. **`TEMPERATURE`.** At 0.2 the 20b model repeated itself and its replies were cut off by the
   length limit. It's back at 1, Groq's default.
5. **`MODEL` from `openai/gpt-oss-20b` to `openai/gpt-oss-120b`**, which made the biggest
   difference.
6. **The `work/` fallback.** If the model's final reply contains no files to test, evalkit tests
   the files the model edited in `work/` instead. Before this change, such an attempt was simply
   lost. This happened twice in our runs, even with `tool_choice: "none"`. Both times the model had
   already written its fix into `work/`, and in one of them it had also run the program and seen
   the right output. `fix_from` in `results.json` shows when the fallback was used.

We also tried giving the model a note to write with each run, plus a list of its edits so far,
to help it keep track between calls. In its one run Groq rejected calls that left the note
out, so we undid it.

This is a small number of runs, and the model's answers vary a lot, so treat it as what we saw,
not a rule.

The tool is not a sandbox. See [Safety and privacy](#safety-and-privacy) before adding tasks.

## Install

You need Python 3 (tested with 3.13 on Windows) and an API key from
[Groq](https://console.groq.com/keys). Run these commands in this folder.

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell won't run the activate script, skip that line and type
`.venv\Scripts\python.exe` wherever this README says `python`. To install the packages, use
`.venv\Scripts\python.exe -m pip install -r requirements.txt`.

**macOS/Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Add your key**

Create a file called `.env` in this folder, if it isn't there already, and put your key in it:

```
GROQ_API_KEY=your-key-here
```

Keep `.env` private: don't share it or commit it to Git. The `.gitignore` file already leaves
it out.

## Run

Run every task:

```
python evalkit.py
```

Run a single task by adding its folder name:

```
python evalkit.py 10-room-bookings
```

The end of the output looks like this:

```
09-shop-invoice: PASS (attempt 1)
10-room-bookings: PASS (attempt 2)

First try: 1/2
After retries: 2/2
Saved to results.json
```

- `PASS`: the tests passed, on the attempt shown.
- `FAIL`: the tests still failed after the last attempt.
- `ERROR`: a request to Groq failed, for example because of a rate limit. The task is left out
  of the scores, and the run carries on with the next one.

**Watch your Groq limits.** Each attempt makes at least one request, plus one each time the
model runs code. Free accounts have a daily limit, so a full run can use up a lot of it.

## Settings

These are at the top of `evalkit.py`:

| Setting | What it does | Value |
|---|---|---|
| `MODEL` | The Groq model to test | `openai/gpt-oss-120b` |
| `MAX_REPLY_TOKENS` | Longest reply allowed, in tokens (pieces of words) | 4000 |
| `MAX_ATTEMPTS` | Tries at each task, including the first | 3 |
| `TIME_LIMIT` | Seconds before running code is stopped | 10 |
| `USE_TOOL` | Whether the model can run code while it works | `True` |
| `MAX_TOOL_CALLS` | Times the model can run code in each attempt | 10 |
| `FORCE_FIRST_TOOL_CALL` | Whether the model must run code once before it can send a fix | `False` |
| `TEMPERATURE` | How much randomness the model uses, from 0 to 2. Lower means runs vary less | 1 |
| `MAX_TOOL_OUTPUT` | Characters of output sent back each time it runs code | 2000 |

## Saved results

Each run is added to the end of `results.json`, with the time, the model, the scores and the
result of each task. Delete the file to start a fresh history.

- `use_tool` shows whether the model could run code, and `tool_calls` shows how often it did.
  `force_first_tool_call` and `temperature` show those settings, so you can compare like with
  like.
- `reply_endings` shows why the reply in each attempt ended. `stop` is normal. `length` means
  it was cut off, so raise `MAX_REPLY_TOKENS`. `tool_calls` or `tool_use_failed` means the model
  tried to run code after its calls ran out, so its reply had no fix.
- `fix_from` shows where each attempt's fix came from: `reply` (the model sent it), `work` (the
  reply had none, so the files the model edited in `work/` were tested) or `none` (there was
  nothing to test). Runs saved before this was added don't have it.

## Add a task

Create a new folder in `tasks/` with these files:

- `prompt.md`: what the code should do. Include everything the tests check.
- The buggy code: one or more `.py` files with any names, in subfolders if you like.
- `test_task.py`: pytest tests that import from those files.

Check that the tests fail on the buggy code, or the task won't measure anything.

Every `.py` file except `test_task.py` is sent to the model, which replies with only the files
it changed. Your originals in `tasks/` are never updated with its fixes. Other files, such as
data files, aren't sent, but the code can open them when it runs.

If the code has a `main()`, call it under `if __name__ == "__main__":` so it doesn't run when
the tests import the file.

## What's next

These are ideas. None of them are built yet. They're in this order because each one makes the
next easier to measure.

1. **Harder tasks, in similar pairs.** The model already solves most of the current tasks, so
   they can't show whether a change helps. The new ones would have 4-6 files each, with bugs
   that cross between files. Each pair would have the same kind of mistake in two different
   programs.
2. **Understand first, then debug.** Before fixing anything, the model would write notes on what
   each part should do, and work out a few expected results by hand. It would then run those
   examples, find the first value that is wrong, fix one thing, and check again. The notes would
   be kept for every attempt, because what it learns from running code is currently forgotten
   when an attempt fails.
3. **Learn from past mistakes.** When a retry corrects a mistake, the model would save a short
   lesson to a file: what went wrong, and what to do next time. Later tasks would include those
   lessons. A task would never be shown its own lessons, so a better score would mean the model
   had learned something rather than memorized the answer. Later on, lessons that don't help
   could be dropped.

Ideas 2 and 3 would each have an on/off switch, to compare scores with and without them.

### Smaller fixes to the harness

Groq sometimes rejects the model's tool calls before any code runs, most often with "Failed to
parse tool call arguments as JSON". This wastes calls, but the tests still pass, because the
model sends its final fix as text in its reply, which doesn't go through the tool.

1. **Find out why tool calls are rejected.** We think it happens when the model rewrites whole
   files through `run_python`: the file sits inside a Python string inside JSON, so every quote
   and line break has to be written correctly. This isn't confirmed, because evalkit doesn't log
   what the model sent. Groq includes it in the error, in `failed_generation`, so printing that
   when a call is rejected would show the cause.
2. **If whole files are the cause, add an `edit_file` tool.** The model would give a file, the
   exact text to replace and the new text, and evalkit would make the change. Edits would be
   small, so less likely to be rejected, and it would also stop other edit mistakes we've seen:
   patch formats that Python can't run, and a regular expression that deleted most of a file.

   To write the exact text to replace, the model has to know what the file says now. It sees
   every file in full in the first message, but after a few edits its picture can be out of
   date. So the tool should:
   - fail with a clear error, and change nothing, if the text to replace isn't in the file
     exactly once, and tell the model to read the file again;
   - send back the changed lines with a few lines around them after each edit, so the model
     sees what the file says now at that spot;
   - perhaps come with a `read_file` tool, so the model doesn't need `run_python` just to look
     at a file.

   While the fix is still sent as whole files in the reply, the model must type out each whole
   file at the end anyway. Taking the fix from the files in `work/` instead, as Claude Code
   does, would mean it only ever handles the parts it changes. That would be a setting, because
   it changes what evalkit measures.
3. **Say in the tool description that each run starts a new Python.** Files the model changes
   carry over to its next run, but imports and variables don't. The model has assumed they do,
   and its code failed with a `NameError`.

## Safety and privacy

- **There is no sandbox.** evalkit runs code written by the model on your computer. The code
  starts in the `work/` folder and isn't given your API key, but nothing stops it from reaching
  other files, including `.env`.
- **Task code is sent to Groq**, along with the output from running it, which can include
  folder names from your computer. Don't put anything private in a task.
- **`work/` is cleared before each attempt**, so don't keep your own files there.

## What's in this folder

| Name | What it is |
|---|---|
| `evalkit.py` | The whole program |
| `tasks/` | The buggy programs and their tests |
| `requirements.txt` | The Python packages to install |
| `.env` | Your Groq key (you create this) |
| `results.json` | The history of your runs (created by evalkit) |
| `work/` | Where the model's code is run and tested (created by evalkit) |
