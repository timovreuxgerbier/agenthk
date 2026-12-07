// buddies.js — Zippy (blue, locked), Rick (red, suggestions), Bloop (yellow, needs your approval).
// Always shown in that order, left to right: blue, red, yellow (Ana, Dec 6). Same as the icon.
// Art follows the brand file (WebsiteTriangles): soft triangles, big eyes, small mouths.
// Themes (themes.js) may add an accessory on top. They NEVER change a buddy's colour,
// because each colour carries one meaning in the app.

var BODY = { pip: "#E63946", bloop: "#F7C531", zippy: "#2F7BEA" };
var INK = "#14172B";

// Eyes (Ana, Dec 6): whoever is working has eyes open; the others rest with eyes closed.
// eyes: "open" or "closed". Left out (the landing page only): Zippy closed, Rick and Bloop open, as before.
var OPEN_EYE = { pip: 38, bloop: 54, zippy: 54 };   // where each buddy's eye sits (Rick points down: higher)
function face(who, eyes) {
  var open = eyes ? eyes === "open" : who !== "zippy", y = OPEN_EYE[who];
  var eye = open ? "<g class='eye'><circle cx='50' cy='" + y + "' r='13.5' fill='#fff'/><circle cx='50' cy='" + (y + 1) + "' r='6.2' fill='" + INK + "'/></g>"
    : "<path class='shut' d='M37 " + (y + 1) + " Q50 " + (y + 10) + " 63 " + (y + 1) + "' fill='none' stroke='" + INK + "' stroke-width='4.5' stroke-linecap='round'/>";
  if (who === "zippy") return eye + "<path d='M43 76 Q50 82 57 76' fill='none' stroke='" + INK + "' stroke-width='4' stroke-linecap='round'/>";
  if (who === "pip") return eye + "<path d='M43 58 Q50 59 57 58 Q57 66 50 66 Q43 66 43 58 Z' fill='" + INK + "'/>";
  return eye + "<ellipse cx='50' cy='79' rx='5' ry='4.5' fill='" + INK + "'/>";
}
function marks(who) {
  var c = BODY[who];
  if (who === "zippy") return "<circle cx='50' cy='-4' r='4.2' fill='" + c + "'/>";
  if (who === "bloop") return "<circle cx='38' cy='-1' r='3.8' fill='" + c + "'/><circle cx='62' cy='-1' r='3.8' fill='" + c + "'/>";
  return "";
}
function buddy(who, size, extra, eyes) {
  var s = size || 56, acc = window.THEME && THEME.acc && /themed/.test(extra || "") ? THEME.acc(who) : "";
  return "<svg class='buddy " + (extra || "") + "' data-who='" + who + "' width='" + s + "' height='" + s + "' viewBox='0 0 100 100' style='overflow:visible' aria-hidden='true'>" +
    (acc ? "" : marks(who)) +
    "<polygon points='" + (who === "pip" ? "22,26 78,26 50,72" : "50,28 78,74 22,74") + "' fill='" + BODY[who] + "' stroke='" + BODY[who] + "' stroke-width='34' stroke-linejoin='round'/>" +
    face(who, eyes) + acc + "</svg>";
}

// The three together, gently bobbing. named=true adds each name underneath, where people first meet them.
// eyes: "open" (Welcome only), "closed" (nobody is working: the default), or who is working ("zippy" or "pip").
var NAMES = { bloop: "Bloop", pip: "Rick", zippy: "Zippy" };
// only: a list of who to show (the sorting screen shows just Zippy and Rick: Bloop has no job there).
function trio(size, named, eyes, only) {
  function one(who, s, cls) {
    var e = eyes === "open" ? "open" : eyes === who ? "open" : "closed", svg = buddy(who, s, cls, e);
    return named ? "<span style='display:inline-flex;flex-direction:column;align-items:center;gap:6px'>" + svg +
      "<span class='small' style='font-weight:600'>" + NAMES[who] + "</span></span>" : svg;
  }
  function has(who) { return !only || only.indexOf(who) >= 0; }
  return "<span class='row' style='gap:" + Math.round(size * .45) + "px;align-items:flex-end'>" + (has("zippy") ? one("zippy", size, "idle b1 themed") : "") +
    (has("pip") ? one("pip", Math.round(size * 1.2), "idle b2 themed") : "") + (has("bloop") ? one("bloop", size, "idle b3 themed") : "") + "</span>";
}

// Who is working right now ("zippy", "pip", or "" for nobody): his eyes open, the others' close.
// Changes the faces in place, so nobody jumps or restarts their bob.
function working(id, who) {
  var el = document.getElementById(id); if (!el) return;
  if (el.getAttribute("data-working") === (who || "")) return;   // same buddy still working: keep the blink running
  el.setAttribute("data-working", who || "");
  [].forEach.call(el.querySelectorAll("svg.buddy[data-who]"), function (svg) { eyesTo(svg, svg.getAttribute("data-who") === who ? "open" : "closed"); });
}
// One buddy's eyes, "open" or "closed", changed in place (e.g. Zippy opens his when you press "Show me").
function eyesTo(svg, eyes) {
  if (!svg) return;
  var tmp = document.createElement("div");
  tmp.innerHTML = buddy(svg.getAttribute("data-who"), 10, (svg.getAttribute("class") || "").replace(/^buddy\s*/, ""), eyes);
  svg.innerHTML = tmp.firstChild.innerHTML;
  svg.classList.add("wake"); setTimeout(function () { svg.classList.remove("wake"); }, 500);   // eyes fade, never snap
}

// One short reaction: "hop" (approved), "nod" (locked), "tilt" (needs your OK).
function react(el, how) {
  if (!el) return;
  el.classList.remove("hop", "nod", "tilt");
  void el.getBoundingClientRect(); // restart the animation
  el.classList.add(how);
  el.addEventListener("animationend", function () { el.classList.remove(how); }, { once: true });
}
