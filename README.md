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
- If its final reply has no usable fix (it was rejected, cut off, or not in the format), the
  files it edited in `work/` are tested instead, so a fix it already made isn't lost. If it
  edited nothing, the attempt fails.
- Everything it runs is printed, with the output, so you can follow what it did.

To see whether the tool helps, run the same task with `USE_TOOL` set to `True` and then `False`
in `evalkit.py`, and compare the scores. Do this several times, because the model's answers vary.

### What the model did with it

We ran `10-room-bookings` three times with the tool on, using `openai/gpt-oss-20b`. In each
run the model made several tool calls to find out what was wrong, and only then sent one fix:

```
Attempt 1
  ├─ tool call 1: check the modules load      → investigating
  ├─ tool call 2: run main([]), no bookings    → investigating
  ├─ tool call 3: run main()                   → saw "9:0" and an overlapping booking accepted
  ├─ tool call 4: print rooms/bookings.py      → found is_free checks only the last booking
  ├─ tool call 5: try to write the fix         → crashed, nothing changed
  └─ sends its fix as text → pytest: 6 passed → PASS on attempt 1
```

A tool call isn't a fix. Tool calls are the model investigating, and nothing is tested. An
attempt is the fix the model sends in its reply, which is the only thing pytest checks. So
`tool_calls: 5` and `PASS (attempt 1)` mean five runs of code, then one fix that passed.

What we noticed:

- **One or two calls did the useful work.** Running the program showed the bugs, and reading
  the file showed the cause. The other calls checked nothing, repeated a call or crashed.
- **It used all 5 calls every time.** It never stopped early because it was sure of its fix: the
  limit decided when it stopped.
- **It didn't check its fix.** Its attempts to edit the files and run them again crashed, and
  it sent the fix anyway. The fix was right twice, but the model didn't know that.
- **The results vary.** Two runs passed on the first attempt. The third, made while we tried a
  change to the harness that we later undid, failed all three attempts.

This is three runs of one task with one model, so treat it as what we saw, not a rule.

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
