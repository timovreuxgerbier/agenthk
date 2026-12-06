# dev/sim_standins.py — S41: stand-in buddies for a REHEARSAL of dev/simulate_learning.py. DEV ONLY.
# No model is called. Zippy locks what the made-up set made private; Rick names a page after its title;
# the stand-in second look puts the first word of its first example in front. It tests the script's
# plumbing and counting, and says nothing about how Rick behaves.

import json
import re
from unittest import mock

from harness import context, router, schema


def patches(made):
    def messages(spec, image, instruction=context.USER_INSTRUCTION):
        return [{"role": "user", "content": instruction, "file": image.name}]

    def ask(model, said, shape=None):
        if shape == schema.RENAME_SHAPE:
            system, user = said[0]["content"], said[1]["content"]
            mine = re.search(r"Your name: ([a-z0-9-]+)", user).group(1)
            firsts = re.findall(r"  ->  ([a-z0-9]+)", system)
            name = mine if not firsts or mine.startswith(firsts[0]) else firsts[0] + "-" + mine
            return json.dumps({"new_name": name})
        case = made[said[-1]["file"]]
        if shape == schema.GATE_SHAPE:
            return json.dumps({"kind": "private_message" if case["action"] == "sensitive" else "none",
                               "confidence": 0.9})
        title = (case["chrome"][1] if case.get("chrome") else case["tpl"]).split("—")[-1]
        return json.dumps({"reason": "A " + case["tpl"] + " page: " + title + ".", "new_name": title,
                           "why_saved_guess": "A guess.", "action": case["action"], "confidence": 0.9})
    return [mock.patch.object(context, "build_messages", messages), mock.patch.object(router, "ask", ask)]
