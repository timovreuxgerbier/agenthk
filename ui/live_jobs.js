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
var liveCount = null;   // the short run (7) or all (null), as the person chose: "Start again" keeps it

// Before a run: how many? Two answers that look the same (Timo, Dec 1: a short run for the recording).
function liveSortChoice() {
  show("s-sorting");
  var title = document.getElementById("sort-title"), sub = document.getElementById("sort-sub");
  ["sort-stop", "sort-again", "sort-review"].forEach(function (id) { document.getElementById(id).hidden = true; });
  document.getElementById("sort-fill").style.width = "0%";
  document.getElementById("sort-count").textContent = ""; document.getElementById("sort-notice").textContent = "";
  title.textContent = SHORT_COPY.ask; sub.textContent = SHORT_COPY.why;
  document.querySelector("#s-sorting .track").style.visibility = "hidden";   // nothing has started yet
  document.getElementById("sort-later").textContent = "Back";
  var row = document.getElementById("sort-choice");
  row.textContent = ""; row.style.display = "flex";   // .row's own display would override "hidden"
  [[7, SHORT_COPY.short], [null, SHORT_COPY.all]].forEach(function (c) {
    var b = liveEl("button", "", c[1]);
    b.onclick = function () { liveCount = c[0]; liveSort(); };
    row.appendChild(b);
  });
  title.setAttribute("tabindex", "-1"); title.focus();   // neither answer is chosen for the person
}

function liveSort() {
  show("s-sorting");
  document.getElementById("sort-choice").style.display = "none";
  document.querySelector("#s-sorting .track").style.visibility = "visible";
  var title = document.getElementById("sort-title"), sub = document.getElementById("sort-sub"),
      fill = document.getElementById("sort-fill"), count = document.getElementById("sort-count"),
      notice = document.getElementById("sort-notice"), review = document.getElementById("sort-review");
  var again = document.getElementById("sort-again");
  again.hidden = true; again.onclick = liveSort;   // Sphinx, Dec 1: after a stop, a way forward right here
  review.hidden = true; fill.style.width = "0%"; count.textContent = ""; notice.textContent = "";
  title.textContent = "Getting ready to look";
  sub.textContent = (liveCount ? SHORT_COPY.label + ". " : "On this computer, made-up test screenshots only. ") + "Nothing is moved, renamed or deleted.";
  document.getElementById("sort-later").textContent = "Back to start";
  liveSend("/api/run", liveCount ? JSON.stringify({ count: liveCount }) : "{}", function (job, why) {
    if (!job) {   // e.g. the cloud is on: fix it, then try again here
      title.textContent = "Shyft can't start yet"; sub.textContent = why;
      again.textContent = "Try again"; again.hidden = false; again.focus(); return;
    }
    liveStopButton("sort-stop", true);
    liveFollow(function (j) {
      if (j.notice && j.notice.length && !notice.textContent) notice.textContent = j.notice.join("\n");
      if (j.total) {
        fill.style.width = Math.round((j.zippy_done + j.done) / (2 * j.total) * 100) + "%";
        title.textContent = j.phase === "zippy" ? "Zippy is checking for private screenshots" : "Rick is suggesting what to do";
        count.textContent = "Zippy " + j.zippy_done + " of " + j.total + " · Rick " + j.done + " of " + j.total
          + " · " + Math.floor(j.seconds / 60) + " min " + (j.seconds % 60) + " s";
      }
      if (j.state === "running") return;
      liveStopButton("sort-stop", false);
      title.textContent = j.state === "done" ? "Done" : j.state === "stopped" ? "Stopped" : "The run stopped";
      sub.textContent = j.state === "stopped" ? "Nothing was moved." : j.message;   // the title already says "Stopped"
      document.getElementById("sort-later").textContent = "Later";
      if (j.state !== "done") {   // stopped, or the run stopped: start again from here, no setup again
        again.textContent = j.state === "stopped" ? "Start again" : "Try again";
        again.hidden = false; again.focus();
      }
      if (j.state === "done") {   // stage 3: run.py wrote its own review; show it only if it is this run's
        fill.style.width = "100%";
        if (j.review) liveReview(function (ok) {
          if (!ok) return;
          title.textContent = SAMPLE_REVIEW.items.length + " ready for you";
          review.hidden = false; review.focus();
        });
      }
    });
  });
}
