# Bloop's note contract (S30, Dec 1) — for Ana

**From Sphinx (with Claude).** Built and tested in `harness/note_calls.py`, `harness/note_make.py`, `note.py`.

**Status.** Fixed. Raaghavi's words (Dec 1) are in `harness/note_words.py`, with Sphinx's three
changes; words nobody has written yet are marked PLACEHOLDER there. They reach the screens through
the calls, so the screens never hard-code them. Nothing in `docs/review_contract.md` changes.

## What a person sees

1. On a review item Zippy didn't lock, the person asks for a note. One screenshot at a time (D71).
2. **Bloop asks first** (D74): one question, two answers.
3. "Yes": no note, and Shyft says why. "No": Bloop copies the text. This can take minutes, so
   Stop must work.
4. Plain code hides what it finds (passwords, card numbers and four more kinds). The note says
   what was hidden and what Bloop doesn't catch. The picture stays beside the note (D52): both
   are in the person's Nook, in a Notes folder. The original screenshot is not touched.
5. Bloop sometimes can't read a screenshot. Then there is no note, and Shyft says so.

## Two quick calls: `harness/note_calls.py`

Same rules as section 6 of the review contract. They act on the **newest** review, take an item
id and nothing else, and give back plain words: never a path, never a file name. Neither calls a
model. Both answer at once.

| Call | Gives back |
|---|---|
| `note_question(item_id)` | `{"question", "yes", "no", "tell"}`: Bloop's question, the labels of the two answers, and one line saying what happens after "no". Raises `note_calls.Refused` (words for a person; nothing happened) when no note can be made from this item. |
| `note_result(item_id)` | `{"state", "why", "text", "hidden", "lines", "where"}`. Never raises. |

`note_question` refuses when: there is no review; the item isn't in it; Zippy locked it; the
screenshot changed or moved since the review; it already has a note (ask `note_result`);
there is no Nook; or it is not an item Rick described.

What `note_result` holds:

- `state`: `"made"` (a note exists), `"not_made"` (the last try ended without one), or `"none"`
  (nothing on record: never asked, unknown item, or stopped before the end).
- `why`: words for a person. Empty unless `state` is `"not_made"`. Examples (*placeholders*):
  "You said this shows a password, card, bank, ID or sign-in screen, so Bloop left it alone." ·
  "Bloop couldn't read this one. Nothing was saved, and the picture is unchanged."
- `text`: the note as saved, with hidden parts already replaced by marks such as
  `[hidden: password]`. Empty unless `"made"`. **These are a model's words: show them as text,
  never as HTML** (your `esc()`).
- `hidden`: `[{"what": "a password", "count": 1}]`, in plain words, most serious first. `[]` when
  nothing was hidden.
- `lines`: the note's own plain lines, in the order to show them: what Bloop hid (or that he hid
  nothing); that he can miss things and what he doesn't look for; that the picture is the original
  and the note is a copy. Show them with every note. They are also written into the note itself,
  under its text, with the name of its picture copy.
- `where`: one short phrase with no path, e.g. "In your Nook, in the Notes folder."

## One command: `note.py` (the long step)

```
python -u note.py ITEM_ID yes|no --bloop NAME
```

- Start it and stop it exactly like a sorting run: one job at a time, Apply and Undo wait while
  it runs, Stop ends it.
- `yes|no` is the person's own answer to Bloop's question. With `yes` it ends at once, with no
  model call, and records why there is no note.
- `--bloop NAME` is the name Zippy's measured build is under on this computer: the same name you
  pass as `--zippy`. (Bloop reads on that model, D65.)
- It prints a few lines for a person at a terminal. **The app doesn't read them.** When the
  process ends, for any reason, call `note_result(item_id)`: that is the answer.
- It needs what a run needs: Ollama running, cloud off, the model present. Check as you do
  before sorting. Our code refuses too.

## Rules the screens can rely on

1. No note is ever made from a locked screenshot, whatever the app sends.
2. The question comes before every note, and the answer is the person's: never a default.
3. A stopped or crashed command leaves no note and no half note. `note_result` says `"none"`.
4. One note per screenshot.
5. A note renames, moves and changes nothing of the person's. The note and a copy of the
   picture are new files in the Nook.
6. Made-up screenshots only for now, like sorting: a note needs a review, and only a `--review`
   run on the made-up set writes one.

## What I'd ask of the screen (the design is yours)

- "Bloop will try to copy the text", not "will copy". On one person's real screenshots, about
  15 of 38 gave no note (Nov 29).
- The two answers cost the same to press. No default. "Yes" is not styled as an error.
- A `"not_made"` is calm: the same place and style as a note, showing `why`.
- While it runs: elapsed time and Stop. No bar, because it is one long step.
- The picture comes from `review_picture(item_id)`, as today.
- This screen will show a model's copy of a screenshot's text in the everyday browser. That is
  fine on made-up screenshots. On real ones it waits for Shyft's own window (D38).

## A naming trap

In section 6, `note` is a short explanation attached to an item (`not_done: [{"id", "note"}]`).
Here the thing Bloop writes is always "Bloop's note", and its fields are `text` and `why`,
never `note`.

## Where it all lives

- The note and a copy of its picture: `Nook\Notes\` (D91). "Screenshot (1) - note.txt" beside
  "Screenshot (1).png"; a name already taken gets " (2)".
- One line per try in `Nook\Shyft's records\notes.jsonl` (D92): item id, run id, made or not made
  and why, what was hidden by kind and count, seconds, model. Never the copied words. No undo yet.

## Open, and not blocking you

- Which control starts it: "Turn into text" on one review item, or its own button.
- The question stays as ruled in D74 until Raaghavi rewords it:
  "Does this show a password, card, bank, ID or sign-in screen?"

## Making the Nook from Setup: `harness/nook_calls.py` (S30, Ana's finding)

A note needs a Nook, and before this only the terminal command could make one.

| Call | Gives back |
|---|---|
| `nook_state()` | `{"state", "words", "question", "yes", "no"}`. `state`: `"ready"`, `"offer"` (show `words`, then `question` with the two answers) or `"cannot"` (show `words` only). Changes nothing. Never raises. |
| `make_nook()` | `{"made", "lines"}`: plain words, the user folder written as "your user folder". Makes only what `nook_state()` offered. |

- Shyft never proposes a place that fails the OneDrive check (S20, D34). Inside OneDrive, or where
  Shyft couldn't check, the app offers nothing and says why. Choosing another place stays a terminal job.
- Words marked PLACEHOLDER in `harness/nook_calls.py` are Raaghavi's to rewrite.
