// live_jobs.js: Stage 2. The two real jobs, when the page was opened by Shyft's local server.
//   Setup 1 "Get what's missing": downloads the missing model files through Ollama, with progress.
//   Sorting: Rick and Zippy look at the made-up test screenshots (the team's run.py). Nothing is moved.
// One job at a time; Stop works for both. Everything from the server goes on the page as text.
// Stage 3: run.py --review writes its own review; the server shows it only if its run_id is this run's.
// Prototype (opened as a file): none of this runs; setup.js and flow.js keep their simulations.

function livePost(path, cb) {
  fetch(path, { method: "POST", headers: { "X-Shyft-Key": LIVE.key }, cache: "no-store" })
    .then(function (r) { return r.json().then(function (j) { return r.ok ? j : Promise.reject(j.error || r.status); }); })
    .then(function (j) { cb(j); }, function (why) { cb(null, String(why)); });
}

// Ask "how is the job going?" every second until it isn't running. onTick(job) each time.
function liveFollow(onTick) {
  (function ask() {
    liveGet("/api/job", function (job) {
      if (!job) return onTick({ state: "failed", message: "Lost touch with Shyft's helper. Is its window still open?" });
      onTick(job);
      if (job.state === "running") setTimeout(ask, 1000);
    });
  })();
}

function liveStopButton(id, show) {
  var b = document.getElementById(id);
  if (!b) return;
  b.hidden = !show;
  b.onclick = function () { b.disabled = true; livePost("/api/stop", function () { b.disabled = false; }); };
}

// ---- Setup 1: get the missing model files ----
function liveGetReady() {
  livePost("/api/get-ready", function (job, why) {
    if (!job) { liveNote = why; return renderNeeds(); }
    liveStopButton("need-stop", true);
    liveFollow(function (j) {
      var id = j.buddy === "Zippy" ? "zippy" : j.buddy === "Rick" ? "rick" : null;
      var p = j.gb_total ? Math.min(100, Math.round(j.gb_done / j.gb_total * 100)) : 0;
      if (j.state === "running" && id) {
        have[id] = "downloading"; pct[id] = p;
        liveNote = "Downloading " + j.buddy + "'s model: " + j.gb_done + " of " + j.gb_total + " GB. "
          + "This can take a while. You can leave this open and come back.";
        return renderNeeds();
      }
      if (j.state === "running") return;
      liveStopButton("need-stop", false);
      liveCheck();                                              // the truth, from Ollama itself
      if (j.state !== "done") setTimeout(function () { document.getElementById("need-note").textContent = j.message; }, 300);
    });
  });
}

// ---- Sorting: the made-up test screenshots ----
var liveCount = 7;   // the app always runs the short demo: 7 of the 91 made-up screenshots (Ana, Dec 1).
                    // The full 91 is the testers' measured test ("For testers" in the kit).

function liveSort() {
  show("s-sorting");
  document.querySelector("#s-sorting .track").style.visibility = "visible";
  var title = document.getElementById("sort-title"), sub = document.getElementById("sort-sub"),
      fill = document.getElementById("sort-fill"), count = document.getElementById("sort-count"),
      notice = document.getElementById("sort-notice"), review = document.getElementById("sort-review");
  var again = document.getElementById("sort-again");
  again.hidden = true; again.onclick = liveSort; again.className = "main";   // Sphinx, Dec 1: after a stop, a way forward right here
  review.hidden = true; fill.style.width = "0%"; count.textContent = ""; notice.textContent = "";
  sortRefusedClear();   // a red refusal from the last attempt goes away (refusal.js)
  title.textContent = "Getting ready to look";
  sub.textContent = "Nothing is moved, renamed or deleted.";   // S43: which screenshots, once the job says (job.door)
  document.getElementById("sort-later").textContent = "Back to start";
  liveSend("/api/run", liveCount ? JSON.stringify({ count: liveCount }) : "{}", function (job, why) {
    if (!job) {   // e.g. the cloud is on: fix it, then try again here
      title.textContent = "Shyft can't start yet"; sub.textContent = why;
      again.textContent = "Try again"; again.hidden = false; again.focus();
      liveGet("/api/status", function (s) {   // red only when the reason is the cloud (refusal.js), asked of Ollama itself
        if (s && s.ollama && s.ollama.cloud === "on") sortRefused(s.ollama.cloud_fix);
      });
      return;
    }
    sub.textContent = (job.door ? DOOR_COPY.label + ". "
      : liveCount ? SHORT_COPY.label + ". " : "On this computer, made-up test screenshots only. ") + "Nothing is moved, renamed or deleted.";
    liveStopButton("sort-stop", true);
    liveFollow(function (j) {
      if (j.notice && j.notice.length && !notice.textContent) liveNotice(notice, j.notice);
      working("sort-buddies", j.state === "running" ? { zippy: "zippy", rick: "pip" }[j.phase] || "" : "");   // eyes open: who works
      if (j.total) {
        fill.style.width = Math.round((j.zippy_done + j.done) / (2 * j.total) * 100) + "%";
        title.textContent = j.phase === "zippy" ? "Zippy is checking for private screenshots" : "Rick is suggesting what to do";
        count.textContent = "Zippy " + j.zippy_done + " of " + j.total + " · Rick " + j.done + " of " + j.total
          + " · " + Math.floor(j.seconds / 60) + " min " + (j.seconds % 60) + " s";
      }
      if (j.state === "running") return;
      liveStopButton("sort-stop", false);
      // capped: a cap stopped it (Sphinx's run_result, S33). A result, not a failure: his words say which limit
      title.textContent = { done: "Done", capped: "Stopped early", stopped: "Stopped" }[j.state] || "The run stopped";
      sub.textContent = j.state === "stopped" ? "Nothing was moved." : j.message;   // the title already says "Stopped"
      document.getElementById("sort-later").textContent = "Later";
      if (j.state !== "done") {   // stopped, or the run stopped: start again from here, no setup again
        again.textContent = j.state === "failed" ? "Try again" : "Start again";
        again.hidden = false; again.focus();
        if (j.state === "failed" && String(j.message).indexOf("CLOUD LOCK: ") >= 0) sortRefused(j.message, "");   // the harness lock stopped run.py (app/run_end.py: "The run stopped: CLOUD LOCK: ...")
      }
      if (j.state === "done") fill.style.width = "100%";
      if (j.review) liveReview(function (ok) {   // run.py wrote its own review; show it only if it is this run's
        if (!ok) return;                          // (a capped run's covers the screenshots it got through)
        if (j.state === "done") title.textContent = SAMPLE_REVIEW.items.length + " ready for you";
        again.className = "";   // with a review to see, "Start again" steps back: one main button
        review.parentNode.insertBefore(review, again); review.hidden = false; review.focus();
      });
    });
  });
}

// The "where your files are" notice, as run.py prints it (its lines are pinned: shown word for word, never
// taken apart). Only the look: the first line as a small heading, then one row per line, in a calm card.
function liveNotice(box, lines) {
  box.textContent = ""; box.className = "small notice";
  box.appendChild(liveEl("p", "eyebrow", lines[0]));
  var ul = liveEl("ul", "");
  lines.slice(1).forEach(function (l) { ul.appendChild(liveEl("li", "", l)); });
  box.appendChild(ul);
}
