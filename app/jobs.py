# app/jobs.py — Lane: Ana. Stage 2 of the Windows app plan: Shyft gets itself ready, and sorts.
# One job at a time:
#   get_ready()  downloads the model files that are missing, through Ollama's own API, with progress.
#   sort()       starts the team's run.py on the made-up test set, and follows its progress.
#   stop()       stops the job. Nothing is half-moved: Stage 2 never moves anything (run.py only proposes).
# The screens only ever see numbers and the team's own plain words: no file names, no paths.
# This file writes, moves and deletes nothing itself, and builds no path to a person's files (D38).
# Python standard library only.

import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request

from app import checks

RUN_LINE = re.compile(r"^Run (\S+): (\d+) screenshot\(s\), ")   # Stage 3: the run's id, to match its review (pinned by Sphinx)
SAVED, NO_REVIEW = "Review saved: ", "No review: "                 # the run's last line with --review (stage 0.4)
LABEL = re.compile(r"^\[(\d+)/(\d+)\] .+? \.\.\. (Zippy is looking|locked, Pip skips it|Pip's turn)\s*$")
TOOK = re.compile(r"^\s+Took [\d.]+ seconds")                   # every screenshot's last line, locked ones too
RICK_STEP = ("  Pip is thinking", "  Exact copy of ")           # Rick's step began (one by one, there's no "Pip's turn")
RICK_SKIPPED = "  Pip took over 5 minutes"                      # Rick gave up on this one: it still counts as looked at
# The only lines run.py prints on purpose when a run ends early (harness/pipeline.py, caps.py, run.py).
# Only these reach the screen. Any other last line (a crash, a file's address, Rick's words) does not.
OURS = (NO_REVIEW, "CLOUD LOCK: ", "The model isn't downloaded.", "Ollama returned an error: ",
        "Can't reach Ollama.", "No screenshots found.")
CAPS = re.compile(r"^Stopped before .+: ((call|time) limit reached \(\d+ [a-z ]+ per run\))$")
UNKNOWN_STOP = "The run stopped before the end, for a reason Shyft didn't expect."
RUN = "run.py"            # the team's script, in the project folder (tests point this at a stand-in)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)   # Windows: run.py works without a window of its own

_lock = threading.Lock()
_last_review = {"run_id": None}   # the run in this window whose review was saved: the only review the screens may see
_job = {"kind": None, "state": "idle"}
_process = None
_stop = threading.Event()


def review_run():
    """The id of the run in this window whose review was saved, or None. Stage 3 shows only that review."""
    with _lock:
        return _last_review["run_id"]


def busy():
    """True while a download or a run is going: Apply and Undo wait for it."""
    with _lock:
        return _job.get("state") == "running"


def snapshot():
    """What the screens may see: numbers, states and the team's own words. Never file names."""
    with _lock:
        return json.loads(json.dumps(_job))


_own = threading.local()   # in a job's own thread: which job it works for


def _mine():
    """False in the thread of an older job that was stopped while a newer one started: it must not touch
    the newer job (its late progress, or "stopped", would land on the new run's screen)."""
    job = getattr(_own, "job", None)
    return job is None or job is _job


def _set(**changes):
    with _lock:
        if _mine():
            _job.update(changes)


def _start(kind, work, **fields):
    """Start a job unless one is running. Returns (True, snapshot) or (False, why)."""
    global _job
    with _lock:
        if _job.get("state") == "running":
            return False, "Shyft is already busy. Wait for it, or press Stop."
        _stop.clear()
        _job = dict({"kind": kind, "state": "running", "message": "", "started": time.time()}, **fields)
        job = _job

    def run():
        _own.job = job   # this thread works for this job only
        work()
    threading.Thread(target=run, daemon=True).start()
    return True, snapshot()


def stop():
    """Stop whatever is running. Safe to call when nothing runs."""
    _stop.set()
    process = _process
    if process is not None and process.poll() is None:
        process.terminate()
    with _lock:
        if _job.get("state") == "running":
            _job.update(state="stopped", message="Stopped. Nothing was moved.")


# ---- Getting ready: the missing model files ----
def get_ready():
    """Download the model files that aren't here. A different build is NOT replaced: that is someone's
    own model, and the person decides (the screen says so)."""
    status = checks.status()
    if not status["ollama"]["running"]:
        return False, "Ollama isn't running. Open it (the llama icon), then try again."
    missing = [m for m in status["models"] if not m["found"]]
    if not missing:
        return False, "Nothing to download."
    return _start("get-ready", lambda: _download(missing), buddy=None, gb_done=0.0,
                  gb_total=round(sum(m["gb"] for m in missing), 1))


def _download(models):
    done_before = 0.0
    try:
        for m in models:
            _set(buddy=m["buddy"])
            layers = {}
            request = urllib.request.Request(checks.OLLAMA + "/api/pull", method="POST",
                                             data=json.dumps({"model": m["pull"]}).encode("utf-8"),
                                             headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(request, timeout=60) as response:
                for raw in response:
                    if _stop.is_set():
                        return
                    line = json.loads(raw.decode("utf-8") or "{}")
                    if line.get("error"):
                        return _set(state="failed", message="The download stopped: " + str(line["error"])
                                    + ". Try again: it carries on where it stopped.")
                    if line.get("total"):
                        layers[line.get("digest", "")] = (line.get("completed", 0), line["total"])
                        got = sum(c for c, _ in layers.values()) / checks.DISK_GB
                        _set(gb_done=round(done_before + got, 2))
            done_before += m["gb"]
        after = checks.status()
        wrong = [m["buddy"] for m in after["models"] if m["found"] and not m["matches"]]
        if wrong:
            return _set(state="failed", message=" and ".join(wrong) + " downloaded, but it isn't the build Shyft "
                        "was measured with. Please tell the Shyft team.")
        _set(state="done", gb_done=round(done_before, 1), message="Both models are here, the exact builds Shyft was measured with.")
    except Exception as problem:   # noqa: BLE001 (a cut connection must end in plain words, not a crash)
        if not _stop.is_set():
            _set(state="failed", message="The download stopped (" + type(problem).__name__ + "). Check the "
                 "internet connection and try again: it carries on where it stopped.")


# ---- Sorting: the team's run.py, on the made-up test set only ----
def loaded_set():
    """The team's own answer to "which test set is in screenshots/?" ("real" when nobody chose one)."""
    sys.path.insert(0, str(checks.ROOT))
    from dev import use_set
    return use_set.active()


def model_check():
    """(why it can't run, or None; the status). What any model call needs: Ollama running, its cloud off,
    the two measured builds here. Sorting and Bloop's note both ask this first."""
    status = checks.status()
    o = status["ollama"]
    if not o["running"]:
        return "Ollama isn't running. Open it (the llama icon), then try again.", status
    if o["cloud"] == "too_old":
        return "This Ollama can't say whether its cloud is off. Update it from ollama.com/download.", status
    if o["cloud"] == "on":
        return "Ollama's cloud is on, so Shyft would refuse to run. " + o["cloud_fix"], status
    if not all(m["matches"] for m in status["models"]):
        return "A model is missing or isn't the build Shyft was measured with. Go back to Get Shyft ready.", status
    return None, status


SHORT = 7   # the short run (Timo, Dec 1): the 7 newest made-up screenshots. 7 or fewer stays under the call cap (Sphinx).


def sort(count=None):
    """Start run.py with the two measured builds, by the names they are under (found by id, D27) on the made-up test set. Refuses, in plain
    words, when a run couldn't work: the wrong set loaded, models missing, the cloud on."""
    if loaded_set() != "synthetic":
        return False, ("Stage 2 only sorts the made-up test screenshots, and they aren't loaded. "
                       "Load them with: python3 dev/use_set.py synthetic")
    why, status = model_check()
    if why:
        return False, why
    zippy, rick = (m["name"] for m in status["models"])   # the name each measured build is under (found by id)
    how_many = str(SHORT) if count == SHORT else "all"   # anything else is refused by the server before this
    command = [sys.executable, "-u", RUN, rick, how_many, "--zippy", zippy, "--review"]   # stage 0.4: it writes its own review
    started = _start("sort", lambda: _follow(command), total=0, zippy_done=0, done=0, phase="starting",
                  notice=[], seconds=0, run_id=None, review=None, short=count == SHORT)
    if started[0]:
        with _lock:
            _last_review["run_id"] = None   # a new run replaces the review: the old one is never shown again
    return started


def _follow(command):
    """Run run.py and turn its own lines into numbers for the screens."""
    global _process   # the job's own process stays in `process`: a stopped job ending late can't touch a new one
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    try:
        process = _process = subprocess.Popen(command, cwd=str(checks.ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, encoding="utf-8", errors="replace", env=env, creationflags=NO_WINDOW)
    except OSError as problem:
        return _set(state="failed", message="Couldn't start Shyft's run (" + type(problem).__name__ + ").")
    if _stop.is_set() or not _mine():   # Stop (or Quit) came while the process was starting (Sphinx, Dec 1):
        process.terminate()               # stop() found no process yet, so end it here. After this line,
                                          # stop() finds it and ends it itself.
    notice, in_notice, last_words, finished = [], False, "", False
    zippy_seen, rick_done, current = set(), set(), None   # by screenshot number: each one counts once
    for line in process.stdout:
        line = line.rstrip("\n")
        if line.startswith("WHERE YOUR FILES ARE"):
            in_notice = True
        if in_notice:
            if line.strip():
                notice.append(line.strip())
                continue
            in_notice = False
            _set(notice=notice)
        hit = LABEL.match(line)
        if hit:   # "[3/7] ... Zippy is looking", and in a full run later "[3/7] ... Pip's turn" (or "locked")
            current, total, what = int(hit.group(1)), int(hit.group(2)), hit.group(3)
            if what == "Zippy is looking":
                zippy_seen.add(current)
                _set(total=total, zippy_done=len(zippy_seen), phase="zippy")
            else:
                _set(total=total, phase="rick")
        elif line.startswith(RICK_STEP):   # a short run goes one by one: Rick's turn shows only here
            _set(phase="rick")
        elif (TOOK.match(line) or line.startswith(RICK_SKIPPED)) and current is not None:
            rick_done.add(current)   # a locked one ends with "Took" too: counted once (Sphinx, Dec 2: "Rick 114 of 91")
            _set(done=len(rick_done))
        elif line.startswith("Done. Total "):
            finished = True
        elif RUN_LINE.match(line):
            _set(run_id=RUN_LINE.match(line).group(1))
        elif line.startswith(SAVED):
            _set(review=True)
        elif line.startswith(NO_REVIEW):
            last_words = line.strip()
            _set(review=False)
        elif line.strip():
            last_words = ours(line.strip()) or last_words   # the latest of our lines; others never replace it
        _set(seconds=round(time.time() - snapshot().get("started", time.time())))
    process.wait()
    process.stdout.close()
    _process_end(finished, last_words, process)


def ours(line):
    """run.py's own words for an early stop, or "" for anything else. A cap keeps its reason, not the file name."""
    if line.startswith("No screenshots found."):
        return "No screenshots found."            # the next line is the folder's address: never shown
    caps = CAPS.match(line)
    if caps:
        return caps.group(1) + "."
    return line if line.startswith(OURS) else ""


def _looked():
    """What they looked at, said truly: a short run is 7 of the 91, never "every" (Sphinx, Dec 2)."""
    job = snapshot()
    if job.get("short"):
        return "Rick and Zippy looked at the %d made-up screenshots in this short run." % (job.get("total") or SHORT)
    return "Rick and Zippy looked at every made-up screenshot."


def _process_end(finished, last_words, process=None):
    global _process
    if _process is process:   # only this job's own process: a newer job keeps its own
        _process = None
    if not _mine() or _stop.is_set():   # stopped (and maybe replaced by a newer job): nothing more to say
        return
    if finished and snapshot().get("review"):
        with _lock:
            if _mine():
                _last_review["run_id"] = _job.get("run_id")
        _set(state="done", phase="done", message=_looked() + " Nothing was moved yet: their suggestions are ready for you.")
    elif finished:   # finished, but no review: the team's own words for why, if it printed them
        _set(state="done", phase="done", message=_looked() + " Nothing was moved. "
             + (last_words if last_words else "There is no review for this run."))
    else:   # the team's own words for why it stopped (a cap, the cloud lock, Ollama gone)
        _set(state="failed", message=(("The run stopped: " + last_words) if last_words else UNKNOWN_STOP) + " Nothing was moved.")


# ---- A quiet job: a command whose printed lines the screens don't read (Bloop's note, note.py) ----
def start_quiet(kind, command, **fields):
    """Start `command` as a job: one at a time, Stop ends it, like a run. Done when it ends, for any
    reason: what it made is asked of the team's own calls afterwards, never read from its lines."""
    return _start(kind, lambda: _quiet(command), seconds=0, **fields)


def _quiet(command):
    global _process
    env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    try:
        process = _process = subprocess.Popen(command, cwd=str(checks.ROOT), stdout=subprocess.DEVNULL,
                                              stderr=subprocess.DEVNULL, env=env, creationflags=NO_WINDOW)
    except OSError as problem:
        return _set(state="failed", message="Couldn't start it (" + type(problem).__name__ + ").")
    if _stop.is_set() or not _mine():   # Stop came while it was starting
        process.terminate()
    started = time.time()
    while True:
        try:
            process.wait(timeout=1)
            break
        except subprocess.TimeoutExpired:
            _set(seconds=round(time.time() - started))
    if _process is process:
        _process = None
    if _mine() and not _stop.is_set():
        _set(state="done", seconds=round(time.time() - started))
