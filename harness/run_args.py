# harness/run_args.py — S33: the words after run.py. Moved out of run.py, unchanged, so that
# run.py (the team's shared file) stays under 150 lines. The ways to start a run are listed at
# the top of run.py. run.py still offers read_args under its old name (run.read_args).

from harness import schema

ONE_BY_ONE = "--one-by-one"
REVIEW = "--review"   # S28 (D83): only a run started with this word writes a review


def read_args(args):
    """Turn the words after run.py into (pip_model, zippy_model, max_files, batch_mode).
    --zippy MODEL may appear anywhere; without it Zippy uses Pip's model (as before S10).
    --one-by-one is read in main(), so this keeps returning four things."""
    args = [word for word in args if word not in (ONE_BY_ONE, REVIEW)]
    zippy_model = None
    if "--zippy" in args:
        at = args.index("--zippy")
        if at + 1 >= len(args):
            raise ValueError("--zippy needs a model name, for example: --zippy gemma4:e4b")
        zippy_model = args[at + 1]
        del args[at:at + 2]
    model = args[0] if args else schema.DEFAULT_MODEL
    batch_mode = len(args) > 1 and args[1].lower() == "all"
    max_files = schema.DEFAULT_MAX_FILES
    if len(args) > 1 and not batch_mode:
        try:
            max_files = int(args[1])      # any number is still clipped to the 10-file cap
        except ValueError:
            raise ValueError("After the model, write a number or 'all', not: " + args[1])
    return model, zippy_model or model, max_files, batch_mode
