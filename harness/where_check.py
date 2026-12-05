# harness/where_check.py — Lane: Sphinx. S19, stage 0.1 of the home base (D34).
# Before each run, Shyft says in plain words where the files it works on sit:
# inside OneDrive or not (harness/sync_check.py), and whether Windows says the disk is
# encrypted (harness/disk_check.py). It is a notice, not a gate: the run always goes on,
# and a check that fails says "couldn't check" instead of stopping anything.
#
# Rules for the words (S19 brief):
# - No folder paths and no user names: testers send their run output back.
# - Say exactly what was checked, so "no sign" is never read as "safe".
# - "Encrypted" only when Windows says so. Shyft encrypts nothing.
# S20: the home (harness/home.py) is checked too. Dec 4: its line, and the records line, are gone.

from harness import disk_check, home, home_words, schema, sync_check

PLACES = [
    ("Your screenshots folder", schema.SCREENSHOTS),
    ("Shyft's own folder", schema.ROOT),
]
# Dec 4 words (Sphinx's message; the claims sheet decides each line): one calm line when every
# folder is clear; a folder found inside OneDrive (or not checked) always gets a line naming it.
HEADING = "Before Rick looked, Shyft checked where your files live."   # app/jobs.py finds the box by it
CLEAR = "No sign of a OneDrive copy."
SCOPE = "iCloud, Dropbox and Google Drive aren't checked yet."
GOES_ON = "The run goes on either way."


def sync_line(label, result):
    answer, reason = result
    if answer == sync_check.INSIDE:
        return (label + " is inside your OneDrive folder: while OneDrive is on, these files are "
                "copied to Microsoft's cloud.")
    if answer == sync_check.NO_SIGN:
        return label + ": no sign of a OneDrive copy."
    return label + ": couldn't check (" + str(reason) + ")."


def disk_line(result):
    answer, reason = result
    if answer == disk_check.ENCRYPTED:
        return "Windows says this laptop's disk is encrypted."   # Sphinx's ruling, Dec 4
    if answer == disk_check.NOT_ENCRYPTED:
        return "Windows says this laptop's disk isn't encrypted. Someone with the laptop in hand could read these files."
    return "Couldn't tell whether this laptop's disk is encrypted (" + str(reason) + ")."


def lines(sync_results, disk_result, home_state=None):
    """The notice, as a list of lines. sync_results: [(label, (answer, reason)), ...].
    home_state: (state, result) from home.state() (S20): the Nook is checked too, but gets a line
    only if it isn't clear. The code folder and records lines are gone (Dec 4)."""
    checked = list(sync_results)
    if home_state is not None and home_state[1] is not None:
        checked.append((home_words.NAME, home_state[1]))
    clear = [label for label, r in checked if r and r[0] == sync_check.NO_SIGN]
    other = [(label, r) for label, r in checked if not (r and r[0] == sync_check.NO_SIGN)]
    out = [HEADING]
    if checked and not other:
        out.append("  " + CLEAR)                      # every folder: no sign
    else:
        out += ["  " + sync_line(label, r) for label, r in other]   # each one named
        if clear:
            out.append("  No sign of a OneDrive copy: " + ", ".join(clear) + ".")
    out.append("  " + disk_line(disk_result))
    out.append("  " + SCOPE)
    out.append("  " + GOES_ON)
    return out


def places(screenshots):
    """S40: the folder this run reads (Nook's door, or screenshots/), then Shyft's own folder."""
    return [("Your screenshots folder", screenshots), PLACES[1]]


def report(places=PLACES):
    """Print the notice. Never raises: a broken check must not stop a run."""
    try:
        sync_results = [(label, sync_check.check(folder)) for label, folder in places]
        disk_result = disk_check.check(places[0][1])
        text = lines(sync_results, disk_result, home.state())   # S20: the home is checked too
    except Exception as problem:            # noqa: BLE001 (on purpose: notice, not gate)
        text = [HEADING, "  Couldn't check this time (" + type(problem).__name__ + ").", "  " + GOES_ON]
    print("\n".join(text) + "\n")
