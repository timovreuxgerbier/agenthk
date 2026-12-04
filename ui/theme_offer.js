// theme_offer.js — holiday looks are an offer, never applied on their own (Sphinx, Dec 4).
// On a holiday, Welcome shows a small card with a preview and two buttons. Nothing seasonal appears
// until the person says yes. The answer is kept in this browser, once per holiday per year.
// Words are placeholders until the team's Brand Copy kit (Sphinx's line for Hanukkah).
function holidayKey(t, d) { return "shyft-holiday-" + t.id + "-" + d.getFullYear(); }
function holidayAnswer(t, d) { try { return localStorage.getItem(holidayKey(t, d)); } catch (e) { return null; } }
function holidaySave(t, d, yes) { try { localStorage.setItem(holidayKey(t, d), yes ? "yes" : "no"); } catch (e) {} }

function holidayAsk(t, d) {
  if (t.id === "hanukkah") {
    var n = hanukkahNight(d);
    return (n === 1 ? "Tonight is the first night of Hanukkah." : "Tonight is night " + n + " of Hanukkah.") +
      " Want the buddies to light up for it?";
  }
  return "It's " + t.name + ". Want the welcome screen to celebrate it?";
}

function holidayStart(d) {   // instead of applyTheme("auto"): a theme only after a yes
  d = d || new Date();
  var t = pickTheme(d), box = document.getElementById("holiday-offer");
  box.hidden = true;
  if (!t) return applyTheme("none", d);
  var said = holidayAnswer(t, d);
  if (said === "yes") return applyTheme(t.id, d);
  applyTheme("none", d);
  if (said !== "no") holidayOffer(t, d, box);
}

function holidayOffer(t, d, box) {
  window.THEME = t;   // only to draw the preview: what the buddies would look like
  var preview = "<span class='ho-scene'>" + t.scene(d) + "</span>" + trio(22);
  window.THEME = null;
  box.innerHTML = "<div class='ho-preview' aria-hidden='true'>" + preview + "</div>" +
    "<div class='ho-text'><p></p><div class='ho-buttons'><button type='button'>Yes, please</button>" +
    "<button class='quiet' type='button'>No, thanks</button></div></div>";
  box.querySelector("p").textContent = holidayAsk(t, d);   // text, never markup
  var b = box.querySelectorAll("button");
  b[0].onclick = function () { holidaySave(t, d, true); box.hidden = true; applyTheme(t.id, d); document.getElementById("start").focus(); };
  b[1].onclick = function () { holidaySave(t, d, false); box.hidden = true; document.getElementById("start").focus(); };
  box.hidden = false;
}
