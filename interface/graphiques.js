"use strict";
/* Petite bibliothèque SVG autonome (aucun accès Internet). Chaque figure contient son
   titre, sa légende et sa source : le PNG exporté est utilisable tel quel dans le rapport. */
const COUL = ["#257de0", "#f47230", "#00b894", "#f2a600"];
const ORDRE = ["#86b6ef", "#2a78d6", "#104281"];          // 5, 10, 20 MHz
const POLICE = "Ubuntu, system-ui, sans-serif";
const nf = (v, d = 1) => v === null || v === undefined || Number.isNaN(v) ? "–" :
  Number(v).toLocaleString("fr-FR", {minimumFractionDigits: d, maximumFractionDigits: d});

function el(nom, attrs = {}, ...enfants) {
  const svg = ["svg","g","rect","circle","line","path","text","tspan","polygon","title","defs","marker"].includes(nom);
  const n = svg ? document.createElementNS("http://www.w3.org/2000/svg", nom) : document.createElement(nom);
  for (const [k, v] of Object.entries(attrs)) {
    if (k.startsWith("on")) n[k] = v;
    else if (v !== null && v !== undefined && v !== false) n.setAttribute(k, v === true ? "" : v);
  }
  for (const e of enfants.flat(Infinity)) if (e !== null && e !== undefined && e !== false)
    n.append(e instanceof Node ? e : document.createTextNode(e));
  return n;
}
const T = (x, y, texte, a = {}) => el("text", {x, y, fill: "#191919", "font-size": 12, ...a}, texte);

function bulle(noeud, texte) {
  const b = () => document.getElementById("bulle");
  noeud.addEventListener("mousemove", e => {
    const z = b(); z.textContent = texte; z.style.display = "block";
    z.style.left = Math.min(e.clientX + 14, innerWidth - z.offsetWidth - 8) + "px";
    z.style.top = (e.clientY + 14) + "px";
  });
  noeud.addEventListener("mouseleave", () => b().style.display = "none");
  return noeud;
}

function racine(l, h, titre, sousTitre) {
  const s = el("svg", {viewBox: `0 0 ${l} ${h}`, "font-family": POLICE, role: "img", "aria-label": titre});
  s.append(el("rect", {x: 0, y: 0, width: l, height: h, fill: "#ffffff"}));
  s.append(T(12, 20, titre, {"font-size": 15, "font-weight": 700}));
  if (sousTitre) s.append(T(12, 38, sousTitre, {fill: "#5f6670"}));
  return s;
}

function legende(s, series, y) {
  let x = 12;
  for (const serie of series) {
    s.append(el("rect", {x, y: y - 9, width: 11, height: 11, rx: 3, fill: serie.couleur}));
    s.append(T(x + 16, y + 1, serie.nom));
    x += 34 + serie.nom.length * 6.6;
  }
}

function exporter(svg, nom) {
  const v = svg.viewBox.baseVal, copie = svg.cloneNode(true);
  copie.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  copie.setAttribute("width", v.width); copie.setAttribute("height", v.height);
  const image = new Image();
  image.onload = () => {
    const c = document.createElement("canvas"); c.width = v.width * 3; c.height = v.height * 3;
    const g = c.getContext("2d"); g.scale(3, 3); g.drawImage(image, 0, 0);
    c.toBlob(b => { const a = el("a", {href: URL.createObjectURL(b), download: nom + ".png"});
      document.body.append(a); a.click(); a.remove(); }, "image/png");
  };
  image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(copie));
}

function tableau(entetes, lignes) {
  return el("div", {class: "defile"}, el("table", {},
    el("thead", {}, el("tr", {}, entetes.map(e => el("th", {}, e)))),
    el("tbody", {}, lignes.map(l => el("tr", {}, l.map(c => el("td", {}, c)))))));
}

/* carte = figure + boutons PNG et tableau */
function figure(svg, donnees) {
  const titre = svg.getAttribute("aria-label");
  const nom = titre.normalize("NFD").replace(/[^\w ]/g, "").trim().replace(/ +/g, "_").toLowerCase().slice(0, 60);
  const zone = el("div", {hidden: true});
  if (donnees) zone.append(tableau(donnees[0], donnees[1]));
  return el("div", {class: "carte"}, svg, el("div", {class: "outils"},
    donnees && el("button", {onclick: () => zone.hidden = !zone.hidden}, "Tableau"),
    el("button", {onclick: () => exporter(svg, nom), class: "png"}, "Télécharger PNG")), zone);
}

function pas(max) {
  const brut = max / 5, p = 10 ** Math.floor(Math.log10(brut || 1));
  return [1, 2, 2.5, 5, 10].map(k => k * p).find(k => k >= brut) || p;
}

function cadre(s, {g, d, h, b, l, H}, ymax, yTitre) {
  const p = pas(ymax), haut = Math.ceil(ymax / p - 1e-9) * p;
  const Y = v => H - b - (v / haut) * (H - b - h);
  for (let v = 0; v <= haut + p / 2; v += p) {
    s.append(el("line", {x1: g, x2: l - d, y1: Y(v), y2: Y(v), stroke: v ? "#e6e9ee" : "#8a919b"}));
    s.append(T(g - 7, Y(v) + 4, nf(v, p < 1 ? (p < .1 ? 2 : 1) : (p % 1 ? 1 : 0)), {"text-anchor": "end", fill: "#5f6670", "font-size": 11}));
  }
  s.append(T(14, (H - b + h) / 2, yTitre, {"text-anchor": "middle", fill: "#5f6670",
    transform: `rotate(-90 14 ${(H - b + h) / 2})`}));
  return Y;
}

/* barres groupées ou empilées */
function barres({titre, sousTitre, categories, series, yTitre, xTitre = "", empile = false, etiquettes = true, dec = 1, l = 640, H = 340}) {
  const s = racine(l, H, titre, sousTitre), m = {g: 62, d: 12, h: 74, b: xTitre ? 50 : 34, l, H};
  const sommes = categories.map((_, i) => series.reduce((a, x) => a + (x.valeurs[i] || 0), 0));
  const ymax = empile ? Math.max(...sommes) : Math.max(...series.flatMap(x => x.valeurs.map((v, i) => (v || 0) + (x.ic?.[i] || 0))));
  if (series.length > 1) legende(s, series, 57);
  const Y = cadre(s, m, ymax * 1.08, yTitre), pasX = (l - m.g - m.d) / categories.length;
  const n = empile ? 1 : series.length, lb = Math.min(46, (pasX * .8) / n);
  categories.forEach((cat, i) => {
    const x0 = m.g + pasX * i + (pasX - n * lb) / 2; let base = 0;
    series.forEach((serie, j) => {
      const v = serie.valeurs[i]; if (v === null || v === undefined) return;
      const x = x0 + (empile ? 0 : j * lb), y = Y(base + v), hauteur = Math.max(0, Y(base) - y - (empile ? 1.5 : 0));
      s.append(bulle(el("rect", {x: x + 1, y, width: lb - 2, height: hauteur, rx: 2, fill: serie.couleur}),
        `${cat} · ${serie.nom}\n${nf(v, dec)} ${yTitre}`));
      if (serie.ic?.[i]) { const c = x + lb / 2;
        s.append(el("path", {d: `M${c} ${Y(v + serie.ic[i])}V${Y(v - serie.ic[i])}M${c - 4} ${Y(v + serie.ic[i])}h8M${c - 4} ${Y(v - serie.ic[i])}h8`, stroke: "#191919", fill: "none"})); }
      if (etiquettes && !empile) {
        const texte = nf(v, dec), yt = Y(v + (serie.ic?.[i] || 0)) - 5;
        if (lb >= texte.length * 6) s.append(T(x + lb / 2, yt, texte, {"text-anchor": "middle", "font-size": 10.5}));
      }
      if (empile) base += v;
    });
    if (empile && etiquettes) s.append(T(x0 + lb / 2, Y(base) - 5, nf(base, dec), {"text-anchor": "middle", "font-size": 11, "font-weight": 600}));
    s.append(T(m.g + pasX * (i + .5), H - m.b + 17, cat, {"text-anchor": "middle", "font-size": 11}));
  });
  if (xTitre) s.append(T((m.g + l - m.d) / 2, H - 10, xTitre, {"text-anchor": "middle", fill: "#5f6670"}));
  return s;
}

/* courbes : x numérique ou catégoriel */
function courbes({titre, sousTitre, x, series, yTitre, xTitre = "", categoriel = false, points = true, reperes = [], dec = 1, ymax, l = 640, H = 340}) {
  const s = racine(l, H, titre, sousTitre), m = {g: 62, d: 20, h: 74, b: 50, l, H};
  if (series.length > 1) legende(s, series, 57);
  const haut = ymax || Math.max(...series.flatMap(c => c.y.filter(v => v !== null))) * 1.08;
  const Y = cadre(s, m, haut, yTitre);
  const xmin = categoriel ? 0 : Math.min(...x), xmax = categoriel ? x.length - 1 : Math.max(...x);
  const X = i => m.g + 8 + ((categoriel ? i : x[i]) - xmin) / (xmax - xmin || 1) * (l - m.g - m.d - 16);
  const nbG = categoriel ? x.length : 6;
  for (let k = 0; k < nbG; k++) {
    const v = categoriel ? x[k] : xmin + (xmax - xmin) * k / (nbG - 1);
    const px = categoriel ? X(k) : m.g + 8 + k / (nbG - 1) * (l - m.g - m.d - 16);
    s.append(T(px, H - m.b + 17, categoriel ? v : nf(v, xmax - xmin < 5 ? 2 : xmax - xmin < 12 ? 1 : 0), {"text-anchor": "middle", "font-size": 11}));
  }
  s.append(T((m.g + l - m.d) / 2, H - 10, xTitre, {"text-anchor": "middle", fill: "#5f6670"}));
  for (const r of reperes) {
    const px = m.g + 8 + (r.x - xmin) / (xmax - xmin) * (l - m.g - m.d - 16);
    s.append(el("line", {x1: px, x2: px, y1: m.h, y2: H - m.b, stroke: r.couleur || "#191919", "stroke-dasharray": "5 4"}));
    s.append(T(px + 4, m.h + 10 + (r.dy || 0), r.nom, {"font-size": 11, fill: r.couleur || "#191919"}));
  }
  for (const c of series) {
    let d = "", leve = true;
    c.y.forEach((v, i) => { if (v === null) { leve = true; return; } d += `${leve ? "M" : "L"}${X(i)} ${Y(Math.min(v, haut))}`; leve = false; });
    s.append(el("path", {d, fill: "none", stroke: c.couleur, "stroke-width": 2}));
    if (points) c.y.forEach((v, i) => { if (v === null) return;
      if (c.ic?.[i]) s.append(el("path", {d: `M${X(i)} ${Y(v + c.ic[i])}V${Y(Math.max(0, v - c.ic[i]))}`, stroke: c.couleur}));
      s.append(el("circle", {cx: X(i), cy: Y(v), r: 4, fill: c.couleur, stroke: "#fff", "stroke-width": 1.5})); });
  }
  const guide = el("line", {y1: m.h, y2: H - m.b, stroke: "#8a919b", visibility: "hidden"});
  const zone = el("rect", {x: m.g, y: m.h, width: l - m.g - m.d, height: H - m.b - m.h, fill: "transparent"});
  s.append(guide, zone);
  zone.addEventListener("mousemove", e => {
    const px = new DOMPoint(e.clientX, e.clientY).matrixTransform(s.getScreenCTM().inverse()).x;
    let i = 0; for (let k = 1; k < x.length; k++) if (Math.abs(X(k) - px) < Math.abs(X(i) - px)) i = k;
    guide.setAttribute("x1", X(i)); guide.setAttribute("x2", X(i)); guide.setAttribute("visibility", "visible");
    const z = document.getElementById("bulle");
    z.textContent = [`${xTitre || "x"} : ${x[i]}`, ...series.map(c => `${c.nom} : ${nf(c.y[i], dec)}`)].join("\n");
    z.style.display = "block"; z.style.left = Math.min(e.clientX + 14, innerWidth - 220) + "px"; z.style.top = e.clientY + 14 + "px";
  });
  zone.addEventListener("mouseleave", () => { guide.setAttribute("visibility", "hidden"); document.getElementById("bulle").style.display = "none"; });
  return s;
}
