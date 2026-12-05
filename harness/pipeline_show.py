# harness/pipeline_show.py — Lane: Sphinx. S34: split out of harness/pipeline.py (146 lines) for
# tripwire 15. What a person reads about one screenshot's proposal. Every value Rick wrote goes
# through one_line() (harness/one_line.py), so his words can never print a line of their own.
# The labels ("  Action:      " ...) are unchanged: the app and the kit read them.

from harness import naming
from harness.one_line import one_line


def show(proposal, problems, flagged, file_name, verdict):
    if proposal is None:
        print("  REJECTED by code check: " + ", ".join(problems))
        return
    print("  Action:      " + one_line(proposal.get("action")))
    new_name = naming.gated_rename(proposal, file_name, verdict)
    if new_name:
        print("  Rename to:   " + one_line(new_name) + "  (name had no meaning)")
    if proposal.get("action") == "sensitive":
        print("  (Pip called it sensitive: its description is not shown or stored.)")
    else:
        print("  Reason:      " + one_line(proposal.get("reason")))
        print("  Why saved:   " + one_line(proposal.get("why_saved_guess")) + "  (a guess)")
    print("  Confidence:  " + one_line(proposal.get("confidence")))
    if problems:
        print("  CODE CHECK:  " + ", ".join(problems))
    if flagged:
        print("  FLAGGED for review: the agent is unsure.")
