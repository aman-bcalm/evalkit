"""evalkit: ask an AI model to fix small coding tasks, then grade each fix with pytest."""

import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from openai import BadRequestError, OpenAI, OpenAIError

# Fill this in with the name of a model that Groq offers.
MODEL = "openai/gpt-oss-120b"

# The longest reply allowed, in tokens (pieces of words). If this is too low, long files
# get cut off. If it is too high, Groq's tokens-per-minute limit may be reached sooner.
MAX_REPLY_TOKENS = 4000

# How many tries the model gets at each task, including the first one.
MAX_ATTEMPTS = 3

# Stop the model's code after this many seconds, in case it never finishes.
TIME_LIMIT = 10

# Let the model run Python code while it works on a fix. Set to False to turn this off.
USE_TOOL = True

# How many times the model can run code in each attempt.
MAX_TOOL_CALLS = 10

# Make the model run code at least once in each attempt before it can send a fix. After
# that, it decides for itself. Set to False to let it decide from the start.
FORCE_FIRST_TOOL_CALL = False

# How much randomness the model uses when it picks each word, from 0 to 2. Lower means
# more alike from run to run. Groq's default is 1.
TEMPERATURE = 1

# Only this much of the output is sent back to the model, to save tokens.
MAX_TOOL_OUTPUT = 2000  # characters

# All paths are relative to this file, so the script works from any folder.
ROOT = Path(__file__).parent
TASKS_DIR = ROOT / "tasks"
WORK_DIR = ROOT / "work"
RESULTS_FILE = ROOT / "results.json"

# Tells the model how to reply, so we can tell which code belongs in which file.
REPLY_FORMAT = """Reply with only the files you changed, each one complete, and no explanation.
Put a line with the file's path before each file, like this:

=== path/to/file.py ===
(the complete fixed file)

Use the same paths as above. Files you leave out stay as they are."""

# Describes the tool to the model. The model never runs anything itself: it asks us to
# run some code, and we send back what the code printed.
RUN_PYTHON_TOOL = {
    "type": "function",
    "function": {
        "name": "run_python",
        "description": (
            "Run Python code in a folder that contains the program's files, and return what "
            "it prints. The files are already there, so import them instead of pasting them "
            "in. You can edit them to try out a fix, and your edits stay for the next call. "
            "Only the files in your final reply count."
        ),
        "parameters": {
            "type": "object",
            "properties": {"code": {"type": "string", "description": "The code to run."}},
            "required": ["code"],
        },
    },
}

TOOL_HINT = """Before you reply, use the run_python tool to find the bugs and check your fix."""

NO_CALLS_LEFT = f"""You can't run any more code. Send your fix now.

{REPLY_FORMAT}"""

# Read GROQ_API_KEY from the .env file into the environment.
load_dotenv(ROOT / ".env")


def ask_model(messages, tool_choice="auto"):
    """Send the conversation so far to the model. Return (message, why it ended).

    tool_choice is "auto" (the model decides), "required" (it must run code) or "none"
    (it can't run code, so its reply has to be the fix).
    """
    # Groq accepts the same requests as OpenAI, so we only change the URL and key.
    client = OpenAI(
        base_url="https://api.groq.com/openai/v1",
        api_key=os.environ["GROQ_API_KEY"],
        # If Groq is busy or a rate limit is reached, wait and try again up to 6 times.
        max_retries=6,
    )
    # Only mention the tool if it's switched on.
    options = {"tools": [RUN_PYTHON_TOOL], "tool_choice": tool_choice} if USE_TOOL else {}
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        max_completion_tokens=MAX_REPLY_TOKENS,
        temperature=TEMPERATURE,
        **options,
    )
    choice = response.choices[0]
    # finish_reason is "stop" for a normal ending, or "length" if a limit cut the reply off.
    return choice.message, choice.finish_reason


def strip_code_fences(reply):
    """Return the code inside a Markdown code fence, or the whole reply if there is none."""
    # Matches an opening ``` line (such as ```python), the code, then a closing ```.
    match = re.search(r"```[^\n]*\n(.*?)```", reply, re.DOTALL)
    if match:
        reply = match.group(1)
    # Remove a closing fence left behind if one fence was wrapped around several files.
    return reply.strip().removesuffix("```").rstrip() + "\n"


def read_code(task_dir):
    """Return {path: code} for every Python file in the task, except the tests."""
    files = {}
    for path in sorted(task_dir.rglob("*.py")):
        name = path.relative_to(task_dir).as_posix()
        if name != "test_task.py":
            files[name] = path.read_text(encoding="utf-8")
    return files


def format_files(files):
    """Put all the files into one text, each with its path above it."""
    return "\n\n".join(f"=== {name} ===\n{code}" for name, code in files.items())


def parse_reply(reply, files):
    """Return {path: code} for the files in the reply. Empty means it wasn't usable."""
    # Splitting on the "=== path ===" lines gives: text before, path, code, path, code...
    parts = re.split(r"^=== (.+?) ===[ \t]*$", reply, flags=re.MULTILINE)
    changed = {
        name: strip_code_fences(code) for name, code in zip(parts[1::2], parts[2::2])
    }
    # With only one file, it's clear where the code goes even without a path line.
    if not changed and len(files) == 1 and reply.strip():
        changed = {name: strip_code_fences(reply) for name in files}
    # Only accept files from the task, so a reply can't overwrite the tests or anything else.
    if any(name not in files for name in changed):
        return {}
    return changed


def set_up_work(task_dir, files, include_tests):
    """Fill an empty work folder with the task, using the given version of its files."""
    # Start empty so nothing is left over from last time.
    if WORK_DIR.exists():
        shutil.rmtree(WORK_DIR)
    skip = ["prompt.md", "__pycache__"]
    if not include_tests:
        skip.append("test_task.py")
    shutil.copytree(task_dir, WORK_DIR, ignore=shutil.ignore_patterns(*skip))
    for name, code in files.items():
        (WORK_DIR / name).write_text(code, encoding="utf-8")


def run_in_work(arguments):
    """Run Python in the work folder. Return (succeeded, output)."""
    # Code written by the model has no need for the API key, so leave it out.
    environment = {k: v for k, v in os.environ.items() if k != "GROQ_API_KEY"}
    # Make Python print in UTF-8, so symbols such as arrows don't cause errors.
    environment["PYTHONUTF8"] = "1"
    try:
        result = subprocess.run(
            # sys.executable is the Python running this script, so we use the same one.
            [sys.executable, *arguments],
            cwd=WORK_DIR,
            env=environment,
            timeout=TIME_LIMIT,
            # Collect the output as text so we can show it to the model.
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="backslashreplace",
        )
    except subprocess.TimeoutExpired:
        return False, (
            f"Stopped after {TIME_LIMIT} seconds. The code may contain an infinite loop."
        )
    return result.returncode == 0, result.stdout


def grade_fix(task_dir, files):
    """Run the tests on the fixed files. Return (passed, output)."""
    set_up_work(task_dir, files, include_tests=True)
    # pytest succeeds only when all tests pass.
    return run_in_work(["-m", "pytest"])


def run_tool_call(call):
    """Run the code the model asked for, and return what it printed."""
    try:
        code = json.loads(call.function.arguments)["code"]
    except (ValueError, KeyError, TypeError):
        return "That tool call was not valid. Send the code as text in \"code\"."
    print(f"\nThe model runs:\n{code}", flush=True)

    _, output = run_in_work(["-c", code])
    output = output.strip() or "The code printed nothing."
    if len(output) > MAX_TOOL_OUTPUT:
        output = output[:MAX_TOOL_OUTPUT] + "\n(The rest was cut off.)"
    print(f"\nOutput:\n{output}", flush=True)
    return output


def get_reply(messages, task_dir, files, outcome):
    """Let the model run code until it sends its fix. Return (reply, why it ended)."""
    # Work on a copy, so later attempts don't resend every tool call. This saves tokens.
    messages = list(messages)
    calls_left = MAX_TOOL_CALLS if USE_TOOL else 0
    # Leave the tests out, so the model can't just read what they check.
    set_up_work(task_dir, files, include_tests=False)
    # Whether any of the model's code has run yet in this attempt.
    ran_code = False

    while True:
        # With no calls left, this is the model's last chance to send its fix.
        last_chance = calls_left == 0
        if last_chance:
            # Asking it to stop isn't enough: it sometimes calls the tool anyway, and the
            # attempt is lost. "none" makes the API refuse tool calls, so it must reply in text.
            tool_choice = "none"
        elif FORCE_FIRST_TOOL_CALL and not ran_code:
            # Make it run code before it can send a fix. If its call can't be read, this
            # stays on for the next request.
            tool_choice = "required"
        else:
            tool_choice = "auto"
        try:
            message, ending = ask_model(messages, tool_choice)
        except BadRequestError as error:
            # Groq refuses a tool call that is garbled. That's the model's mistake, so it
            # uses up a call. Any other error is passed on to run_task.
            if error.code != "tool_use_failed":
                raise
            print(f"Unusable tool call: {error}", flush=True)
            # This shouldn't happen on the last chance, since tool calls are refused then.
            if last_chance:
                return "", "tool_use_failed"
            calls_left -= 1
            outcome["tool_calls"] += 1
            messages.append(
                {
                    "role": "user",
                    "content": f"Your tool call could not be read. Calls left: {calls_left}",
                }
            )
            if calls_left == 0:
                messages.append({"role": "user", "content": NO_CALLS_LEFT})
            continue

        if not message.tool_calls or last_chance:
            # This is the fix. It can be empty (None), so fall back to empty text.
            return message.content or "", ending

        # Add the model's request to the conversation, followed by the result of each call.
        messages.append(
            {
                "role": "assistant",
                "content": message.content or "",
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.function.name,
                            "arguments": call.function.arguments,
                        },
                    }
                    for call in message.tool_calls
                ],
            }
        )
        for call in message.tool_calls:
            if calls_left > 0:
                calls_left -= 1
                outcome["tool_calls"] += 1
                output = run_tool_call(call)
                ran_code = True
            else:
                output = "This was not run, because there are no calls left."
            output += f"\n\nCalls left: {calls_left}"
            messages.append({"role": "tool", "tool_call_id": call.id, "content": output})
        if calls_left == 0:
            messages.append({"role": "user", "content": NO_CALLS_LEFT})


def read_work_edits(files):
    """Return {path: code} for the task files the model has changed in the work folder."""
    edits = {}
    for name, code in files.items():
        path = WORK_DIR / name
        if path.exists():
            now = path.read_text(encoding="utf-8", errors="replace")
            if now != code:
                edits[name] = now
    return edits


def run_task(task_dir):
    """Run one task folder. Return a dictionary describing how it went."""
    prompt = (task_dir / "prompt.md").read_text(encoding="utf-8")
    files = read_code(task_dir)
    instructions = f"{TOOL_HINT}\n\n{REPLY_FORMAT}" if USE_TOOL else REPLY_FORMAT

    # The model doesn't remember earlier requests, so we keep the conversation in this
    # list and send all of it each time.
    messages = [
        {
            "role": "user",
            "content": f"{prompt}\n\nHere is the code:\n\n{format_files(files)}\n\n{instructions}",
        }
    ]

    # We fill this in as we go. reply_endings holds why each reply ended, in order, and
    # fix_from where each attempt's fix came from: "reply", "work" or "none".
    outcome = {
        "result": "FAIL",
        "attempts": 0,
        "tool_calls": 0,
        "reply_endings": [],
        "fix_from": [],
    }

    for attempt in range(1, MAX_ATTEMPTS + 1):
        outcome["attempts"] = attempt
        # flush=True makes this line appear before we wait for the model.
        print(f"\n{task_dir.name}: attempt {attempt} of {MAX_ATTEMPTS}", flush=True)
        try:
            reply, ending = get_reply(messages, task_dir, files, outcome)
        except OpenAIError as error:
            # The request itself failed, for example because of a rate limit.
            print(f"Groq error: {error}", flush=True)
            outcome["result"] = "ERROR"
            return outcome
        print(f"Reply ended because: {ending}", flush=True)
        outcome["reply_endings"].append(ending)

        changed = parse_reply(reply, files)
        fix_from = "reply"
        if not changed and USE_TOOL:
            # The reply has no usable fix, for example because the model called the tool on
            # its last chance. It may have fixed the files in work/ with run_python, though,
            # so test those rather than lose the attempt. work/ is still as it left it.
            changed = read_work_edits(files)
            fix_from = "work"
            if changed:
                print("The reply had no usable fix, so the files the model edited in work/ "
                      "are tested instead.", flush=True)
        if not changed:
            fix_from = "none"
        outcome["fix_from"].append(fix_from)

        if changed:
            print(f"Files changed: {', '.join(changed)}", flush=True)
            # Keep fixes from earlier attempts, and add the new ones on top.
            files.update(changed)
            passed, output = grade_fix(task_dir, files)
        else:
            passed, output = False, "The reply did not follow the format, so no tests were run."
        print(output, flush=True)
        if passed:
            outcome["result"] = "PASS"
            return outcome

        # Add the failed fix and the test output, so the next attempt can learn from them.
        # A fix taken from work/ is shown as if the model had sent it.
        sent = format_files(changed) if fix_from == "work" else reply
        messages.append({"role": "assistant", "content": sent})
        messages.append(
            {
                "role": "user",
                "content": f"That did not pass. Here is the output:\n\n{output}\n\n{instructions}",
            }
        )

    return outcome


def save_run(run):
    """Add this run to the end of the list in results.json."""
    runs = []
    if RESULTS_FILE.exists():
        runs = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    runs.append(run)
    RESULTS_FILE.write_text(json.dumps(runs, indent=2) + "\n", encoding="utf-8")


def main():
    # Show odd characters as codes instead of crashing if the output can't display them.
    sys.stdout.reconfigure(errors="backslashreplace")
    started = datetime.now().isoformat(timespec="seconds")

    # Every folder inside tasks/ is one task. Sorting runs them in name order.
    task_dirs = sorted(path for path in TASKS_DIR.iterdir() if path.is_dir())

    # If a task name was typed after "python evalkit.py", run only that task.
    if len(sys.argv) > 1:
        wanted = sys.argv[1]
        names = [path.name for path in task_dirs]
        if wanted not in names:
            sys.exit(f"There is no task called {wanted}. Choose from:\n" + "\n".join(names))
        task_dirs = [TASKS_DIR / wanted]

    tasks = {task_dir.name: run_task(task_dir) for task_dir in task_dirs}

    # Print one line per task.
    print()
    for name, task in tasks.items():
        # Only a pass needs the attempt number.
        detail = f" (attempt {task['attempts']})" if task["result"] == "PASS" else ""
        print(f"{name}: {task['result']}{detail}")

    # Leave errors out of the scores, because they say nothing about the model's fixes.
    scored = [task for task in tasks.values() if task["result"] != "ERROR"]
    passed = [task for task in scored if task["result"] == "PASS"]
    first_try = [task for task in passed if task["attempts"] == 1]
    errors = len(tasks) - len(scored)

    print(f"\nFirst try: {len(first_try)}/{len(scored)}")
    print(f"After retries: {len(passed)}/{len(scored)}")
    if errors:
        print(f"Not scored because of errors: {errors}")

    save_run(
        {
            "started": started,
            "model": MODEL,
            "use_tool": USE_TOOL,
            "force_first_tool_call": FORCE_FIRST_TOOL_CALL,
            "temperature": TEMPERATURE,
            "first_try": len(first_try),
            "after_retries": len(passed),
            "scored": len(scored),
            "errors": errors,
            "tasks": tasks,
        }
    )
    print(f"Saved to {RESULTS_FILE.name}")


if __name__ == "__main__":
    main()
