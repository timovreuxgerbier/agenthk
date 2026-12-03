# tests/test_run_counts.py — Lane: Sphinx. S33 (D96): "done" counts THIS run's screenshots, safely.
#   python3 -m unittest tests.test_run_counts
# Added after the freeze (the frozen files are unchanged). Breaking the count on purpose showed that
# no frozen test had an older run in the trace: every stand-in run started from an empty one. On a
# real computer the trace holds every earlier run, so that is the case that matters.

from tests.run_world import RunWorld


class TestTheCount(RunWorld):
    def test_an_earlier_runs_lines_are_not_counted(self):
        self.ran("20200101-000000", ["open", "open"])                    # two lines from an earlier run
        number, lines = self.go()
        record = self.one_record()
        self.assertEqual((number, record["ended"], record["done"], record["planned"]), (0, "finished", 2, 2))

    def test_a_trace_line_that_cannot_be_read_does_not_break_the_ending(self):
        self.trace.write_text('{"run_id": "20200101-000000", "file": "x.png"}\nnot json at all\n[1, 2]\n',
                              encoding="utf-8")
        number, lines = self.go()
        record = self.one_record()
        self.assertEqual((number, record["ended"], record["done"], record["planned"]), (0, "finished", 2, 2))
