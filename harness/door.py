# harness/door.py — Lane: Sphinx. S40 (D112, build A): Nook's front door.
#
# The proposal's "Screenshots For Sorting": a folder inside Nook that the person routes new
# screenshots into, in Windows' own settings. Shyft changes no system setting.
#
# Rules (S40 brief, Sphinx):
# 1. The door is opened by one command (python3 -m harness.home_cli door), only inside Nook.
#    It existing is the switch: with it, a run reads it; without it, everything is as before.
# 2. Shyft works on the originals in the door: no copies. To Be Deleted is in Nook, next to it.
# 3. Its place always comes from home.where() (D38), never from a path written in a file.
# 4. A screenshot whose fingerprint is in a receipt that wasn't undone (renamed, kept or moved)
#    is not offered again. "Not now", not done and undone ones come back.
# 5. Evaluation runs (batch, the golden set) never read it: they read screenshots/.
# 6. Her existing screenshots are never read (D115): only what lands in the door.

from harness import home, home_words as words, ids, receipt, review_write, schema

SOURCE = "nook"                      # what a review made from the door says (review.json "source")
HANDLED = ("renamed", "kept", "moved")
UNREADABLE = ("Shyft couldn't read one of its receipts, so it won't look at " + words.DOOR
              + " until that receipt is looked at.")
NO_NOOK = "There is no " + words.NAME + " yet, so there is no door to open. Make it first: " + words.RUN + " -m harness.home_cli make"
PICTURES = "Shyft reads the pictures in it (PNG and JPG) and leaves any other file alone. Other files are in development."
OLD_LEFT = ("Your earlier folder, " + words.OLD_DOOR + ", is still there. Shyft doesn't read it any more: "
            "move what you want sorted into " + words.DOOR + ", and change your screenshot setting to the new folder.")
NOT_A_FOLDER = "Something named \"" + words.DOOR + "\" is in " + words.NAME + " and isn't a folder. Shyft left it alone."
ROUTE = ["To send new screenshots here, you change the settings yourself. On Windows 11 there are two doors",
         "(S40, found on the Legion):",
         "Snipping Tool (Windows key + Shift + S, and Print Screen on most Windows 11 laptops):",
         "  1. Press Start, type Snipping Tool, and open it.",
         "  2. Press ... at the top right, then Settings.",
         "  3. Next to Screenshots folder, press Change and choose the folder above.",
         "Windows' own Screenshots folder (Windows key + Print Screen):",
         "  1. Press Windows key + R, type shell:Screenshots, press Enter.",
         "  2. Click Pictures in the address bar, right-click Screenshots, choose Properties.",
         "  3. On the Location tab, press Move..., choose the folder above, press Select Folder, then OK.",
         "     Windows asks whether to move all the files from the old location: answer No.",
         "     No Location tab: this door can't be moved on this laptop. Snipping Tool's still can.",
         "Your old screenshots stay where they are. Shyft never reads them.",
         "Check: take one screenshot each way, and look in the folder above.",
         "To stop: point each setting back where it was."]


def _nook():
    place = home.where()
    return place if place is not None and place.is_dir() else None


def folder():
    """The door (a Path), or None: no Nook, or no door in it."""
    nook = _nook()
    door = nook / words.DOOR if nook else None
    return door if door is not None and door.is_dir() and not door.is_symlink() else None


def reading(batch=False):
    """The one folder a run reads: the door when it is open (never for an evaluation run), else screenshots/."""
    door = None if batch else folder()
    return door or schema.SCREENSHOTS


def bin_folder():
    """To Be Deleted for the door's screenshots: inside Nook, next to the door."""
    return _nook() / words.BIN


def handled(door):
    """Fingerprints of the screenshots a receipt about the door holds, from receipts not undone.
    Raises ValueError (or OSError) when a receipt can't be read."""
    seen = set()
    for _, record in receipt.all_records(door):
        if not record.get("undone"):
            seen.update(step["hash"] for step in record["steps"]
                        if step.get("outcome") in HANDLED and step.get("hash"))
    return seen


def not_handled(door, images):
    """images, without the ones already handled. An unreadable receipt: none, and one plain line."""
    try:
        seen = handled(door)
        return [image for image in images if ids.file_hash(image) not in seen]
    except (OSError, ValueError, KeyError, TypeError):
        print(UNREADABLE)
        return []


def review_folder(review):
    """The folder a review is about: the door (found through Nook) or that run's copies.
    Any other source is refused. Raises review_write.Problem."""
    source = review.get("source")
    if source == SOURCE:
        nook = _nook()
        if nook is None:
            raise review_write.Problem("there is no " + words.NAME)
        return nook / words.DOOR                 # may be missing: the caller says so
    if source is not None:
        raise review_write.Problem("this review is about a folder Shyft doesn't work in")
    return review_write.copies(review.get("run_id"))


def review_bin(review):
    """Where To Be Deleted is for this review's screenshots (None: inside its copies folder, as before)."""
    return bin_folder() if review.get("source") == SOURCE else None


def make():
    """Open the door inside Nook. Returns (made_or_there, lines). Never anywhere else."""
    nook = _nook()
    if nook is None:
        return False, [NO_NOOK]
    door = nook / words.DOOR
    if door.exists() and not door.is_dir():
        return False, [NOT_A_FOLDER]
    there = door.is_dir()
    door.mkdir(exist_ok=True)
    first = ("The door was already there: " if there else "Made the door: ") + str(door)
    old = [OLD_LEFT] if (nook / words.OLD_DOOR).is_dir() else []   # S43b: never moved or read, only pointed out
    return True, [first, PICTURES] + old + [""] + ROUTE
