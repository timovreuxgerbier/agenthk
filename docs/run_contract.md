# The run's ending contract (S33, Dec 3) — for Ana

**From Sphinx (with Claude).** Built and tested in `harness/run_ending.py`, `harness/run_calls.py`
and `run.py`. Decision D96.

**Why.** A run stopped by a cap printed "Done.", and the app and the tester kit both said
"finished" (Sophie's test, Dec 2; point 3 of the #30 review). The cause was ours: everything above
`run.py` learned how a run ended by reading its sentences, and `run.py` handed back 0 whatever
happened. A sentence is also something a model can print: on Dec 3, an answer whose reason held a
line break printed a line starting `Done. Total`, and no check objected. So the ending is now one
record. Code reads the record; the sentences are for a person. It is the pattern of Bloop's note.

## What `run.py` prints now (nothing you read today breaks)

| Ending | Before | Now |
|---|---|---|
| Finished | `Done. Total N seconds. Trace saved in …` | The same, word for word |
| A cap stopped it | `Stopped before …: time limit reached (300 seconds per run)`, then `Done. Total …` | The same `Stopped before …` line, then `Not finished: …` in place of `Done.` |
| A problem stopped it | Its own line, e.g. `  Can't reach Ollama. …` | The same line, then one `Not finished: …` line |
| It never started | Its own line (`No screenshots found.`, `No review: …`) | The same |

**With no change on your side** (ran `app/jobs.py` at `79ef7de` against it, stand-in models, the
made-up set): a short run that the time cap stops no longer ends as done. It ends as `failed` with
"The run stopped: time limit reached (… per run). Nothing was moved." A finished run and a run
Ollama drops out of behave exactly as before.

## One quick call: `harness/run_calls.py`

Same rules as the note's calls: it answers at once, calls no model, never raises, and gives back
fixed words, counts and plain words: never a path, never a file name.

| Call | Gives back |
|---|---|
| `run_result(run_id)` | `{"state", "why", "cap", "done", "planned"}` |

- `run_id`: the id from the run's first line (`Run <id>: …`), which you already keep.
- `state`: `"finished"`, `"stopped_by_cap"`, `"stopped_by_error"`, or `"none"`.
  `"none"` means nothing is on record for that id: the run crashed, was stopped from outside, is
  still going, or never started. **Nothing on record is never "finished".**
- `why`: words for a person. Empty when finished. For a cap, e.g. "Shyft stopped at its time limit
  after 2 of 7 screenshots." For a problem, the problem's own words (the line you show today).
- `cap`: `"calls"` or `"time"` when a cap stopped it, otherwise `None`.
- `done`, `planned`: the screenshots it got through, of how many. `done` is what a review of that
  run holds. **Say "all" or "the 7" only when they are equal**: a finished run can still have
  skipped one that got no answer (Rick took over 5 minutes).

Ask it when the run's process has ended, for any reason, as you ask `note_result`.

## The number `run.py` hands back (for the kit)

| Number | Meaning |
|---|---|
| 0 | The run finished. Nothing else is 0 any more |
| 3 | It never started (no screenshots, a missing instructions file, no made-up set for a review, words it can't use) |
| 4 | A problem stopped it (Ollama gone, a model missing, the cloud lock) |
| 5 | A cap stopped it |

1 and 2 stay Python's own (a crash, bad usage). `score` and `cost` are not runs: 0 as before.
Before S33 every ending above handed back 0. So, by reading `run_test.ps1`, a quick check that the
cloud lock stopped, or that could not reach Ollama, was also written down as "done".

## Rules you can rely on

1. The record is written last, after the review. A run that breaks before its end leaves none.
2. One line per started run, in `Shyft's records\runs.jsonl` in the Nook (with no Nook: beside
   `trace.jsonl`). Added to, never rewritten. It holds no file names.
3. A capped `--review` run still writes the review of what it got through. Whether the screens
   show it is yours to design.
4. The `Stopped before …: call/time limit reached (…)` line is unchanged, and so is `Done. Total`
   on a run that really finished.

## What I'd ask of the app and the kit (the design is yours)

- `finished` from `run_result`'s `state`, not from the line `Done. Total`.
- The Done message from `done` and `planned`.
- A cap is a result, not a failure: calm, showing `why`.
- Kit: the exit number alone now tells finished from stopped. Your line check can stay as a second
  one. `runs.jsonl` in a tester's results folder would let us score a test without reading logs.

## Still read from printed lines (not changed by this)

`Done. Total` (the app's "finished" until it asks `run_result`), the run's id, the progress lines
(`[3/7] … Zippy is looking`, `Took`, `Pip is thinking`), the where-notice, and `Review saved:` /
`No review:`. A model's words can still print lines like those.
Closing that (a model's words always on one line, never a line of their own) is the next step. It
needs `harness/pipeline.py` split first.

## Words

The sentences in `run_ending.py` and `run_calls.py` are placeholders for Raaghavi, except
`Done. Total`. No code reads them, and a test checks that none looks like a line code reads.
