// refusal.js: Shyft's one red stop (Sphinx, Dec 7). Ollama's cloud is on, so Shyft refuses to run.
// Shown the same way on Setup 1 (setup.js) and on the sorting screen (live_jobs.js). Red is used here
// ONLY for the cloud: every other "not ready" stays calm, so red keeps one meaning on these screens.
// Words always say it too, never colour alone. Text from the server goes on the page as text, never markup.
// What it may claim (team rule): if Ollama's cloud is on, Shyft refuses to run. Never "nothing leaves your computer".

var REFUSAL_COPY = {
  title: "Shyft won't run while Ollama's cloud is on.",
  why: "With the cloud on, a model call could leave this computer, so Shyft stops before it sends anything.",
  fix: "To turn it off: open Ollama, go to Settings, and switch Cloud off. Then press ",   // + the button's name
  other: "No Cloud switch in your Ollama? ",                                                 // + the lock's own words
  sortTitle: "Shyft refused to run"
};

// The red box. button: the name of the button that checks again. small: the server's own words (the cloud
// lock's TURN_IT_OFF on Setup, or run.py's "CLOUD LOCK: ..." line), shown word for word under the fix.
function refusalBox(button, small, smallLead) {
  var box = document.createElement("div");
  box.className = "refusal"; box.setAttribute("role", "alert");
  var t = document.createElement("p"); t.className = "refusal-title"; t.textContent = REFUSAL_COPY.title;
  var w = document.createElement("p"); w.textContent = REFUSAL_COPY.why;
  var f = document.createElement("p"); f.textContent = REFUSAL_COPY.fix + button + ".";
  box.appendChild(t); box.appendChild(w); box.appendChild(f);
  if (small) {
    var s = document.createElement("p"); s.className = "small";
    s.textContent = (smallLead == null ? REFUSAL_COPY.other : smallLead) + small;
    box.appendChild(s);
  }
  return box;
}

// Sorting screen: the heading turns red and says it refused; the box replaces the grey line under it.
// small: run.py's own "CLOUD LOCK: ..." line when the lock in the harness stopped the run, else the fix words.
function sortRefused(small, smallLead) {
  sortRefusedClear();
  var title = document.getElementById("sort-title"), sub = document.getElementById("sort-sub");
  title.textContent = REFUSAL_COPY.sortTitle; title.classList.add("alarm");
  sub.hidden = true;   // the box says it
  document.querySelector("#s-sorting .track").style.visibility = "hidden";
  document.getElementById("sort-count").textContent = "";
  var box = refusalBox("Try again", small, smallLead); box.id = "sort-refusal";
  sub.parentNode.insertBefore(box, sub.nextSibling);
}

// Back to calm, before every new attempt.
function sortRefusedClear() {
  document.getElementById("sort-title").classList.remove("alarm");
  document.getElementById("sort-sub").hidden = false;
  var old = document.getElementById("sort-refusal"); if (old) old.parentNode.removeChild(old);
}
