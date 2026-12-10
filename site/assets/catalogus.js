"use strict";
/* ============================================================
   De instrumentencatalogus

   628 instrumenten uit de longlist. Elk instrument heeft één zin van
   gemiddeld 41 tekens; daar is een eigen pagina te leeg voor. De rij
   toont wat er is en klapt uit voor de rest.

   Wat we daarmee niet opgeven: ?i=L-0412 opent de lijst op dat
   instrument, uitgeklapt en in beeld. Linken, printen en doorsturen
   blijft dus gewoon werken.
   ============================================================ */
(function () {
  var CAT = window.KOMPAS_CATALOGUS;
  if (!CAT) { return; }

  var GROEPEN = CAT.groepen;
  var filters = {};
  var open = {};
  var zoekterm = "";
  var limiet = 40;
  var STAP = 40;
  var uitgeklapt = {};
  var gemarkeerd = null;

  GROEPEN.forEach(function (g) { filters[g.id] = []; open[g.id] = !!g.open; });

  var EIGENAARLABEL = {
    gemeente: "Gemeente",
    met_subsidierelatie: "Eigenaar met subsidierelatie",
    zonder_subsidierelatie: "Eigenaar zonder subsidierelatie"
  };

  /* ---------- URL in en uit ---------- */
  function uitUrl() {
    var p = new URLSearchParams(window.location.search);
    GROEPEN.forEach(function (g) {
      var w = p.get(g.id);
      if (w) { filters[g.id] = w.split(",").filter(Boolean); open[g.id] = true; }
    });
    if (p.get("zoek")) { zoekterm = p.get("zoek"); }
    var i = p.get("i");
    if (i) { uitgeklapt[i] = true; gemarkeerd = i; }
  }

  function naarUrl() {
    var p = new URLSearchParams();
    GROEPEN.forEach(function (g) {
      if (filters[g.id].length) { p.set(g.id, filters[g.id].join(",")); }
    });
    if (zoekterm) { p.set("zoek", zoekterm); }
    if (gemarkeerd) { p.set("i", gemarkeerd); }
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
    return groepId === "eigenaar" ? (i.eigenaar || []) : [i[groepId]];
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

  /* ---------- De rijen ---------- */
  function zekerheidBadge(i) {
    if (!i.zekerheid) { return ""; }
    return '<span class="zeker zeker--' + esc(i.zekerheid.toLowerCase()) + '" ' +
      'title="Inschatting van de opsteller dat dit instrument onder deze naam bestaat en actueel is">' +
      "zekerheid " + esc(i.zekerheid.toLowerCase()) + "</span>";
  }

  function paneel(i) {
    var rijen = [
      ["Categorie", i.categorie],
      ["Subcategorie", i.subcategorie],
      ["Bestuurslaag", i.bestuurslaag],
      ["Financieel thema", i.thema],
      ["Uitvoerder of bron", i.uitvoerder || null],
      ["Voor welke eigenaar", (i.eigenaar || []).map(function (e) {
        return EIGENAARLABEL[e] || e;
      }).join(", ") || null],
      ["Zekerheid", i.zekerheid ? i.zekerheid.toLowerCase() +
        " — inschatting van de opsteller, geen controle bij de bron" : null],
      ["Code in de longlist", i.code]
    ];
    return '<dl class="deflist">' + rijen.filter(function (r) { return r[1]; })
      .map(function (r) {
        return "<div><dt>" + esc(r[0]) + "</dt><dd>" + esc(r[1]) + "</dd></div>";
      }).join("") + "</dl>" +
      '<p class="leeg" style="margin-top:14px">' + icon("i-alert", 15) +
      "<span>Dit instrument is <strong>niet geverifieerd</strong> en heeft nog geen bronlink. " +
      "Controleer naam, openstelling, doelgroep en voorwaarden bij de uitvoerder voordat je " +
      "er iets op baseert.</span></p>" +
      '<div class="ins__acties">' +
      '<button type="button" class="btn btn--small" data-kopieer="' + esc(i.code) + '">' +
      icon("i-link", 14, 1.9) + " Kopieer link naar dit instrument</button>" +
      '<button type="button" class="btn btn--small" data-selectie="' + esc(i.code) +
      '" data-selectienaam="' + esc(i.naam) + '" aria-pressed="false">' +
      icon("i-bookmark", 14, 1.9) + ' <span class="selectie-label">Zet in mijn selectie</span></button>' +
      "</div>";
  }

  function rij(i) {
    var uit = !!uitgeklapt[i.code];
    return '<article class="ins' + (uit ? " is-open" : "") +
      (gemarkeerd === i.code ? " is-gemarkeerd" : "") + '" id="i-' + esc(i.code) + '">' +
      '<button type="button" class="ins__kop" aria-expanded="' + (uit ? "true" : "false") +
      '" aria-controls="p-' + esc(i.code) + '" data-rij="' + esc(i.code) + '">' +
      '<span class="ins__naam">' + esc(i.naam) + "</span>" +
      '<span class="ins__zin">' + esc(i.omschrijving) + "</span>" +
      '<span class="ins__meta">' +
      '<span class="chip chip--purple">' + esc(i.categorie) + "</span>" +
      '<span class="chip chip--teal">' + esc(i.bestuurslaag) + "</span>" +
      '<span class="chip">' + esc(i.thema) + "</span>" +
      zekerheidBadge(i) + "</span>" +
      '<span class="ins__pijl">' + icon("i-chevron-down", 18, 2) + "</span>" +
      "</button>" +
      '<div class="ins__paneel" id="p-' + esc(i.code) + '"' + (uit ? "" : " hidden") + ">" +
      (uit ? paneel(i) : "") + "</div></article>";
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
    host.innerHTML = getoond.map(rij).join("");

    document.getElementById("c-meer").innerHTML = lijst.length > limiet
      ? '<button type="button" class="btn btn--block" id="c-meerknop">Toon volgende ' +
        Math.min(STAP, lijst.length - limiet) + " van " + (lijst.length - limiet) + "</button>"
      : "";
    var meer = document.getElementById("c-meerknop");
    if (meer) {
      meer.addEventListener("click", function () { limiet += STAP; render(); });
    }

    $$("#c-lijst [data-rij]").forEach(function (k) {
      k.addEventListener("click", function () {
        var code = k.dataset.rij;
        uitgeklapt[code] = !uitgeklapt[code];
        gemarkeerd = uitgeklapt[code] ? code : null;
        render();
      });
    });
    $$("#c-lijst [data-kopieer]").forEach(function (k) {
      k.addEventListener("click", function (e) {
        e.stopPropagation();
        var url = window.location.origin + window.location.pathname + "?i=" + k.dataset.kopieer;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).then(function () {
            toast("Link gekopieerd.");
          }).catch(function () { toast(url); });
        } else { toast(url); }
      });
    });
    verversSelectie();
  }

  function render() {
    renderFilters();
    renderChips();
    renderLijst();
    naarUrl();
  }

  /* ---------- Start ---------- */
  uitUrl();
  var veld = document.getElementById("c-zoek");
  veld.value = zoekterm;
  var zoek = function () { zoekterm = veld.value; limiet = STAP; gemarkeerd = null; render(); };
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
    gemarkeerd = null;
    render();
  });

  /* Komt er een ?i= binnen, dan moet dat instrument ook zichtbaar zijn:
     desnoods wordt de lijst verlengd tot het erbij staat. */
  if (gemarkeerd) {
    var alles = resultaten();
    var plek = alles.map(function (i) { return i.code; }).indexOf(gemarkeerd);
    if (plek >= limiet) { limiet = Math.ceil((plek + 1) / STAP) * STAP; }
  }

  render();

  if (gemarkeerd) {
    var el = document.getElementById("i-" + gemarkeerd);
    if (el) { el.scrollIntoView({ block: "center" }); }
  }
}());
