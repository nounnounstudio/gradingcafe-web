/* ---------- Bewertung im Store (einmalig) ----------
   Offizielles Bewertungsfenster von Apple und Google (Plugin @capacitor-community/in-app-review).
   Das Spiel ruft window.NS_BEWERTUNG() nach guten Momenten auf. Gefragt wird nur einmal:
   frühestens am 2. Nutzungstag und erst beim 3. guten Moment. Ob das Fenster wirklich erscheint,
   entscheiden Apple und Google selbst. Gespeichert unter localStorage "ns_bewertung_v1". */
(function () {
  var KEY = 'ns_bewertung_v1';
  function lese() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
  function schreibe(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {} }
  var s = lese(), heute = new Date().toISOString().slice(0, 10);
  if (s.tag !== heute) { s.tag = heute; s.tage = (s.tage || 0) + 1; schreibe(s); }
  window.NS_BEWERTUNG = function () {
    var s = lese();
    if (s.gefragt) return;
    s.momente = (s.momente || 0) + 1;
    schreibe(s);
    if ((s.tage || 0) < 2 || s.momente < 3) return;
    s.gefragt = Date.now();
    schreibe(s);
    var C = window.Capacitor, P = C && C.Plugins && C.Plugins.InAppReview;
    if (!C || !C.isNativePlatform || !C.isNativePlatform() || !P) return;
    setTimeout(function () { P.requestReview().catch(function () {}); }, 1500);
  };
})();
