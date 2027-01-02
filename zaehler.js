/* Anonymer Besucherzähler für die Webseiten von NOUN Studio.
   Keine Cookies, nichts wird im Browser gespeichert, keine Kennung. Wer "Do Not Track" oder "Global Privacy Control" eingeschaltet hat, wird nicht gezählt.
   Vorlage und Datenbank: jobzettel/supabase/migrations/20270102120000_web_zugriffe.sql, Auswertung im Dashboard "Shop-Statistik".
   Einbau: <script defer src="zaehler.js" data-site="KUERZEL"></script>
   data-hash="voll"  ganze #Adresse zählen, sonst nur der Anfang (#film-12 wird zu #film)
   data-nur-start    nur den Aufruf der Seite zählen, keine Unterseiten (für Apps im Browser)
   data-knoepfe      auch Knöpfe mit ihrer Beschriftung zählen (nur auf Seiten ohne Nutzerinhalte) */
(function () {
  try {
    var S = document.currentScript, o = S.dataset, n = navigator, L = location;
    if (!/^(www\.)?(nounstudio\.de|jobzettel\.de|troedelradar\.de|gradingcafe\.de|mitspieler\.app|flopothek\.de|modemzeit\.de|nichtdabei\.de)$|^flopothek-app\.pages\.dev$|^nounnounstudio\.github\.io$/.test(L.hostname)) return;
    if (window.Capacitor || /^android-app:/.test(document.referrer) || (window.matchMedia && matchMedia('(display-mode: standalone)').matches)) return; // nicht in den Apps
    if (n.webdriver || n.globalPrivacyControl || n.doNotTrack === '1') return;
    var URL_ = 'https://jwufqxwxvplpmgwsstwr.supabase.co/rest/v1/rpc/web_zaehle', KEY = 'sb_publishable_m2CqAk792v-Qwat9qDoL4A_JbUXOFeA';
    var eigen = L.hostname.replace(/^www\./, ''), erste = true, letzte = null, seit = 0, aktiv = 0, tiefe = 0, lade = true, fehler = 0, klicks = 0;
    function sende(d) {
      d.s = o.site; d.p = letzte;
      try { fetch(URL_, { method: 'POST', keepalive: true, credentials: 'omit', headers: { apikey: KEY, 'Content-Type': 'text/plain' }, body: JSON.stringify(d) }).catch(function () {}); } catch (e) {}
    }
    function sauber(t) { return t.replace(/[0-9a-f]{8}-[0-9a-f-]{20,}/gi, 'id').replace(/[^\/-]*@[^\/-]*/g, 'x').replace(/\d{5,}/g, 'nr'); }
    function pfad() {
      var p = L.pathname.replace(/index\.html$/, '').replace(/^\/(nicht-dabei|modemzeit)(?=\/)/, '') || '/', h = '';
      if (!('nurStart' in o)) {
        try { h = decodeURIComponent(L.hash.slice(1)); } catch (e) {}
        if (/[=&?]|token/i.test(h) || h.length > 60) h = '';
        if (o.hash !== 'voll') h = (h.match(/^\/?[a-z]+/i) || [''])[0];
      }
      if (/pages\.dev$/.test(L.hostname)) p = '/app' + p;
      return sauber(p + (h && h !== 'start' ? '#' + h : '')).slice(0, 120);
    }
    function ende() {
      if (seit) { aktiv += Date.now() - seit; seit = 0; }
      if (letzte !== null && aktiv > 900) {
        var x = { a: 'ende', d: Math.round(aktiv / 1000), t: tiefe };
        if (lade) try { var t = performance.getEntriesByType('navigation')[0]; if (t && t.domContentLoadedEventEnd > 0) { x.l = Math.round(t.domContentLoadedEventEnd); lade = false; } } catch (e) {}
        sende(x);
      }
      aktiv = 0;
    }
    function messeTiefe() { var e = document.documentElement, h = e.scrollHeight; if (h) tiefe = Math.max(tiefe, Math.min(100, Math.round((e.scrollTop + e.clientHeight) / h * 100))); }
    function aufruf() {
      var p = pfad(); if (p === letzte) return;
      ende(); letzte = p; tiefe = 0; if (document.visibilityState === 'visible') seit = Date.now();
      var d = { a: 'aufruf' };
      if (erste) {
        var r = ''; try { r = document.referrer ? new URL(document.referrer).hostname.replace(/^www\./, '') : ''; } catch (e) {}
        if (r !== eigen) { d.e = 1; if (r) d.r = r; }
        var q = new URLSearchParams(L.search), k = q.get('utm_source') || q.get('von') || q.get('ref');
        if (k && /^[\w .+-]{1,40}$/.test(k)) d.k = k + (q.get('utm_campaign') && /^[\w .+-]{1,20}$/.test(q.get('utm_campaign')) ? ' / ' + q.get('utm_campaign') : '');
        erste = false;
      }
      sende(d); setTimeout(messeTiefe, 800);
    }
    addEventListener('scroll', messeTiefe, { passive: true });
    document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden') ende(); else seit = Date.now(); });
    addEventListener('pagehide', ende);
    document.addEventListener('click', function (ev) {
      var a = ev.target && ev.target.closest && ev.target.closest('a[href],button,[data-zaehl]'); if (!a || ++klicks > 60) return;
      var z = a.getAttribute('data-zaehl') || '';
      if (!z && a.tagName === 'A') {
        if (a.protocol === 'mailto:') z = 'E-Mail'; else if (a.protocol === 'tel:') z = 'Telefon';
        else if (/^https?:$/.test(a.protocol) && a.hostname !== L.hostname) z = /play\.google\.com$/.test(a.hostname) ? 'Google Play' : /(apps|itunes)\.apple\.com$/.test(a.hostname) ? 'App Store' : a.hostname.replace(/^www\./, '');
      }
      if (!z && 'knoepfe' in o) { var x = (a.getAttribute('aria-label') || a.textContent || '').replace(/\s+/g, ' ').trim(); if (x && x.length <= 40) z = 'Knopf: ' + sauber(x); }
      if (z) sende({ a: 'klick', z: z });
    }, true);
    addEventListener('error', function (e) { if (e.filename && ++fehler <= 3) sende({ a: 'fehler', z: (e.error && e.error.name || 'Fehler') + ' ' + e.filename.split('/').pop().split('?')[0] + ':' + e.lineno }); });
    if (!('nurStart' in o)) {
      addEventListener('hashchange', aufruf); addEventListener('popstate', aufruf);
      ['pushState', 'replaceState'].forEach(function (f) { var alt = history[f]; history[f] = function () { var r = alt.apply(this, arguments); setTimeout(aufruf, 0); return r; }; });
    }
    if (document.prerendering) document.addEventListener('prerenderingchange', aufruf, { once: true }); else aufruf();
  } catch (e) {}
})();
