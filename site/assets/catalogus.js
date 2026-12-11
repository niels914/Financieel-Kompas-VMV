"use strict";
/* ============================================================
   De instrumentencatalogus

   665 instrumenten uit twee bronnen: 628 uit de longlist, zonder
   bronlink en met de status 'te verifiëren', en 37 uit het
   navigatiemodel, mét officiële bronlink. Het filter Herkomst
   houdt ze uit elkaar.

   Elke tegel is één link naar de pagina van dat instrument, die in
   een nieuw tabblad opent. ?i=L-0412 stuurt door naar diezelfde
   pagina, zodat oude links blijven werken.
   ============================================================ */
(function () {
  var CAT = window.KOMPAS_CATALOGUS;
  if (!CAT) { return; }

  var GROEPEN = CAT.groepen;
  var MEERVOUD = CAT.meervoud || [];
  var filters = {};
  var open = {};
  var zoekterm = "";
  var STAP = 36;           /* deelbaar door 3, 2 en 1: elke rij blijft vol */
  var limiet = STAP;

  GROEPEN.forEach(function (g) { filters[g.id] = []; open[g.id] = !!g.open; });

  /* ---------- URL in en uit ---------- */
  function uitUrl() {
    var p = new URLSearchParams(window.location.search);
    GROEPEN.forEach(function (g) {
      var w = p.get(g.id);
      if (w) { filters[g.id] = w.split(",").filter(Boolean); open[g.id] = true; }
    });
    if (p.get("zoek")) { zoekterm = p.get("zoek"); }
    return p.get("i");
  }

  function naarUrl() {
    var p = new URLSearchParams();
    GROEPEN.forEach(function (g) {
      if (filters[g.id].length) { p.set(g.id, filters[g.id].join(",")); }
    });
    if (zoekterm) { p.set("zoek", zoekterm); }
    var q = p.toString();
    window.history.replaceState(null, "", q ? "?" + q : window.location.pathname);
    bewaarZoeksituatie(q);
    return q;
  }

  function bewaarZoeksituatie(q) {
    var labels = [];
    GROEPEN.forEach(function (g) {
      filters[g.id].forEach(function (c) {
        var o = optie(g.id, c);
        labels.push(o ? o.label : c);
      });
    });
    if (zoekterm) { labels.push("“" + zoekterm + "”"); }
    try {
      if (!labels.length) { window.sessionStorage.removeItem("kompas.context"); return; }
      window.sessionStorage.setItem("kompas.context", JSON.stringify({
        labels: labels.slice(0, 6), codes: {}, zoek: q ? "?" + q : ""
      }));
    } catch (e) { /* niets */ }
  }

  function optie(groepId, code) {
    for (var i = 0; i < GROEPEN.length; i++) {
      if (GROEPEN[i].id !== groepId) { continue; }
      var o = GROEPEN[i].opties.filter(function (x) { return x.code === code; })[0];
      if (o) { return o; }
    }
    return null;
  }

  /* ---------- Filteren ---------- */
  function waarde(i, groepId) {
    if (MEERVOUD.indexOf(groepId) !== -1) { return i[groepId] || []; }
    return i[groepId] ? [i[groepId]] : [];
  }

  function matcht(i, negeer) {
    for (var n = 0; n < GROEPEN.length; n++) {
      var g = GROEPEN[n];
      if (g.id === negeer || !filters[g.id].length) { continue; }
      var heeft = waarde(i, g.id);
      var raak = filters[g.id].some(function (c) { return heeft.indexOf(c) !== -1; });
      if (!raak) { return false; }
    }
    return true;
  }

  function score(i, tekst) {
    var tokens = tekst.toLowerCase().split(/[^a-z0-9à-ÿ]+/).filter(function (t) {
      return t.length >= 3;
    });
    if (!tokens.length) { return 1; }
    var s = 0;
    tokens.forEach(function (t) {
      if (i.naam.toLowerCase().indexOf(t) !== -1) { s += 2; }
      else if (i.hooi.indexOf(t) !== -1) { s += 1; }
    });
    return s;
  }

  function resultaten() {
    var tekst = zoekterm.trim();
    return CAT.instrumenten
      .map(function (i) { return { i: i, s: score(i, tekst) }; })
      .filter(function (r) { return r.s > 0 && matcht(r.i); })
      .sort(function (a, b) {
        if (b.s !== a.s) { return b.s - a.s; }
        return a.i.naam.localeCompare(b.i.naam, "nl");
      })
      .map(function (r) { return r.i; });
  }

  /* ---------- Filterkolom ---------- */
  function renderFilters() {
    document.getElementById("c-filters").innerHTML = GROEPEN.map(function (g) {
      var gekozen = filters[g.id];
      var opties = g.opties.map(function (o) {
        var aantal = CAT.instrumenten.filter(function (i) {
          return waarde(i, g.id).indexOf(o.code) !== -1 && matcht(i, g.id);
        }).length;
        var aan = gekozen.indexOf(o.code) !== -1;
        return '<label class="check' + (o.sub ? " check--genest" : "") + '">' +
          '<input type="checkbox" data-groep="' + esc(g.id) + '" value="' + esc(o.code) + '"' +
          (aan ? " checked" : "") + (aantal === 0 && !aan ? " disabled" : "") + ">" +
          "<span>" + esc(o.label) +
          (o.sub ? '<span class="fgroep__sub">' + esc(o.sub) + "</span>" : "") + "</span>" +
          '<span class="check__count">' + aantal + "</span></label>";
      }).join("");
      return '<div class="fgroep">' +
        '<button type="button" class="fgroep__knop" data-fgroep="' + esc(g.id) + '" ' +
        'aria-expanded="' + (open[g.id] ? "true" : "false") + '" aria-controls="fg-' + esc(g.id) + '">' +
        "<span>" + esc(g.titel) + "</span>" +
        (gekozen.length ? '<span class="filtergroup__count">' + gekozen.length + "</span>" : "") +
        '<span class="arrow">' + icon("i-chevron-down", 15, 2) + "</span></button>" +
        '<div class="fgroep__paneel" id="fg-' + esc(g.id) + '"' + (open[g.id] ? "" : " hidden") + ">" +
        opties + "</div></div>";
    }).join("");

    $$("#c-filters [data-fgroep]").forEach(function (k) {
      k.addEventListener("click", function () {
        open[k.dataset.fgroep] = !open[k.dataset.fgroep];
        renderFilters();
      });
    });
    $$("#c-filters input[type=checkbox]").forEach(function (cb) {
      cb.addEventListener("change", function () {
        var lijst = filters[cb.dataset.groep];
        var i = lijst.indexOf(cb.value);
        if (cb.checked && i === -1) { lijst.push(cb.value); }
        if (!cb.checked && i !== -1) { lijst.splice(i, 1); }
        limiet = STAP;
        render();
      });
    });
  }

  function renderChips() {
    var chips = [];
    GROEPEN.forEach(function (g) {
      filters[g.id].forEach(function (c) {
        var o = optie(g.id, c);
        chips.push('<button type="button" class="filterchip" data-groep="' + esc(g.id) +
          '" data-code="' + esc(c) + '"><span class="tiny muted">' + esc(g.titel) +
          "</span> " + esc(o ? o.label : c) + icon("i-close", 13, 2.2) + "</button>");
      });
    });
    if (zoekterm) {
      chips.push('<button type="button" class="filterchip" data-zoekwis="1">' +
        '<span class="tiny muted">Zoekterm</span> ' + esc(zoekterm) +
        icon("i-close", 13, 2.2) + "</button>");
    }
    document.getElementById("c-chips").innerHTML = chips.length
      ? chips.join("") + '<button type="button" class="btn btn--ghost btn--small" data-wis="1">Wis alles</button>'
      : "";
    $$("#c-chips .filterchip").forEach(function (c) {
      c.addEventListener("click", function () {
        if (c.dataset.zoekwis) {
          zoekterm = "";
          document.getElementById("c-zoek").value = "";
        } else {
          var lijst = filters[c.dataset.groep];
          var i = lijst.indexOf(c.dataset.code);
          if (i !== -1) { lijst.splice(i, 1); }
        }
        limiet = STAP;
        render();
      });
    });
  }

  /* ---------- De tegels ---------- */
  function merk(i) {
    if (i.herkomst === "navigatiemodel") {
      return '<span class="merk merk--bron" title="Dit instrument heeft een officiële ' +
        'bronlink uit het navigatiemodel">' + icon("i-link", 12, 2.2) + "met bronlink</span>";
    }
    if (!i.zekerheid) { return ""; }
    return '<span class="zeker zeker--' + esc(i.zekerheid.toLowerCase()) + '" ' +
      'title="Inschatting van de opsteller dat dit instrument onder deze naam bestaat ' +
      'en actueel is; niet gecontroleerd bij de bron">' +
      "zekerheid " + esc(i.zekerheid.toLowerCase()) + "</span>";
  }

  function tegel(i) {
    var soort = i.categorie || i.soort || "";
    var tweede = i.bestuurslaag || i.bron || "";
    return '<li class="instegel"><a class="instegel__link" href="' + esc(KOMPAS.basis + i.pad) +
      '" target="_blank" rel="noopener">' +
      '<span class="instegel__naam">' + esc(i.naam) + "</span>" +
      '<span class="instegel__zin">' + esc(i.omschrijving) + "</span>" +
      '<span class="instegel__meta">' +
      (soort ? '<span class="chip chip--purple">' + esc(soort) + "</span>" : "") +
      (tweede ? '<span class="chip chip--teal">' + esc(tweede) + "</span>" : "") +
      "</span>" +
      '<span class="instegel__voet">' + merk(i) +
      '<span class="instegel__nieuw">' + icon("i-external", 13, 2) +
      '<span class="visually-hidden">Opent in een nieuw tabblad</span></span></span>' +
      "</a></li>";
  }

  function renderLijst() {
    var lijst = resultaten();
    var getoond = lijst.slice(0, limiet);
    document.getElementById("c-telling").textContent =
      lijst.length === 1 ? "1 instrument" : lijst.length + " instrumenten";

    var host = document.getElementById("c-lijst");
    if (!lijst.length) {
      host.innerHTML = '<div class="empty">' + icon("i-search", 22, 1.6) +
        "<p><strong>Niets gevonden met deze combinatie.</strong></p>" +
        '<p class="small muted">Haal een filter weg of zoek op een ander woord.</p>' +
        '<button type="button" class="btn btn--small" data-wis="1">Wis alle filters</button></div>';
      document.getElementById("c-meer").innerHTML = "";
      return;
    }
    host.innerHTML = '<ul class="instegels">' + getoond.map(tegel).join("") + "</ul>";

    document.getElementById("c-meer").innerHTML = lijst.length > limiet
      ? '<button type="button" class="btn btn--block" id="c-meerknop">Toon volgende ' +
        Math.min(STAP, lijst.length - limiet) + " van " + (lijst.length - limiet) + "</button>"
      : "";
    var meer = document.getElementById("c-meerknop");
    if (meer) {
      meer.addEventListener("click", function () { limiet += STAP; render(); });
    }
  }

  function render() {
    renderFilters();
    renderChips();
    renderLijst();
    naarUrl();
  }

  /* ---------- Start ---------- */
  var vraagCode = uitUrl();

  /* Oude links van de vorm ?i=L-0412 openden de lijst op dat instrument.
     Nu heeft elk instrument een eigen pagina; stuur daarheen door. */
  if (vraagCode) {
    var doel = CAT.instrumenten.filter(function (i) { return i.code === vraagCode; })[0];
    if (doel) {
      window.location.replace(KOMPAS.basis + doel.pad);
      return;
    }
  }

  var veld = document.getElementById("c-zoek");
  veld.value = zoekterm;
  var zoek = function () { zoekterm = veld.value; limiet = STAP; render(); };
  veld.addEventListener("keydown", function (e) {
    if (e.key === "Enter") { e.preventDefault(); zoek(); }
  });
  document.getElementById("c-zoek-knop").addEventListener("click", zoek);
  document.addEventListener("click", function (e) {
    if (!e.target.closest("[data-wis]")) { return; }
    GROEPEN.forEach(function (g) { filters[g.id] = []; });
    zoekterm = "";
    veld.value = "";
    limiet = STAP;
    render();
  });

  render();
}());
