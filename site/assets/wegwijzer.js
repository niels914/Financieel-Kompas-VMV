"use strict";
/* ============================================================
   De financiële wegwijzer

   Drie vragen: welk hoofdthema, welk subthema, en voor welk type
   eigenaar. De eerste twee komen uit het navigatiemodel; dat is de
   indeling waarop het Kompas wordt gebouwd.

   De derde vraag geldt alleen voor de longlist. De 37 instrumenten
   met bronlink dragen geen eigenaartype — het zijn handreikingen,
   normen en rekentools die niet aan één eigenaar hangen. Die worden
   daarom apart getoond in plaats van weggefilterd.

   Bij de longlist is de koppeling aan een subthema redactioneel.
   De wegwijzer laat per subthema zien hoe die is gelegd; zonder die
   verantwoording is het een black box.
   ============================================================ */
(function () {
  var CAT = window.KOMPAS_CATALOGUS;
  var DATA = JSON.parse(document.getElementById("wegwijzerdata").textContent);
  if (!CAT || !DATA) { return; }

  var HOOFD = DATA.hoofdthemas;
  var EIGENAREN = [
    { code: "gemeente", label: "Gemeente",
      uitleg: "Het pand is van de gemeente zelf." },
    { code: "met_subsidierelatie", label: "Eigenaar met subsidierelatie",
      uitleg: "Een stichting, vereniging of school die subsidie van de gemeente krijgt." },
    { code: "zonder_subsidierelatie", label: "Eigenaar zonder subsidierelatie",
      uitleg: "Een particuliere of maatschappelijke eigenaar zonder subsidieband." }
  ];

  var STAPPEN = [
    { id: "hoofdthema", label: "Hoofdthema", vraag: "Op welk terrein ligt je vraag?",
      toelichting: "De acht hoofdthema's van het navigatiemodel. Kies wat het dichtst " +
        "bij je vraag ligt; je kunt altijd terug." },
    { id: "subthema", label: "Subthema", vraag: "Welk subthema is het precies?",
      toelichting: "Binnen dat hoofdthema onderscheidt het navigatiemodel deze subthema's." },
    { id: "eigenaar", label: "Eigenaar", vraag: "Van wie is het vastgoed?",
      toelichting: "Dit filtert hard binnen de longlist: lang niet elke regeling geldt " +
        "voor elk type eigenaar." }
  ];

  var antwoord = {};
  var stap = 0;

  function hoofdthema() {
    return HOOFD.filter(function (h) { return h.code === antwoord.hoofdthema; })[0] || null;
  }
  function subthema() {
    var h = hoofdthema();
    if (!h) { return null; }
    return h.subthemas.filter(function (s) { return s.code === antwoord.subthema; })[0] || null;
  }
  function klaar() { return STAPPEN.every(function (s) { return antwoord[s.id]; }); }

  /* ---------- De instrumenten die passen ---------- */
  function inSubthema(code) {
    return CAT.instrumenten.filter(function (i) {
      return (i.subthema || []).indexOf(code) !== -1;
    });
  }

  function opNaam(a, b) {
    var z = { Hoog: 0, Midden: 1, Laag: 2 };
    var za = z[a.zekerheid] === undefined ? 3 : z[a.zekerheid];
    var zb = z[b.zekerheid] === undefined ? 3 : z[b.zekerheid];
    if (za !== zb) { return za - zb; }
    return a.naam.localeCompare(b.naam, "nl");
  }

  function treffers() {
    if (!antwoord.subthema) { return { bron: [], longlist: [] }; }
    var alles = inSubthema(antwoord.subthema);
    return {
      bron: alles.filter(function (i) { return i.herkomst === "navigatiemodel"; })
        .sort(function (a, b) { return a.naam.localeCompare(b.naam, "nl"); }),
      longlist: alles.filter(function (i) {
        if (i.herkomst !== "longlist") { return false; }
        if (antwoord.eigenaar && (i.eigenaar || []).indexOf(antwoord.eigenaar) === -1) {
          return false;
        }
        return true;
      }).sort(opNaam)
    };
  }

  function catalogusUrl() {
    var p = [];
    if (antwoord.subthema) { p.push("subthema=" + encodeURIComponent(antwoord.subthema)); }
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

    if (s.id === "hoofdthema") {
      inhoud = '<div class="d-opties">' + HOOFD.map(function (h) {
        var namen = h.subthemas.map(function (x) { return x.naam; }).join(" · ");
        return optieKnop("hoofdthema", h.code, h.code + ". " + h.naam, namen,
          '<span class="chip chip--teal">' + h.aantal + "</span>");
      }).join("") + "</div>";

    } else if (s.id === "subthema") {
      var h = hoofdthema();
      inhoud = '<div class="d-opties">' + (h ? h.subthemas : []).map(function (t) {
        return optieKnop("subthema", t.code, t.nr + ". " + t.naam,
          t.metbron ? t.metbron + " met officiële bronlink" : null,
          '<span class="chip chip--teal">' + t.aantal + "</span>");
      }).join("") + "</div>";

    } else if (s.id === "eigenaar") {
      inhoud = '<div class="d-opties">' + EIGENAREN.map(function (e) {
        var n = inSubthema(antwoord.subthema).filter(function (i) {
          return (i.eigenaar || []).indexOf(e.code) !== -1;
        }).length;
        return optieKnop("eigenaar", e.code, e.label, e.uitleg,
          '<span class="chip chip--teal">' + n + "</span>");
      }).join("") + "</div>";
    }

    host.innerHTML = '<div class="qcard"><div class="qcard__head">' +
      '<span class="qcard__num" aria-hidden="true">' + (stap + 1) + "</span>" +
      "<h3>" + esc(s.vraag) + "</h3>" +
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
        /* Een ander hoofdthema maakt een eerder gekozen subthema ongeldig. */
        if (groep === "hoofdthema") { delete antwoord.subthema; delete antwoord.eigenaar; }
        if (groep === "subthema") { delete antwoord.eigenaar; }
        stap = Math.min(stap + 1, STAPPEN.length - 1);
        render();
      });
    });
    var terug = document.querySelector("#w-vraag [data-wterug]");
    if (terug) {
      terug.addEventListener("click", function () { stap = Math.max(0, stap - 1); render(); });
    }
  }

  function instrumentlijst(lijst, maximum) {
    return '<ul class="linklist">' + lijst.slice(0, maximum).map(function (i) {
      return '<li><a class="linklist__btn" href="' + esc(KOMPAS.basis + i.pad) +
        '" target="_blank" rel="noopener">' +
        "<span>" + esc(i.naam) + "</span>" +
        '<span class="linklist__meta">' + esc(i.omschrijving) +
        (i.bestuurslaag ? " · " + esc(i.bestuurslaag) : "") +
        (i.bron ? " · " + esc(i.bron) : "") + "</span>" +
        '<span class="arrow">' + icon("i-arrow-right", 16, 1.8) + "</span></a></li>";
    }).join("") + "</ul>" +
      (lijst.length > maximum
        ? '<p class="tiny muted">en nog ' + (lijst.length - maximum) + "</p>" : "");
  }

  function renderResultaat() {
    var host = document.getElementById("w-resultaat");
    if (!klaar()) { host.innerHTML = ""; return; }

    var t = treffers();
    var h = hoofdthema();
    var s = subthema();
    var eigenaarLabel = (EIGENAREN.filter(function (e) {
      return e.code === antwoord.eigenaar; })[0] || {}).label || "";

    /* De longlist groeperen op categorie: dat is zijn eigen ordening. */
    var perCat = {};
    t.longlist.forEach(function (i) {
      (perCat[i.categorie] = perCat[i.categorie] || []).push(i);
    });
    var cats = Object.keys(perCat).sort(function (a, b) {
      return perCat[b].length - perCat[a].length;
    });

    host.innerHTML = '<div class="result"><div class="card__body" style="padding:0">' +
      '<span class="viewhead__eyebrow">Dit past bij je vraag</span>' +
      '<h3 style="font-size:1.3rem;margin:4px 0 10px">' + esc(s ? s.naam : "") + "</h3>" +

      '<p class="notice"><span>' + icon("i-info", 16) + "</span><span>Je vraag ligt op het " +
      "terrein <strong>" + esc(h ? h.naam : "") + "</strong>, subthema <strong>" +
      esc(s ? s.naam : "") + "</strong>. Met " + esc(eigenaarLabel.toLowerCase()) +
      " blijven er <strong>" + (t.bron.length + t.longlist.length) +
      "</strong> instrumenten over.</span></p>" +

      (t.bron.length
        ? '<p class="effect__categorie">Met officiële bronlink (' + t.bron.length + ")</p>" +
          '<p class="tiny muted" style="margin:-4px 0 8px">Uit het navigatiemodel. Deze ' +
          "hangen niet aan één type eigenaar, dus ze blijven staan bij elke keuze.</p>" +
          instrumentlijst(t.bron, 8)
        : "") +

      (t.longlist.length
        ? cats.map(function (c) {
            return '<p class="effect__categorie">' + esc(c) + " (" + perCat[c].length + ")</p>" +
              instrumentlijst(perCat[c], 6);
          }).join("")
        : '<p class="small muted">Uit de longlist past er niets bij deze combinatie. Dat ' +
          "is een reële uitkomst: de longlist is nog niet compleet.</p>") +

      (s && s.toelichting
        ? '<p class="notice notice--neutral small" style="margin-top:14px"><span>' +
          icon("i-info", 15) + "</span><span><strong>Hoe deze koppeling is gelegd.</strong> " +
          esc(s.toelichting) + "</span></p>"
        : "") +

      '<div class="verifieer" style="margin-top:16px">' + icon("i-alert", 18, 1.8) +
      "<span><strong>Niet geverifieerd.</strong> " + esc(CAT.waarschuwing) + "</span></div>" +

      '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:14px">' +
      '<a class="btn btn--teal" href="' + catalogusUrl() + '">Alles in de catalogus ' +
      icon("i-arrow-right", 15, 1.9) + "</a>" +
      '<button type="button" class="btn btn--ghost" data-action="w-reset">Opnieuw beginnen</button>' +
      "</div></div></div>";
  }

  function renderProfiel() {
    var h = hoofdthema();
    var s = subthema();
    var e = EIGENAREN.filter(function (x) { return x.code === antwoord.eigenaar; })[0];
    var regels = [
      ["Hoofdthema", h ? h.naam : null],
      ["Subthema", s ? s.naam : null],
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
      var n = antwoord.subthema
        ? inSubthema(antwoord.subthema).length
        : (hoofdthema() ? hoofdthema().aantal : CAT.instrumenten.length);
      host.innerHTML = '<p class="small muted">Elke keuze maakt het beeld scherper. Na drie ' +
        "vragen zie je eerst de instrumenten met een officiële bron, en daarna die uit de " +
        "longlist, gegroepeerd per categorie.</p>" +
        '<hr class="divider"><span class="label">Nu nog in beeld</span>' +
        '<p style="font-size:1.8rem;font-weight:700;font-family:var(--font-kop);' +
        'color:var(--vmv-purple);line-height:1.1;margin:0">' + n + "</p>" +
        '<p class="small muted">van de ' + CAT.instrumenten.length + " instrumenten.</p>";
      return;
    }
    var lijst = treffers().longlist;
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
      '<p class="small muted">De wegwijzer kijkt alleen naar het subthema en het ' +
      "eigenaartype. Wil je ook op bestuurslaag, categorie of herkomst filteren, ga dan " +
      "door naar de catalogus.</p>";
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
