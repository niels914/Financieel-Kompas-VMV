"use strict";
/* ============================================================
   De financiële wegwijzer

   Drie vragen: in welke richting zoek je, welk thema is het precies,
   en voor welk type eigenaar. Daarna de instrumenten uit dat thema,
   met de reden erbij.

   De vertaalslag van "wat gaat het kosten" naar het thema "TCO" is
   redactioneel, en de wegwijzer laat zien dat hij hem maakt. Zonder
   die verantwoording is het een black box.
   ============================================================ */
(function () {
  var CAT = window.KOMPAS_CATALOGUS;
  var DATA = JSON.parse(document.getElementById("wegwijzerdata").textContent);
  if (!CAT || !DATA) { return; }

  var RICHTINGEN = DATA.richtingen;
  var EIGENAREN = [
    { code: "gemeente", label: "Gemeente",
      uitleg: "Het pand is van de gemeente zelf." },
    { code: "met_subsidierelatie", label: "Eigenaar met subsidierelatie",
      uitleg: "Een stichting, vereniging of school die subsidie van de gemeente krijgt." },
    { code: "zonder_subsidierelatie", label: "Eigenaar zonder subsidierelatie",
      uitleg: "Een particuliere of maatschappelijke eigenaar zonder subsidieband." }
  ];

  var STAPPEN = [
    { id: "richting", label: "Richting", vraag: "Waar gaat je vraag over?",
      toelichting: "Kies wat het dichtst bij je vraag ligt. Je kunt altijd terug." },
    { id: "thema", label: "Thema", vraag: "Welk thema is het precies?",
      toelichting: "Dit zijn de thema's uit het projectplan die bij jouw richting horen." },
    { id: "eigenaar", label: "Eigenaar", vraag: "Van wie is het vastgoed?",
      toelichting: "Dit filtert hard: lang niet elk instrument geldt voor elk type eigenaar." }
  ];

  var antwoord = {};
  var stap = 0;

  function richting() {
    return RICHTINGEN.filter(function (r) { return r.code === antwoord.richting; })[0] || null;
  }
  function klaar() { return STAPPEN.every(function (s) { return antwoord[s.id]; }); }

  /* ---------- De instrumenten die passen ---------- */
  function treffers() {
    if (!antwoord.thema) { return []; }
    return CAT.instrumenten.filter(function (i) {
      if (i.thema !== antwoord.thema) { return false; }
      if (antwoord.eigenaar && (i.eigenaar || []).indexOf(antwoord.eigenaar) === -1) {
        return false;
      }
      return true;
    }).sort(function (a, b) {
      var z = { Hoog: 0, Midden: 1, Laag: 2 };
      var za = z[a.zekerheid] === undefined ? 3 : z[a.zekerheid];
      var zb = z[b.zekerheid] === undefined ? 3 : z[b.zekerheid];
      if (za !== zb) { return za - zb; }
      return a.naam.localeCompare(b.naam, "nl");
    });
  }

  function catalogusUrl() {
    var p = [];
    if (antwoord.thema) { p.push("thema=" + encodeURIComponent(antwoord.thema)); }
    if (antwoord.eigenaar) { p.push("eigenaar=" + encodeURIComponent(antwoord.eigenaar)); }
    return KOMPAS.basis + "catalogus.html" + (p.length ? "?" + p.join("&") : "");
  }

  /* ---------- Weergave ---------- */
  function optieKnop(groep, code, naam, sub, extra) {
    return '<button type="button" class="d-optie" data-wgroep="' + esc(groep) +
      '" data-wcode="' + esc(code) + '" aria-pressed="' +
      (antwoord[groep] === code ? "true" : "false") + '">' +
      '<span><span class="d-optie__naam">' + esc(naam) + "</span>" +
      (sub ? '<span class="d-optie__sub">' + esc(sub) + "</span>" : "") + "</span>" +
      (extra || "") + "</button>";
  }

  function renderStappen() {
    document.getElementById("w-stappen").innerHTML = STAPPEN.map(function (s, i) {
      var kl = antwoord[s.id] ? "is-klaar" : (i === stap && !klaar() ? "is-nu" : "");
      return '<span class="d-stap ' + kl + '">' + (i + 1) + ". " + esc(s.label) + "</span>";
    }).join("");
    var gedaan = STAPPEN.filter(function (s) { return antwoord[s.id]; }).length;
    document.getElementById("w-voortgang").textContent =
      gedaan + " van " + STAPPEN.length + " beantwoord";
  }

  function renderVraag() {
    var host = document.getElementById("w-vraag");
    if (klaar()) { host.innerHTML = ""; return; }
    var s = STAPPEN[stap];
    var inhoud = "";

    if (s.id === "richting") {
      inhoud = '<div class="d-opties">' + RICHTINGEN.map(function (r) {
        return optieKnop("richting", r.code, r.titel, r.uitleg,
          '<span class="chip chip--teal">' + r.aantal + "</span>");
      }).join("") + "</div>";

    } else if (s.id === "thema") {
      var r = richting();
      var themas = r ? r.themas : [];
      inhoud = '<div class="d-opties">' + themas.map(function (t) {
        var n = CAT.instrumenten.filter(function (i) { return i.thema === t; }).length;
        return optieKnop("thema", t, t, null,
          '<span class="chip chip--teal">' + n + "</span>");
      }).join("") + "</div>";

    } else if (s.id === "eigenaar") {
      inhoud = '<div class="d-opties">' + EIGENAREN.map(function (e) {
        var n = CAT.instrumenten.filter(function (i) {
          return i.thema === antwoord.thema && (i.eigenaar || []).indexOf(e.code) !== -1;
        }).length;
        return optieKnop("eigenaar", e.code, e.label, e.uitleg,
          '<span class="chip chip--teal">' + n + "</span>");
      }).join("") + "</div>";
    }

    host.innerHTML = '<div class="qcard"><div class="qcard__head">' +
      '<span class="qcard__num" aria-hidden="true">' + (stap + 1) + "</span>" +
      '<h3>' + esc(s.vraag) + "</h3>" +
      '<span class="chip chip--demo" style="margin-left:auto">stap ' + (stap + 1) +
      " van " + STAPPEN.length + "</span></div>" +
      '<p class="small muted" style="margin-bottom:14px">' + esc(s.toelichting) + "</p>" +
      inhoud +
      (stap > 0 ? '<button type="button" class="btn btn--ghost btn--small" ' +
        'style="margin-top:14px" data-wterug="1">Vorige vraag</button>' : "") +
      "</div>";

    $$("#w-vraag [data-wgroep]").forEach(function (knop) {
      knop.addEventListener("click", function () {
        var groep = knop.dataset.wgroep;
        antwoord[groep] = knop.dataset.wcode;
        // Een andere richting maakt een eerder gekozen thema ongeldig.
        if (groep === "richting") { delete antwoord.thema; delete antwoord.eigenaar; }
        if (groep === "thema") { delete antwoord.eigenaar; }
        stap = Math.min(stap + 1, STAPPEN.length - 1);
        render();
      });
    });
    var terug = document.querySelector("#w-vraag [data-wterug]");
    if (terug) {
      terug.addEventListener("click", function () { stap = Math.max(0, stap - 1); render(); });
    }
  }

  function renderResultaat() {
    var host = document.getElementById("w-resultaat");
    if (!klaar()) { host.innerHTML = ""; return; }

    var lijst = treffers();
    var r = richting();
    var eigenaarLabel = (EIGENAREN.filter(function (e) {
      return e.code === antwoord.eigenaar; })[0] || {}).label || "";

    // Groeperen op categorie: dat is de ordening die de longlist zelf heeft.
    var perCat = {};
    lijst.forEach(function (i) { (perCat[i.categorie] = perCat[i.categorie] || []).push(i); });
    var cats = Object.keys(perCat).sort(function (a, b) {
      return perCat[b].length - perCat[a].length;
    });

    host.innerHTML = '<div class="result"><div class="card__body" style="padding:0">' +
      '<span class="viewhead__eyebrow">Dit past bij je vraag</span>' +
      '<h3 style="font-size:1.3rem;margin:4px 0 10px">' + esc(antwoord.thema) + "</h3>" +

      '<p class="notice"><span>' + icon("i-info", 16) + "</span><span>Je vraag ging over " +
      "<strong>" + esc(r ? r.titel.replace(/\?$/, "").toLowerCase() : "") + "</strong>. " +
      "Binnen die richting noemt het projectplan dit thema <strong>" +
      esc(antwoord.thema) + "</strong>. Samen met " + esc(eigenaarLabel.toLowerCase()) +
      " blijven er <strong>" + lijst.length + "</strong> instrumenten over.</span></p>" +

      (lijst.length
        ? cats.map(function (c) {
            return '<p class="effect__categorie">' + esc(c) + " (" + perCat[c].length + ")</p>" +
              '<ul class="linklist">' + perCat[c].slice(0, 6).map(function (i) {
                return '<li><a class="linklist__btn" href="' + KOMPAS.basis +
                  "catalogus.html?i=" + encodeURIComponent(i.code) + '">' +
                  "<span>" + esc(i.naam) + "</span>" +
                  '<span class="linklist__meta">' + esc(i.omschrijving) + " · " +
                  esc(i.bestuurslaag) + "</span>" +
                  '<span class="arrow">' + icon("i-arrow-right", 16, 1.8) + "</span></a></li>";
              }).join("") + "</ul>" +
              (perCat[c].length > 6
                ? '<p class="tiny muted">en nog ' + (perCat[c].length - 6) +
                  " in deze categorie</p>" : "");
          }).join("")
        : '<p class="small muted">Er staat nog geen instrument in de catalogus dat bij ' +
          "deze combinatie past. Dat is een reële uitkomst: de longlist is nog niet " +
          "compleet.</p>") +

      '<div class="verifieer" style="margin-top:16px">' + icon("i-alert", 18, 1.8) +
      "<span><strong>Niet geverifieerd.</strong> " + esc(CAT.waarschuwing) + "</span></div>" +

      '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:14px">' +
      '<a class="btn btn--teal" href="' + catalogusUrl() + '">Alles in de catalogus ' +
      icon("i-arrow-right", 15, 1.9) + "</a>" +
      '<button type="button" class="btn btn--ghost" data-action="w-reset">Opnieuw beginnen</button>' +
      "</div></div></div>";
  }

  function renderProfiel() {
    var r = richting();
    var e = EIGENAREN.filter(function (x) { return x.code === antwoord.eigenaar; })[0];
    var regels = [
      ["Richting", r ? r.titel : null],
      ["Thema", antwoord.thema],
      ["Eigenaar", e ? e.label : null]
    ];
    document.getElementById("w-profiel").innerHTML = regels.map(function (x) {
      return "<div><dt>" + esc(x[0]) + "</dt><dd>" +
        (x[1] ? esc(x[1]) : '<span class="muted">nog niet gekozen</span>') + "</dd></div>";
    }).join("");
  }

  function renderZijpaneel() {
    var host = document.getElementById("w-zijpaneel");
    if (!klaar()) {
      var n = antwoord.thema
        ? CAT.instrumenten.filter(function (i) { return i.thema === antwoord.thema; }).length
        : (richting() ? richting().aantal : CAT.instrumenten.length);
      host.innerHTML = '<p class="small muted">Elke keuze maakt het beeld scherper. Na drie ' +
        "vragen zie je de instrumenten die bij je thema horen, gegroepeerd per categorie.</p>" +
        '<hr class="divider"><span class="label">Nu nog in beeld</span>' +
        '<p style="font-size:1.8rem;font-weight:700;font-family:var(--font-kop);' +
        'color:var(--vmv-purple);line-height:1.1;margin:0">' + n + "</p>" +
        '<p class="small muted">van de ' + CAT.instrumenten.length + " instrumenten.</p>";
      return;
    }
    var lijst = treffers();
    var lagen = {};
    lijst.forEach(function (i) { lagen[i.bestuurslaag] = (lagen[i.bestuurslaag] || 0) + 1; });
    host.innerHTML = '<span class="label">Verdeling over bestuurslagen</span>' +
      (Object.keys(lagen).length
        ? '<div class="chip-row" style="margin-bottom:14px">' +
          Object.keys(lagen).sort(function (a, b) { return lagen[b] - lagen[a]; })
            .map(function (l) {
              return '<span class="chip">' + esc(l) + " " + lagen[l] + "</span>";
            }).join("") + "</div>"
        : '<p class="small muted">—</p>') +
      '<hr class="divider">' +
      '<p class="small muted">De wegwijzer kijkt alleen naar het thema en het eigenaartype. ' +
      "Wil je ook op bestuurslaag of categorie filteren, ga dan door naar de catalogus.</p>";
  }

  function render() {
    renderStappen();
    renderVraag();
    renderResultaat();
    renderProfiel();
    renderZijpaneel();
  }

  document.addEventListener("click", function (e) {
    if (!e.target.closest('[data-action="w-reset"]')) { return; }
    antwoord = {};
    stap = 0;
    render();
  });

  render();
}());
