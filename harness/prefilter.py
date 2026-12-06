# harness/prefilter.py — Lane: Raaghavi (before the model)
# Decides WHICH screenshots go to the model this run.
# Later: skip files listed in seen.json.

from harness import door, schema


def pick_screenshots(max_files, batch=False):
    """Return up to max_files image paths from the folder this run reads, newest first
    (by date modified), so a full folder never hides the latest screenshots.
    S40 (D112): that folder is Nook's door when it is open (never for an evaluation run,
    batch=True), and then screenshots a receipt already holds are left out (door.py, rule 4)."""
    folder = door.reading(batch)
    if folder == schema.SCREENSHOTS:
        folder.mkdir(exist_ok=True)
    images = sorted(
        (p for p in folder.iterdir()
         if p.is_file() and p.suffix.lower() in schema.IMAGE_TYPES),
        key=lambda p: (p.stat().st_mtime, p.name),
        reverse=True,
    )
    if folder != schema.SCREENSHOTS:
        images = door.not_handled(folder, images)
    return images[:max_files]


def find_copies(batch):
    """Return {path: original file name} for screenshots in the batch that are exact
    byte-for-byte copies of an older screenshot. Copies need no model call: the model
    sees one image at a time, so it can never notice a duplicate (Nov 10 runs)."""
    import hashlib
    folder = batch[0].parent if batch else schema.SCREENSHOTS   # S40: the folder that was read
    images = sorted(
        (p for p in folder.iterdir()
         if p.is_file() and p.suffix.lower() in schema.IMAGE_TYPES),
        key=lambda p: (p.stat().st_mtime, len(p.name), p.name),
    )
    first_seen, copies = {}, {}
    for path in images:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in first_seen:
            copies[path] = first_seen[digest]
        else:
            first_seen[digest] = path.name
    return {p: copies[p] for p in batch if p in copies}
