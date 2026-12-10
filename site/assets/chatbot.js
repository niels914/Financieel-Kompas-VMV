"use strict";
/* ============================================================
   De chatbotdemo

   Het gesprek is geschreven, niet gegenereerd. De bezoeker klikt
   steeds het antwoord dat hij zou geven; de bot antwoordt. Dat voelt
   als een gesprek zonder te doen alsof er een taalmodel meekijkt.

   Het eindigt bij echte instrumenten uit de catalogus, met doorklik.
   ============================================================ */
(function () {
  var DATA = JSON.parse(document.getElementById("chatdata").textContent);
  if (!DATA) { return; }

  var GESPREK = DATA.gesprek;
  var INSTRUMENTEN = DATA.instrumenten;
  var verloop = document.getElementById("chat-verloop");
  var suggestie = document.getElementById("chat-suggestie");
  var klaar = document.getElementById("chat-klaar");
  var n = 0;
  var tikker = null;

  var traag = window.matchMedia
    && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function klok(i) {
    // Een oplopende tijd, puur om het als gesprek te laten lezen.
    var m = 14 + Math.floor(i * 0.7);
    return "10:" + (m < 10 ? "0" : "") + m;
  }

  function bel(wie, tekst, i) {
    var bot = wie === "bot";
    return '<div class="msg msg--' + (bot ? "bot" : "user") + '">' +
      '<span class="msg__avatar" aria-hidden="true">' + (bot ? "VK" : "JIJ") + "</span>" +
      '<div class="msg__bubble">' + tekst +
      '<span class="msg__time">' + klok(i) + "</span></div></div>";
  }

  function instrumentlijst() {
    return '<ul class="linklist">' + INSTRUMENTEN.map(function (i) {
      return '<li><a class="linklist__btn" href="' + KOMPAS.basis +
        "catalogus.html?i=" + encodeURIComponent(i.code) + '">' +
        "<span>" + esc(i.naam) + "</span>" +
        '<span class="linklist__meta">' + esc(i.omschrijving) +
        (i.uitvoerder ? " · " + esc(i.uitvoerder) : "") + "</span>" +
        '<span class="arrow">' + icon("i-arrow-right", 16, 1.8) + "</span></a></li>";
    }).join("") + "</ul>";
  }

  function toonTikt() {
    var el = document.createElement("div");
    el.className = "msg msg--bot";
    el.id = "chat-tikt";
    el.innerHTML = '<span class="msg__avatar" aria-hidden="true">VK</span>' +
      '<div class="msg__bubble"><span class="chat-tikt" aria-label="De chatbot typt">' +
      "<span></span><span></span><span></span></span></div>";
    verloop.appendChild(el);
  }

  function wegTikt() {
    var el = document.getElementById("chat-tikt");
    if (el && el.parentNode) { el.parentNode.removeChild(el); }
  }

  function volgende() {
    if (n >= GESPREK.length) { afronden(); return; }
    var beurt = GESPREK[n];

    if (beurt.wie === "ik") {
      // De bezoeker klikt zijn eigen antwoord; daarna typt de bot.
      suggestie.innerHTML = '<button type="button" class="chat-suggestie__knop" id="chat-knop">' +
        esc(beurt.tekst) + icon("i-arrow-right", 15, 1.9) + "</button>";
      document.getElementById("chat-knop").addEventListener("click", function () {
        suggestie.innerHTML = "";
        verloop.insertAdjacentHTML("beforeend", bel("ik", esc(beurt.tekst), n));
        n += 1;
        toonTikt();
        tikker = window.setTimeout(function () { wegTikt(); volgende(); }, traag ? 0 : 650);
      });
      return;
    }

    verloop.insertAdjacentHTML("beforeend", bel("bot", beurt.tekst, n));
    n += 1;
    volgende();
  }

  function afronden() {
    verloop.insertAdjacentHTML("beforeend", bel("bot", instrumentlijst(), n));
    verloop.insertAdjacentHTML("beforeend", bel("bot",
      "Let op: deze instrumenten zijn <strong>nog niet geverifieerd</strong>. Controleer " +
      "naam, openstelling en voorwaarden bij de uitvoerder voordat je er iets op baseert. " +
      "Zal ik ze in de catalogus naast elkaar zetten?", n + 1));
    suggestie.innerHTML = "";
    klaar.innerHTML =
      '<a class="btn btn--teal" href="' + KOMPAS.basis +
      'catalogus.html?subcategorie=Sport">Deze instrumenten in de catalogus ' +
      icon("i-arrow-right", 15, 1.9) + "</a>" +
      '<button type="button" class="btn" id="chat-opnieuw">' +
      icon("i-refresh", 15, 1.8) + " Speel het gesprek opnieuw af</button>";
    document.getElementById("chat-opnieuw").addEventListener("click", start);
  }

  function start() {
    if (tikker) { window.clearTimeout(tikker); }
    verloop.innerHTML = "";
    suggestie.innerHTML = "";
    klaar.innerHTML = "";
    n = 0;
    volgende();
  }

  start();
}());
