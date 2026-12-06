// live_note.js: Bloop's note, when the page was opened by Shyft's local server (contract: docs/note_contract.md).
//   Setup: the Nook as a fourth row (ready / offer / cannot). It never blocks Continue.
//   Review: on a card Zippy didn't lock (and not a copy), "Ask Bloop for a note" or "See Bloop's note".
//   The note screen: Bloop asks first (two answers that look the same, no default), then reads with Stop,
//   then the result beside the picture. "Back to this screenshot" goes on with the same card.
// Rules: everything from the server goes on the page as text (a model's copy is never markup);
// Bloop's words come from Sphinx's calls; Ana's own words are NOTE_COPY in copy.js.

var nookNow = null, nookLater = false, nookSaid = "";   // the Nook's state, asked once; "Not now"; what make_nook said
var nookWhy = "";   // why it couldn't be made (busy, a folder it can't write): stays in the row until the next try (Sphinx, Dec 2)

function noteAsk(path, body, cb) {   // GET, or POST with body: cb(answer, ok) with the server's own words
  var o = { headers: { "X-Shyft-Key": LIVE.key }, cache: "no-store" };
  if (body !== null) { o.method = "POST"; o.headers["Content-Type"] = "application/json"; o.body = body; }
  fetch(path, o).then(function (r) { return r.json().then(function (j) { cb(j, r.ok); }); },
    function () { cb({ error: "Shyft didn't answer. Is its window still open?" }, false); });
}

// ---- Setup: the Nook ----
function liveNookRow(list) {
  var denMain = false;   // Ana, Dec 6: while the offer is open and all else is ready, Make is the ONE filled button
  if (nookNow === null) {
    document.getElementById("need-main").classList.add("main");
    nookNow = { state: "checking" };
    return noteAsk("/api/nook", null, function (s, ok) { nookNow = ok ? s : { state: "cannot", words: s.error }; renderNeeds(); });
  }
  var li = liveEl("li", ""), left = liveEl("span", ""), right = liveEl("span", "");
  left.appendChild(liveEl("b", "", NOTE_COPY.nook)); left.appendChild(document.createElement("br"));
  var s = nookNow.state;
  if (s === "checking") { left.appendChild(liveEl("span", "small", "")); right = liveEl("span", "wait", "Checking…"); }
  else if (s === "ready") { left.appendChild(liveEl("span", "small", nookSaid || nookNow.words)); right = liveEl("span", "ok", "✓ Ready"); }
  else if (s === "offer" && nookLater) {
    left.appendChild(liveEl("span", "small", NOTE_COPY.nookLater));
    var again = liveEl("button", "quiet", nookNow.yes); again.onclick = function () { nookLater = false; renderNeeds(); };
    left.appendChild(document.createElement("br")); left.appendChild(again);
    right = liveEl("span", "miss", "Not now");
  } else if (s === "offer") {
    left.appendChild(liveEl("span", "small", nookNow.words)); left.appendChild(document.createElement("br"));
    if (nookWhy) { left.appendChild(liveEl("span", "small", nookWhy)); left.appendChild(document.createElement("br")); }
    left.appendChild(liveEl("span", "", nookNow.question)); left.appendChild(document.createElement("br"));
    denMain = allReady();   // Continue waits, outlined, until Make or Not now (one main button per screen)
    var yes = liveEl("button", denMain ? "main" : "", nookNow.yes), no = liveEl("button", "", nookNow.no);
    yes.onclick = function () {
      yes.disabled = no.disabled = true; nookWhy = "";
      noteAsk("/api/nook", "{}", function (r, ok) {   // the team's own words for what happened, in the row
        var words = ok ? (r.lines || []).join(" ") : r.error;
        if (ok && r.made) nookSaid = words; else nookWhy = words;   // not made: the reason stays in view
        nookNow = null; renderNeeds();
      });
    };
    no.onclick = function () { nookLater = true; renderNeeds(); };
    left.appendChild(yes); left.appendChild(document.createTextNode(" ")); left.appendChild(no);
    right = liveEl("span", "miss", "Not made yet");
  } else {
    left.appendChild(liveEl("span", "small", nookNow.words));
    if (nookWhy && nookWhy !== nookNow.words) { left.appendChild(document.createElement("br")); left.appendChild(liveEl("span", "small", nookWhy)); }
    right = liveEl("span", "miss", "Can't make it here");
  }
  document.getElementById("need-main").classList.toggle("main", !denMain);
  right.style.whiteSpace = "nowrap"; right.style.marginLeft = "16px";
  li.appendChild(left); li.appendChild(right); list.appendChild(li);
}

// ---- Review: the card's button ----
function liveNoteButton(it) {
  var column = document.querySelector("#s-review .rgrid > div:last-child");
  if (!column) return;
  noteAsk("/api/note-result?id=" + encodeURIComponent(it.id), null, function (r, ok) {
    if (!ok || document.querySelector("#s-review [data-note]")) return;
    var made = r.state === "made", b = liveEl("button", "quiet", made ? NOTE_COPY.see : NOTE_COPY.ask);
    b.setAttribute("data-note", ""); b.style.alignSelf = "flex-start";
    b.onclick = function () { return made ? noteShow(it, r) : noteQuestion(it); };
    column.appendChild(b);
  });
}

// ---- The note screen ----
function noteScreen(it, withPicture) {   // a fresh note screen: [the picture] + a column. Returns the column.
  var el = document.getElementById("s-note"); el.textContent = "";
  var body = liveEl("div", "body"); body.style.maxWidth = withPicture ? "980px" : "600px";
  var grid = liveEl("div", withPicture ? "rgrid" : ""), col = liveEl("div", "");
  col.style.cssText = "display:flex;flex-direction:column;gap:14px";
  if (withPicture) { var pv = liveEl("div", "preview"); grid.appendChild(pv); livePicture(it.id, false, pv); }
  grid.appendChild(col); body.appendChild(grid); el.appendChild(body);
  show("s-note");
  return col;
}
function noteBack(col, it) {
  var b = liveEl("button", "quiet", NOTE_COPY.back); b.style.alignSelf = "flex-start";
  b.onclick = function () { show("s-review"); card(); };   // the same card, as it was
  col.appendChild(b); return b;
}
function noteHead(col, title) {
  var h = liveEl("div", ""); h.innerHTML = buddy("bloop", 40, "", "open"); h.appendChild(liveEl("h1", "", title));
  h.style.cssText = "display:flex;align-items:center;gap:12px"; col.appendChild(h);
}

function noteQuestion(it) {
  noteAsk("/api/note-question?id=" + encodeURIComponent(it.id), null, function (q, ok) {
    var col = noteScreen(it, true);
    if (!ok) { noteHead(col, NOTE_COPY.title); col.appendChild(liveEl("p", "sub", q.error)); return noteBack(col, it).focus(); }
    noteHead(col, q.question);
    col.appendChild(liveEl("p", "sub", q.tell));
    var row = liveEl("div", ""); row.style.cssText = "display:flex;gap:12px;flex-wrap:wrap";
    var yes = liveEl("button", "", q.yes), no = liveEl("button", "", q.no);   // the same look and size: no default
    function answer(said) {   // the first press counts; a second can't start Bloop again (Sphinx, Dec 2)
      return function () { yes.disabled = no.disabled = true; noteStart(it, said); };
    }
    yes.onclick = answer("yes"); no.onclick = answer("no");
    row.appendChild(yes); row.appendChild(no); col.appendChild(row);
    noteBack(col, it);
    col.querySelector("h1").setAttribute("tabindex", "-1"); col.querySelector("h1").focus();   // no answer is focused
  });
}

function noteStart(it, answer) {
  noteAsk("/api/note", JSON.stringify({ id: it.id, answer: answer }), function (job, ok) {
    if (!ok) { var c = noteScreen(it, true); noteHead(c, NOTE_COPY.title); c.appendChild(liveEl("p", "sub", job.error)); return noteBack(c, it); }
    var col = noteScreen(it, true);
    noteHead(col, answer === "no" ? NOTE_COPY.trying : NOTE_COPY.title);
    var time = liveEl("p", "small", ""), stop = liveEl("button", "quiet", "Stop");
    stop.style.alignSelf = "flex-start";
    stop.onclick = function () { stop.disabled = true; livePost("/api/stop", function () {}); };
    col.appendChild(time); col.appendChild(stop);
    liveFollow(function (j) {   // elapsed time only: one long step, no bar
      time.textContent = Math.floor((j.seconds || 0) / 60) + " min " + ((j.seconds || 0) % 60) + " s";
      if (j.state === "running") return;
      noteAsk("/api/note-result?id=" + encodeURIComponent(it.id), null, function (r, ok) {   // after any ending (contract)
        if (j.state === "stopped" && !(ok && r.state === "made")) return noteShow(it, { state: "stopped" });
        noteShow(it, ok ? r : { state: "none" });
      });
    });
  });
}

function noteShow(it, r) {
  var col = noteScreen(it, true);
  noteHead(col, NOTE_COPY.title);
  if (r.state === "made") {   // the note's own "quick read" line (in r.lines) is the only nudge (Sphinx, Dec 2)
    var text = liveEl("div", "notetext", r.text);   // a model's copy: text, never markup
    col.appendChild(text);
    if (r.hidden && r.hidden.length) col.appendChild(liveEl("p", "small", NOTE_COPY.hidden + " " +
      r.hidden.map(function (h) { return h.what + (h.count > 1 ? " (" + h.count + ")" : ""); }).join(", ")));
    var ul = liveEl("ul", "small"); (r.lines || []).forEach(function (l) { ul.appendChild(liveEl("li", "", l)); });
    col.appendChild(ul);
    col.appendChild(liveEl("p", "small", r.where));
  } else if (r.state === "not_made") {
    col.appendChild(liveEl("p", "sub", r.why));
  } else {
    col.appendChild(liveEl("p", "sub", r.state === "stopped" ? NOTE_COPY.stopped : NOTE_COPY.none));
  }
  noteBack(col, it).focus();
}
