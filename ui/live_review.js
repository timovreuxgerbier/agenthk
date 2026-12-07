// live_review.js: Stage 3. The review of the run that just finished, when the page was opened by Shyft's
// local server: its real pictures, Apply (the person's decisions become changes, on the made-up set's
// copies), what wasn't done and why, and Undo. All of it goes through Sphinx's harness/app_calls.py.
// Rules: names and notes go on the page as text, never markup. A locked picture is fetched only after
// "Show me". "Nothing changed" comes as the team's own words.
// Prototype (opened as a file): none of this runs; review.js keeps its "Download decisions.json".

var liveShown = null;   // the picture on screen now: its address is let go when the next one comes

// One picture, fetched with the key (an <img> can't send it), shown from this page's own memory.
function livePicture(id, showLocked, box) {
  var q = "/api/picture?id=" + encodeURIComponent(id) + (showLocked ? "&locked=show" : "");
  box.textContent = "";
  box.appendChild(liveEl("span", "small wait", "Loading the picture…"));
  fetch(q, { headers: { "X-Shyft-Key": LIVE.key }, cache: "no-store" })
    .then(function (r) { return r.ok ? r.blob() : Promise.reject(r.status); })
    .then(function (blob) {
      if (liveShown) URL.revokeObjectURL(liveShown);
      liveShown = URL.createObjectURL(blob);
      var im = document.createElement("img");
      im.src = liveShown;
      im.alt = showLocked ? "Locked screenshot you asked to see" : "The screenshot";
      box.textContent = ""; box.appendChild(im);
    }, function () {
      box.textContent = "";
      box.appendChild(liveEl("p", "small", "No picture: this screenshot changed or moved since the review."));
    });
}

function liveSend(path, body, cb) {
  fetch(path, { method: "POST", headers: { "X-Shyft-Key": LIVE.key, "Content-Type": "application/json" },
                body: body, cache: "no-store" })
    .then(function (r) { return r.json().then(function (j) { return r.ok ? j : Promise.reject(j.error || "Shyft didn't answer."); }); })
    .then(function (j) { cb(j); }, function (why) { cb(null, typeof why === "string" ? why : "Shyft didn't answer. Is its window still open?"); });
}

function liveName(id) {   // an item's name from the review, for "what wasn't done" and Undo's lists
  var it = (SAMPLE_REVIEW.items || []).filter(function (x) { return x.id === id; })[0];
  if (!it) return "A screenshot";
  if (it.state === "locked")   // contract section 4, rule 1: a locked one by its kind and date, never its name
    return (KIND_COPY[it.kind] || KIND_COPY.gate_error) + " Taken " + niceDate(it.file_date) + ".";
  return it.file;
}

// The last screen of the review, live: offer to make the changes (or nothing, if nothing was decided).
function liveDone(decisions) {
  var foot = document.querySelector("#s-done .body");
  var decided = decisions.filter(function (d) { return d.action; }).length;
  if (!decided) return;
  var main = foot.querySelector("button.main");
  main.className = "quiet"; main.textContent = "Not now";
  var go = liveEl("button", "main", "Make these changes");
  var note = liveEl("p", "small", SAMPLE_REVIEW.source === "nook" ? DOOR_COPY.apply   // S43: her originals
    : "On the copies of the made-up screenshots. You can undo all of it afterwards.");
  foot.insertBefore(note, main); foot.insertBefore(go, main);
  go.onclick = function () { liveApply(decisions, go); };
  go.focus();
}

function liveApply(decisions, button) {
  if (button) { button.disabled = true; button.textContent = "Making the changes…"; }
  var body = JSON.stringify({ contract: "0.2", run_id: SAMPLE_REVIEW.run_id, decisions: decisions });
  liveSend("/api/apply", body, function (r, why) {
    if (!r) return liveAfter("Nothing changed", why, [], null, decisions);
    if (r.recorded === false) return liveAfter("Shyft stopped", r.note || "Shyft stopped and couldn't write down what it changed.", [], null, null);
    var c = r.counts;
    liveAfter(r.stopped ? "Stopped partway" : r.not_done.length ? "Done, except for some" : "Done",
      c.renamed + " renamed · " + c.moved + " moved to To Be Deleted · " + c.kept + " kept · " + c.skipped + " for next time",
      r.not_done, r.can_undo, r.not_done.length ? decisions : null, "Not done yet", r.renamed || []);   // Sphinx, Dec 4
  });
}

function liveUndo(button) {
  button.disabled = true; button.textContent = "Putting things back…";
  liveSend("/api/undo", "{}", function (r, why) {
    if (!r) return liveAfter("Nothing was put back", why, [], true, null);
    if (r.nothing_to_undo) return liveAfter("Nothing to undo", "Everything is already as it was.", [], false, null);
    var later = r.not_yet || [];
    liveAfter(later.length ? "Put back, except for some" : "Everything from this review is back",
      r.put_back + " put back as it was." + (r.left_alone.length ? " " + r.left_alone.length + " left as they are." : ""),
      later.concat(r.left_alone || []), r.can_undo, null, later.length ? "Not back yet" : "Left as they are");
  });
}

// One calm results screen for Apply and Undo: a title, one line, the items that need a word, buttons.
function liveAfter(title, line, items, canUndo, again, listTitle, renamed) {
  var body = liveEl("div", "body");
  body.innerHTML = trio(48);
  body.appendChild(liveEl("h1", "", title));
  body.appendChild(liveEl("p", "sub", line));
  liveList(body, listTitle || "Not done", items);
  liveList(body, "Renamed", renamed);   // the second list: old name, then "Now called <new name>" (apply's reply)
  if (again) {
    var retry = liveEl("button", "quiet", "Try the rest again");
    retry.onclick = function () { liveApply(again, retry); };
    body.appendChild(retry);
  }
  if (canUndo) {
    var undo = liveEl("button", "quiet", "Undo all of it");
    undo.onclick = function () { liveUndo(undo); };
    body.appendChild(undo);
  }
  var close = liveEl("button", "main", "Close");
  close.setAttribute("data-go", "s-welcome");
  body.appendChild(close);
  var screen = document.getElementById("s-done");
  screen.textContent = ""; screen.appendChild(body);
  show("s-done"); close.focus();
}

// A titled list of screenshots, each with the team's own note: "Not done yet", "Renamed", "Not back yet".
function liveList(body, title, items) {
  if (!items || !items.length) return;
  body.appendChild(liveEl("p", "small", title + " (" + items.length + "):"));
  var ul = liveEl("ul", "pace yours");
  items.forEach(function (x) {
    var li = liveEl("li", "");
    li.appendChild(liveEl("b", "", liveName(x.id)));
    li.appendChild(liveEl("span", "", x.note));   // the note, quieter, as on the Spec screen (text, never markup)
    ul.appendChild(li);
  });
  body.appendChild(ul);
}
