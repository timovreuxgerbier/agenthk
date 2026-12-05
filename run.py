# run.py — Housekeeping Agent entry point: the command line and the run loop.
# What happens to each screenshot (Zippy first, then Pip) lives in harness/pipeline.py.
#
#   python3 run.py                      propose for up to 3 screenshots, default model
#   python3 run.py gemma4:e4b 10        choose model and how many (caps: 10 files, 15 calls)
#   python3 run.py gemma4:e2b all       BATCH: every screenshot in the folder, caps lifted
#                                       (evaluation runs over a whole test set only)
#   python3 run.py gemma4:e2b all --zippy gemma4:e4b
#                                       S10: Zippy on its own model, Pip on the first one.
#                                       Without --zippy, both buddies use the same model.
#   python3 run.py gemma4:e2b all --one-by-one
#                                       S14: the old order (Zippy, Pip, Zippy, Pip...).
#                                       Without it, "all" runs go in chunks of 50: Zippy
#                                       looks at the chunk, then Pip (harness/batch.py).
#   python3 run.py gemma4:e2b 5 --review
#                                       S28: this run also writes review.json and its own copies.
#   python3 run.py score                compare the latest run against golden/golden.csv
#   python3 run.py score RUN_ID         compare an older run (its id is in the trace)
#   python3 run.py cost                 S11: time + tokens + cloud estimate, latest run
#   python3 run.py cost RUN_ID          the same for an older run (old runs: time only)
#
# It moves, renames and deletes NOTHING.
# S33 (D96): run.py hands a number back to whoever started it. 0: the run finished. 3: it never
# started. 4: a problem stopped it. 5: a cap stopped it. A run that started also leaves one line on
# record (harness/run_ending.py); the app asks for it with harness/run_calls.py, and reads no
# sentence to learn how a run ended (docs/run_contract.md). The words after run.py: run_args.py.

import sys
import time

from harness import schema, prefilter, context, trace, caps, gate, pipeline, batch, where_check, records, review_write, door, home_words, memory
from harness.one_line import one_line
from harness import run_ending
from harness.run_args import ONE_BY_ONE, REVIEW, read_args

# Windows terminals default to a code page that crashes on emoji in model output.
sys.stdout.reconfigure(encoding="utf-8")


def batch_caps():
    """Caps for ONE evaluation run over the whole folder. Normal runs never use this:
    the proposal's limits (10 files, 15 calls, 5 minutes) stay the default."""
    total = len(prefilter.pick_screenshots(10 ** 6, batch=True))   # S40: never the door
    limits = caps.RunCaps(max_files=total, max_calls=2 * total + 10, max_seconds=6 * 3600)
    print("BATCH MODE: evaluation run over the whole folder (" + str(total) + " files).")
    print("Caps lifted for this run only: up to " + str(limits.max_calls) + " model calls, "
          + str(limits.max_seconds // 3600) + " hours. Normal runs keep "
          + str(schema.MAX_FILES_PER_RUN) + " files, " + str(schema.MAX_CALLS_PER_RUN)
          + " calls, " + str(schema.MAX_RUN_SECONDS) + " s.\n")
    return limits, total


def _one_by_one(files, model, zippy_model, texts, copies, limits, run_id):
    """The order before S14: each screenshot goes through Zippy and Pip before the next.
    Returns pipeline.STOP when a cap stopped it (S33), as batch.run does."""
    for number, image in enumerate(files, start=1):
        label = "[" + str(number) + "/" + str(len(files)) + "] " + image.name
        if pipeline.handle(label, image, model, texts, copies, limits, run_id,
                           zippy_model) == pipeline.STOP:
            return pipeline.STOP
    return None


def propose(model, max_files, batch_mode=False, zippy_model=None, one_by_one=False, review=False):
    """One run. Returns the number run.py hands back (0 only for a run that finished)."""
    reading = door.reading(batch_mode)          # S40 (D112): Nook's door when it is open, else screenshots/
    if review and review_write.stop_before(reading):   # asked before any model call
        return run_ending.NOT_STARTED
    zippy_model = zippy_model or model
    texts = {"pip": context.read_spec(), "zippy": gate.read_instructions(), "memory": memory.load(reading)}   # S41: the door only
    for file_name, text in (("spec.md", texts["pip"]), ("zippy.md", texts["zippy"])):
        if text is None:
            print("Missing " + file_name + " in the project folder.")
            return run_ending.NOT_STARTED
    if batch_mode:
        limits, max_files = batch_caps()
    else:
        limits = caps.RunCaps()
    files = limits.limit_files(prefilter.pick_screenshots(max_files, batch_mode))
    if not files:
        print("No screenshots found. Put 1 to 3 .png or .jpg files in:")
        print("  " + str(reading))
        return run_ending.NOT_STARTED

    chunked = batch_mode and not one_by_one   # capped runs stay one by one (see batch.py)
    run_id = trace.new_run_id()
    who = "model " + model
    if zippy_model != model:
        who = "Zippy on " + zippy_model + ", Pip on " + model
    print("Run " + run_id + ": " + str(len(files)) + " screenshot(s), " + who)
    if chunked:
        print("Order: chunks of " + str(batch.CHUNK_SIZE) + ". Zippy looks at a chunk, then Pip"
              + " works through it, so each model loads once per chunk.")
    else:
        print("Order: one by one (Zippy, then Pip, for each screenshot).")
    print("Zippy looks first; Pip only sees what Zippy clears.")
    if reading != schema.SCREENSHOTS:
        print("Reading " + home_words.NAME + "'s folder " + home_words.DOOR + ": the originals, no copies.")
    print("Nothing will be moved, renamed or deleted.\n")
    where_check.report(where_check.places(reading))   # S19: where the files sit (OneDrive? encrypted disk?). Never stops a run.
    run_start = time.time()
    copies = prefilter.find_copies(files)
    step = batch.run if chunked else _one_by_one
    capped, problem = False, None
    try:
        capped = step(files, model, zippy_model, texts, copies, limits, run_id) == pipeline.STOP
    except pipeline.Stopped as stopped:
        problem = str(stopped)

    # S33: one record of how it ended. The sentences, the exit number and the line on record all
    # come from it. A cap no longer prints "Done."; a run that really finished prints it as before.
    ending = run_ending.of_run(run_id, len(files), time.time() - run_start, limits, capped, problem)
    for line in run_ending.lines(ending, records.where_words("Shyft's code folder")):   # S21: the home, or where it was before 0.3
        print(one_line(line))   # S34, tripwire 15: Ollama's own error text can hold a line break
    if problem is None:
        print(limits.summary())
        if review:
            review_write.after_run(run_id, door=None if reading == schema.SCREENSHOTS else reading)
    return run_ending.close(ending)   # written last: a run that breaks before this line leaves no record


def main():
    """Returns the number run.py hands back. score and cost are not runs: 0."""
    args = sys.argv[1:]
    if args and args[0] == "score":
        from eval import score
        score.main(args[1] if len(args) > 1 else None)
        return 0
    if args and args[0] == "cost":
        from eval import cost
        cost.main(args[1] if len(args) > 1 else None)
        return 0
    try:
        model, zippy_model, max_files, batch_mode = read_args(args)
    except ValueError as problem:
        print(problem)
        return run_ending.NOT_STARTED
    return propose(model, max_files, batch_mode, zippy_model, ONE_BY_ONE in args, REVIEW in args)


if __name__ == "__main__":
    sys.exit(main())
