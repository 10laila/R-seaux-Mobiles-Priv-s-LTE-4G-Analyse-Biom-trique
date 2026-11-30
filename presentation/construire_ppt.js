/* Construit la présentation du mini-projet (groupe A4).
 * Usage : node construire_ppt.js <dossier_assets> <donnees.json> <sortie.pptx> <dossier_skill_pptx>
 * (pptxgenjs doit être trouvable : NODE_PATH=.../node_modules)                                   */
const fs = require("fs");
const path = require("path");
const PptxGenJS = require("pptxgenjs");
const [ASSETS, JSONF, SORTIE, SKILL] = process.argv.slice(2);
const D = JSON.parse(fs.readFileSync(JSONF, "utf8"));
const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));

const THEME = { name: "A4 LTE Biometrie", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1A1A1A", lt1: "FFFFFF", dk2: "0F2742", lt2: "EEF3F9", accent1: "1766C2", accent2: "D9620F",
    accent3: "00897B", accent4: "E0A100", accent5: "C62828", accent6: "2E7D32", hlink: "1766C2", folHlink: "6A3FA0" } };
const H = THEME.colors;
const pres = new PptxGenJS();
pres.layout = "LAYOUT_WIDE";            // 13,333 x 7,5 pouces
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Réseaux Mobiles Privés LTE/4G : Analyse Biométrique";
pres.author = "Groupe A4 - ISIC3";
const C = pres.SchemeColor;

pres.defineSlideMaster({ title: "COUVERTURE", background: { color: "FFFFFF" }, objects: [] });
pres.defineSlideMaster({ title: "CONTENU", background: { color: "FFFFFF" }, objects: [
  { placeholder: { options: { name: "tag", type: "body", x: 0.55, y: 0.18, w: 10, h: 0.3, fontSize: 12, bold: true, color: C.accent2, margin: 0, align: "left" }, text: "" } },
  { placeholder: { options: { name: "title", type: "title", x: 0.55, y: 0.48, w: 12.2, h: 0.65, fontSize: 28, bold: true, color: C.text2, margin: 0, align: "left", valign: "middle" }, text: "" } },
  { text: { text: "Groupe A4 · ISIC 3 · Systèmes Mobiles Avancés 4G/5G · ENSA El Jadida", options: { x: 0.55, y: 7.08, w: 8, h: 0.3, fontSize: 10, color: "7A828C", margin: 0 } } },
], slideNumber: { x: 12.3, y: 7.08, w: 0.7, h: 0.3, fontSize: 10, color: "7A828C", align: "right" } });
pres.defineSlideMaster({ title: "SOMBRE", background: { color: H.dk2 }, objects: [
  { placeholder: { options: { name: "title", type: "title", x: 0.9, y: 2.5, w: 11.5, h: 1.2, fontSize: 40, bold: true, color: C.background1, align: "center", valign: "middle" }, text: "" } },
] });

// ------------------------------------------------------------------ outils
const dim = f => { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
function image(s, nom, x, y, w, h, alt) {
  const f = path.join(ASSETS, nom), [pw, ph] = dim(f), k = Math.min(w / pw, h / ph);
  s.addImage({ path: f, x: x + (w - pw * k) / 2, y: y + (h - ph * k) / 2, w: pw * k, h: ph * k, altText: alt || nom });
}
function source(s, texte, url, x = 0.55, y = 6.68, w = 12.2) {
  const runs = [{ text: "Source : " + texte, options: {} }];
  if (url) runs.push({ text: "  " + url, options: { hyperlink: { url }, color: C.accent1 } });
  s.addText(runs, { isTextBox: true, x, y, w, h: 0.34, fontSize: 10, color: "5F6670", margin: 0, valign: "top" });
}
function texte(s, t, x, y, w, h, o = {}) { s.addText(t, { isTextBox: true, x, y, w, h, fontSize: 15, color: C.text1, margin: 0, valign: "top", ...o }); }
function puces(s, items, x, y, w, h, taille = 16) {
  s.addText(items.map((t, i) => {
    const [gras, reste] = Array.isArray(t) ? t : [null, t];
    const runs = [];
    if (gras) runs.push({ text: gras + " ", options: { bold: true, bullet: { indent: 16 } } });
    runs.push({ text: reste, options: { ...(gras ? {} : { bullet: { indent: 16 } }), breakLine: i < items.length - 1 } });
    return runs;
  }).flat(), { isTextBox: true, x, y, w, h, fontSize: taille, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 9 });
}
function carte(s, x, y, w, h, titre, corps, couleur = C.accent1, taille = 13) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: C.background2 }, line: { color: C.background2 } });
  s.addText(titre, { isTextBox: true, x: x + 0.18, y: y + 0.12, w: w - 0.36, h: 0.42, fontSize: 16, bold: true, color: couleur, margin: 0, valign: "middle" });
  if (corps) s.addText(Array.isArray(corps) ? corps.map((t, i) => ({ text: t, options: { bullet: { indent: 12 }, breakLine: i < corps.length - 1 } })) : corps,
    { isTextBox: true, x: x + 0.18, y: y + 0.62, w: w - 0.36, h: h - 0.72, fontSize: taille, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 4 });
}
function boite(s, x, y, w, h, t, couleur = C.accent1, taille = 13, plein = false) {
  s.addText(t, { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08, x, y, w, h, fontSize: taille, bold: true, align: "center", valign: "middle", margin: 2,
    color: plein ? C.background1 : C.text1, fill: { color: plein ? couleur : C.background1 }, line: { color: couleur, width: 1.75 } });
}
function fleche(s, x1, y1, x2, y2, couleur = C.text2, o = {}) {
  s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipH: x2 < x1, flipV: y2 < y1, line: { color: couleur, width: 1.75, endArrowType: "triangle", ...o } });
}
function tableau(s, lignes, x, y, w, colW, taille = 12, hLigne = 0.34) {
  const rows = lignes.map((l, i) => l.map(c => {
    const o = typeof c === "object" ? c : { text: String(c) };
    return { text: o.text, options: i === 0 ? { bold: true, color: C.background1, fill: { color: C.text2 } } : { fill: { color: i % 2 ? C.background1 : C.background2 }, ...(o.options || {}) } };
  }));
  s.addTable(rows, { x, y, w, colW, fontSize: taille, color: C.text1, border: { pt: 0.5, color: "D5DBE3" }, rowH: hLigne, valign: "middle", margin: 0.05 });
}
function stat(s, x, y, w, valeur, libelle, couleur = C.accent1) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 1.2, rectRadius: 0.08, fill: { color: C.background2 }, line: { color: C.background2 } });
  s.addText(valeur, { isTextBox: true, x, y: y + 0.08, w, h: 0.62, fontSize: 28, bold: true, color: couleur, align: "center", margin: 0 });
  s.addText(libelle, { isTextBox: true, x: x + 0.08, y: y + 0.7, w: w - 0.16, h: 0.44, fontSize: 11, color: "4A5361", align: "center", margin: 0, valign: "top" });
}
const AXES = () => ({ catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
  catAxisLabelColor: "444444", valAxisLabelColor: "444444", valGridLine: { color: "E3E7ED", size: 0.5 }, catGridLine: { style: "none" },
  titleFontFace: "+mn-lt", titleFontSize: 14, titleColor: "1A1A1A", showTitle: true, legendFontFace: "+mn-lt", legendFontSize: 11,
  showValAxisTitle: true, valAxisTitleFontSize: 11, valAxisTitleColor: "444444", valAxisTitleFontFace: "+mn-lt" });
const COULEURS = [H.accent1, H.accent2, H.accent3, H.accent4], BANDES = ["86B6EF", H.accent1, "104281"];
function barres(s, x, y, w, h, titre, categories, series, unite, o = {}) {
  s.addChart(pres.charts.BAR, series.map(([name, values]) => ({ name, labels: categories, values })), { x, y, w, h, ...AXES(), title: titre,
    chartColors: o.couleurs || COULEURS.slice(0, series.length), barDir: "col", valAxisMinVal: 0, showLegend: series.length > 1, legendPos: "b",
    showValue: o.valeurs !== false, dataLabelFontSize: 10, dataLabelFontFace: "+mn-lt", dataLabelPosition: o.empile ? "ctr" : "outEnd",
    dataLabelFormatCode: o.format || "0", valAxisTitle: unite, barGrouping: o.empile ? "stacked" : "clustered", altText: titre, ...(o.extra || {}) });
}
function courbes(s, x, y, w, h, titre, categories, series, unite, xTitre, o = {}) {
  s.addChart(pres.charts.LINE, series.map(([name, values]) => ({ name, labels: categories, values })), { x, y, w, h, ...AXES(), title: titre,
    chartColors: o.couleurs || COULEURS.slice(0, series.length), showLegend: true, legendPos: "b", lineSize: 2.25, lineDataSymbol: o.points === false ? "none" : "circle", lineDataSymbolSize: 6,
    valAxisTitle: unite, showCatAxisTitle: true, catAxisTitle: xTitre, catAxisTitleFontSize: 11, catAxisTitleColor: "444444", catAxisTitleFontFace: "+mn-lt", altText: titre, ...(o.extra || {}) });
}
let section = "";
function diapo(titre, notes) {
  const s = pres.addSlide({ masterName: "CONTENU", sectionTitle: section });
  s.addText(section.toUpperCase(), { placeholder: "tag" });
  s.addText(titre, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}
const nouvelle = t => { section = t; pres.addSection({ title: t }); };
const fr = (v, d = 0) => Number(v).toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d }).replace(/ /g, " ");

// ------------------------------------------------------------------ données
const s1 = (prb, m) => D.s1.synthese.find(x => x.prb === prb && x.mesure === m);
const s2 = (p, mode, w = 250, q = 75) => D.s2.configs.find(c => c.profile === p && c.mode === mode && c.width === w && c.quality === q);
const s3 = (t, bw, n) => D.s3.synthese.find(x => x.trafic === t && x.bw_mhz === bw && x.n_ue === n);
const PRB = [25, 50, 100], MHZ = ["5 MHz", "10 MHz", "20 MHz"], UES = [1, 2, 4, 8, 16, 32, 64, 128];
const PROFILS = [["normal", "Normal"], ["latence", "Latence"], ["pertes", "Pertes"], ["debit", "Débit 2 Mb/s"]];
const ENVOIS = [["Gabarit", "template", 250], ["Image 250 px", "image", 250], ["Image 480 px", "image", 480], ["Image 640 px", "image", 640]];
const m = D.bio.metriques;
const URL = {
  etsi: "https://etsi.org/deliver/etsi_TS/133400_133499/133401/18.01.00_60/ts_133401v180100p.pdf",
  shaik: "https://arxiv.org/pdf/1510.07563",
  open5gs: "https://open5gs.org/open5gs/docs/guide/01-quickstart/",
  nsdesign: "https://www.nsnam.org/docs/models/html/lte-design.html",
  zmq: "https://docs.srsran.com/projects/4g/en/latest/app_notes/source/zeromq/source/index.html",
  handover: "https://docs.srsran.com/projects/4g/en/latest/app_notes/source/handover/source/index.html",
  netem: "https://man7.org/linux/man-pages/man8/tc-netem.8.html",
  lfw: "https://people.cs.umass.edu/~elm/papers/Huang_eccv2008-lfw.pdf",
  nist: "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63B-4.pdf",
  nagar: "https://d.lib.msu.edu/etd/1967",
  loi: "https://adala.justice.gov.ma/api/uploads/2024/04/30/Protection%20des%20personnes%20physiques-1714464099884.pdf",
  fiche: "https://www.cndp.ma/wp-content/uploads/2025/06/fiche_CNDP_BIO_RT_fr.pdf",
  d194: "https://www.cndp.ma/images/deliberations/deliberation-n-D-194-2019-30-08-2019.pdf",
  d97: "https://www.cndp.ma/wp-content/uploads/2023/01/CNDP_Deliberation-n-D-97-2020_26-03-2020.pdf",
};

// ================================================================== COUVERTURE
pres.addSection({ title: "Ouverture" });
{
  const s = pres.addSlide({ masterName: "COUVERTURE", sectionTitle: "Ouverture" });
  const serif = "Times New Roman", bleu = "1F2A8C";
  image(s, "bande_haut.png", 0.25, 0.1, 12.8, 1.15, "bandeau");
  s.addImage({ path: path.join(ASSETS, "logo_ensa.png"), x: 0.3, y: 0.12, w: 1.55, h: 1.01, altText: "Logo ENSA El Jadida" });
  s.addImage({ path: path.join(ASSETS, "logo_ensaj.png"), x: 11.15, y: 0.1, w: 1.25, h: 1.12, altText: "Logo ENSAJ TRI" });
  texte(s, "Ecole Nationale des Sciences Appliquées d’El Jadida\nDépartement Télécommunications, Réseaux et Informatique\nMini-projet – Groupe A4\nAnnée universitaire : 2026-2027", 3.2, 0.2, 7, 1.0, { fontSize: 13, color: bleu, align: "center", fontFace: serif });
  texte(s, "Mini-Projet", 1.5, 1.45, 10.3, 0.45, { fontSize: 24, bold: true, align: "center", fontFace: serif });
  texte(s, [{ text: "en " }, { text: "Ingénierie des Systèmes d’Information et de Communications", options: { bold: true } }], 1.5, 1.93, 10.3, 0.35, { fontSize: 17, align: "center", fontFace: serif });
  texte(s, [{ text: "Module : " }, { text: "Systèmes Mobiles Avancés 4G/5G", options: { bold: true } }], 1.5, 2.32, 10.3, 0.35, { fontSize: 17, align: "center", fontFace: serif, color: bleu });
  s.addImage({ path: path.join(ASSETS, "arc.png"), x: 0.95, y: 2.75, w: 2.95, h: 1.39, altText: "décoration" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 1.82, y: 3.3, w: 9.0, h: 2.05, rectRadius: 0.35, fill: { color: "FFFFFF", transparency: 100 }, line: { color: "27427F", width: 1 } });
  texte(s, "Réseaux Mobiles Privés LTE/4G : Analyse Biométrique\nAuthentification à deux facteurs : SIM + visage", 2.05, 3.55, 8.55, 1.5, { fontSize: 26, bold: true, align: "center", valign: "middle", fontFace: serif });
  image(s, "bande_bas.png", 0, 5.75, 13.33, 1.75, "bandeau");
  texte(s, [{ text: "Réalisé par " }, { text: ":", options: { bold: true, breakLine: true } },
    { text: "Khadija ABDOUNE", options: { bold: true, color: bleu, breakLine: true } },
    { text: "Laila AIT ALI", options: { bold: true, color: bleu, breakLine: true } },
    { text: "Aya SADOQ", options: { bold: true, color: bleu } }], 0.25, 5.65, 4.5, 1.6, { fontSize: 19, italic: true, fontFace: serif });
  texte(s, [{ text: "Sous l’encadrement du :", options: { breakLine: true } }, { text: "Pr. Haidine", options: { bold: true, color: bleu } }], 8.4, 6.05, 4.6, 0.9, { fontSize: 19, italic: true, align: "right", fontFace: serif });
}

// ================================================================== PLAN
{
  const s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Ouverture" });
  s.addText("SOMMAIRE", { placeholder: "tag" }); s.addText("Plan de la présentation", { placeholder: "title" });
  const plan = ["Introduction", "Contexte et fondements des réseaux mobiles privés", "Réseaux mobiles privés LTE/4G", "Sécurité des réseaux LTE", "Fondamentaux de la biométrie",
    "Intégration de la biométrie dans un réseau privé LTE", "Outils et technologies", "Simulation et expérimentation", "Cadre juridique et étude de cas (Maroc)", "Conclusion"];
  plan.forEach((t, i) => { const x = i < 5 ? 0.55 : 6.8, y = 1.55 + (i % 5) * 1.0;
    boite(s, x, y, 0.75, 0.75, String(i + 1), C.accent1, 20, true);
    texte(s, t, x + 0.95, y, 5.0, 0.75, { fontSize: 17, valign: "middle" }); });
}

// ================================================================== 1. INTRODUCTION
nouvelle("1 · Introduction");
{
  const s = diapo("Contrôler un accès avec deux preuves", "Le réseau prouve la possession de la SIM, le visage vérifie la personne.");
  texte(s, "Une carte SIM prouve qu’un terminal détient une clé secrète. Elle ne prouve pas que la personne qui le tient est l’abonné.", 0.55, 1.4, 12.2, 0.7, { fontSize: 18 });
  const e = [["Abonné + terminal", "IMSI et clé K dans l’USIM", C.text2], ["Facteur 1 : réseau", "EPS-AKA entre UE, MME et HSS", C.accent2], ["Facteur 2 : visage", "gabarit comparé par le serveur", C.accent1], ["Décision", "accès autorisé ou refusé", C.accent6]];
  e.forEach(([t, d, c], i) => { const x = 0.55 + i * 3.15; boite(s, x, 2.5, 2.65, 1.0, t, c, 16, true);
    texte(s, d, x, 3.65, 2.65, 0.7, { align: "center", fontSize: 14 }); if (i < 3) fleche(s, x + 2.68, 3.0, x + 3.12, 3.0); });
  carte(s, 0.55, 4.7, 3.9, 1.8, "Quoi ?", "Un réseau mobile privé 4G virtualisé qui contrôle l’accès par SIM puis biométrie faciale.");
  carte(s, 4.7, 4.7, 3.9, 1.8, "Comment ?", "Open5GS, srsRAN (ZeroMQ), reconnaissance faciale en Python, simulation NS-3.", C.accent3);
  carte(s, 8.85, 4.7, 3.9, 1.8, "Pourquoi mesurer ?", "Délai, débit, pertes et précision biométrique décident si la solution est utilisable.", C.accent2);
}

// ================================================================== 2. CONTEXTE
nouvelle("2 · Contexte et fondements");
{
  const s = diapo("Contexte mondial des communications mobiles");
  const g = [["2G", "années 1990", "Voix numérique et SMS ; apparition de la carte SIM", C.text2], ["3G", "années 2000", "Données mobiles ; authentification mutuelle (UMTS AKA)", C.accent3],
    ["4G LTE", "3GPP Release 8", "Réseau tout-IP : cœur EPC, accès OFDMA", C.accent1], ["5G", "3GPP Release 15", "Très haut débit, faible latence, objets massifs, découpage en tranches", C.accent2]];
  s.addShape(pres.shapes.LINE, { x: 1.0, y: 2.45, w: 11.3, h: 0, line: { color: "B8C2CF", width: 3 } });
  g.forEach(([n, d, t, c], i) => { const x = 0.55 + i * 3.1; boite(s, x + 0.55, 1.95, 1.8, 1.0, n, c, 22, true);
    texte(s, d, x, 3.1, 2.9, 0.35, { align: "center", fontSize: 13, bold: true }); texte(s, t, x + 0.1, 3.5, 2.7, 1.1, { align: "center", fontSize: 14 }); });
  carte(s, 0.55, 4.85, 12.2, 1.65, "L’essor des réseaux privés", "Les technologies cellulaires ne sont plus réservées aux opérateurs : une entreprise, un campus ou un site industriel peut exploiter son propre réseau, avec ses cartes SIM, sa couverture, ses règles de sécurité et de qualité de service.", C.accent1, 15);
  source(s, "synthèse du groupe ; évolutions normalisées par le 3GPP.", "https://www.3gpp.org/specifications-technologies/releases");
}
{
  const s = diapo("Problématique scientifique");
  carte(s, 0.55, 1.5, 12.2, 1.35, "Question centrale", "Comment ajouter une vérification biométrique à l’authentification SIM d’un réseau LTE privé, sans dégrader le délai ni la fiabilité, et dans le respect de la vie privée ?", C.accent2, 17);
  const q = [["Q1 · Réseau", "Quels débit, latence, gigue et pertes offre la chaîne LTE selon la largeur de bande ?"], ["Q2 · Méthode", "Faut-il envoyer l’image ou le gabarit ? Quel effet de la qualité JPEG et de la résolution ?"],
    ["Q3 · Conditions", "Que deviennent les délais avec de la latence, des pertes ou un débit réduit ?"], ["Q4 · Charge", "Comment le système évolue-t-il de 1 à 128 terminaux simulés ?"]];
  q.forEach(([t, d], i) => carte(s, 0.55 + (i % 2) * 6.2, 3.15 + Math.floor(i / 2) * 1.75, 6.0, 1.55, t, d, C.accent1, 15));
}
{
  const s = diapo("Objectifs du projet");
  const o = [["Modéliser", "un réseau mobile privé LTE/4G : cœur, eNodeB virtuel, utilisateurs virtuels"], ["Développer", "une application d’authentification combinant SIM et reconnaissance faciale"], ["Évaluer", "la précision biométrique : FAR, FRR, EER"],
    ["Comparer", "l’envoi de l’image complète et celui du gabarit biométrique"], ["Étudier", "l’influence des conditions réseau sur le délai et la fiabilité"], ["Passer à l’échelle", "de quelques utilisateurs à un scénario simulé multi-utilisateurs"], ["Analyser", "les résultats et identifier les limites"]];
  o.forEach(([v, t], i) => { const y = 1.4 + i * 0.75; boite(s, 0.55, y, 2.4, 0.6, v, C.accent1, 15, true); texte(s, t, 3.2, y, 9.5, 0.6, { fontSize: 17, valign: "middle" }); });
}
{
  const s = diapo("Méthodologie en cinq phases");
  const p = [["1 · Préparation", ["Ubuntu 22.04", "Open5GS, srsRAN", "NS-3, Python"]], ["2 · Construction", ["Réseau LTE virtuel", "Serveur SIM + visage", "Application"]],
    ["3 · Expérimentation", ["LFW", "Image / gabarit", "Profils tc-netem"]], ["4 · Multi-utilisateurs", ["NS-3 LENA", "1 à 128 UE", "5, 10, 20 MHz"]], ["5 · Analyse", ["Fichiers CSV", "IC à 95 %", "Figures, limites"]]];
  p.forEach(([t, l], i) => { const x = 0.55 + i * 2.5; carte(s, x, 2.0, 2.2, 2.7, "", l, C.accent1, 14);
    boite(s, x, 1.55, 2.2, 0.9, t, i % 2 ? C.accent2 : C.accent1, 14, true); if (i < 4) fleche(s, x + 2.22, 2.0, x + 2.48, 2.0); });
  carte(s, 0.55, 5.1, 12.2, 1.35, "Principe de rigueur", "Les mesures de la chaîne LTE (1 UE) et les résultats NS-3 (simulation) sont présentés séparément. Chaque figure provient d’une campagne identifiée, avec ses paramètres.", C.accent3, 15);
}

// ================================================================== 3. RESEAUX PRIVES
nouvelle("3 · Réseaux mobiles privés LTE/4G");
{
  const s = diapo("Architecture LTE : UE, eNodeB et EPC");
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 4.35, y: 1.35, w: 6.35, h: 4.9, rectRadius: 0.12, fill: { color: C.background2 }, line: { color: C.background2 } });
  texte(s, "EPC (cœur de réseau)", 4.5, 5.85, 3, 0.3, { bold: true, fontSize: 13 });
  boite(s, 0.55, 4.3, 1.35, 0.8, "UE\n+ USIM", C.accent1); boite(s, 2.7, 4.3, 1.35, 0.8, "eNodeB", C.accent5);
  boite(s, 4.7, 2.9, 1.5, 0.75, "MME", C.text2); boite(s, 4.7, 1.55, 1.5, 0.75, "HSS", C.text2);
  boite(s, 6.9, 4.3, 1.5, 0.8, "SGW", C.accent2); boite(s, 8.9, 4.3, 1.5, 0.8, "PGW", C.accent2); boite(s, 8.9, 2.9, 1.5, 0.75, "PCRF", C.text2);
  boite(s, 11.25, 4.3, 1.5, 0.8, "Réseau\nde données", C.accent6);
  const lien = (x1, y1, x2, y2, nom, tx, ty, c) => { s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), flipV: (y2 - y1) * (x2 - x1) < 0, line: { color: c, width: 2.5 } }); texte(s, nom, tx, ty, 0.9, 0.25, { fontSize: 11, bold: true, color: c, align: "center" }); };
  lien(1.9, 4.7, 2.7, 4.7, "LTE-Uu", 1.85, 4.4, C.text1); lien(3.4, 4.3, 4.7, 3.3, "S1-MME", 3.2, 3.5, C.accent2); lien(4.05, 4.7, 6.9, 4.7, "S1-U", 5.0, 4.4, C.accent1);
  lien(5.45, 2.3, 5.45, 2.9, "S6a", 5.5, 2.45, C.accent2); lien(6.2, 3.3, 7.65, 4.3, "S11", 6.9, 3.5, C.accent2); lien(8.4, 4.7, 8.9, 4.7, "S5", 8.2, 5.15, C.accent1);
  lien(9.65, 3.65, 9.65, 4.3, "Gx", 9.7, 3.85, C.accent2); lien(10.4, 4.7, 11.25, 4.7, "SGi", 10.4, 4.4, C.accent1);
  texte(s, [{ text: "Orange : plan de contrôle   ", options: { color: C.accent2, bold: true } }, { text: "Bleu : plan usager", options: { color: C.accent1, bold: true } }], 0.55, 5.5, 3.7, 0.6, { fontSize: 13 });
  texte(s, "L’eNodeB gère la radio ; la MME la signalisation ; le HSS les abonnés ; SGW et PGW acheminent les données ; le PCRF fixe la qualité de service.", 0.55, 1.45, 3.6, 1.8, { fontSize: 14 });
  source(s, "schéma du groupe d’après l’architecture EPS 3GPP et la configuration du projet.", URL.etsi, 0.55, 6.5);
}
{
  const s = diapo("Le cœur de réseau avec Open5GS");
  image(s, "open5gs.png", 0.55, 1.3, 7.6, 5.25, "Architecture Open5GS 4G/5G");
  carte(s, 8.5, 1.45, 4.25, 4.9, "Ce que fournit Open5GS", ["Cœur 4G EPC et 5G dans un même logiciel libre", "Séparation contrôle / usager (CUPS) : SGW-C / SGW-U, SMF / UPF", "Abonnés dans une base MongoDB, gérés par une interface web", "Dans notre projet : version 2.8.0, partie 4G"], C.accent1, 15);
  source(s, "Open5GS, diagramme d’architecture (Quickstart).", URL.open5gs);
}
{
  const s = diapo("Topologie EPC et piles de protocoles");
  image(s, "epc.png", 0.55, 1.35, 6.0, 2.6, "Topologie LTE-EPC du module ns-3");
  image(s, "pile_usager.png", 6.75, 1.35, 6.0, 2.6, "Pile de protocoles plan usager");
  image(s, "pile_controle.png", 0.55, 4.1, 6.0, 2.45, "Pile de protocoles plan de contrôle");
  carte(s, 6.75, 4.15, 6.0, 2.35, "À retenir", ["Radio : PDCP, RLC, MAC, PHY", "Cœur : le paquet de l’UE voyage dans un tunnel GTP-U sur UDP/IP", "Signalisation : S1-AP sur SCTP, GTPv2-C entre passerelles"], C.accent1, 15);
  source(s, "documentation du module LTE de ns-3 (figures « EPC topology » et « protocol stack »).", URL.nsdesign);
}
{
  const s = diapo("Qu’est-ce qu’un réseau mobile privé ?");
  carte(s, 0.55, 1.5, 3.9, 4.6, "PLMN privé", ["Identifié par un couple MCC-MNC diffusé par la cellule", "001-01 : valeurs de test, utilisées dans notre projet", "MCC 999 : réservé par l’UIT aux réseaux privés internes", "SIM propres à l’organisation"], C.accent1, 15);
  carte(s, 4.7, 1.5, 3.9, 4.6, "CBRS (États-Unis)", ["Bande partagée 3550–3700 MHz (bande LTE 48, TDD)", "Trois niveaux : utilisateurs historiques, licences prioritaires (PAL), accès général (GAA)", "Un système central (SAS) attribue les fréquences"], C.accent2, 15);
  carte(s, 8.85, 1.5, 3.9, 4.6, "Bandes dédiées", ["Certains pays réservent des fréquences aux réseaux locaux ou industriels", "L’usage d’une bande réelle exige l’autorisation du régulateur national", "Notre projet : bande 7 simulée, sans émission radio (ZeroMQ)"], C.accent3, 15);
  source(s, "synthèse du groupe (3GPP, UIT-T E.212, réglementation CBRS de la FCC).");
}
{
  const s = diapo("Cas d’usage et comparaison avec le Wi-Fi");
  tableau(s, [["Critère", "LTE privé", "Wi-Fi d’entreprise"], ["Identité et authentification", "USIM, EPS-AKA avec authentification mutuelle", "Mot de passe partagé ou 802.1X (WPA2/WPA3)"], ["Spectre", "Sous licence ou partagé et coordonné", "Sans licence, partagé avec les voisins"], ["Accès au canal", "Planifié par l’eNodeB (OFDMA / SC-FDMA)", "Écoute avant émission (CSMA/CA) ; OFDMA depuis Wi-Fi 6"], ["Mobilité", "Transfert intercellulaire natif", "Itinérance entre points d’accès, dépend du matériel"], ["Qualité de service", "Porteurs et classes QCI", "Priorités WMM"], ["Coût et mise en œuvre", "Plus élevés, cœur de réseau à exploiter", "Plus simples et moins chers"]], 0.55, 1.4, 12.2, [2.9, 4.65, 4.65], 14, 0.46);
  ["Industrie et automatisation", "Ports, aéroports, logistique", "Campus et hôpitaux", "Sites sensibles à accès contrôlé"].forEach((t, i) => boite(s, 0.55 + i * 3.1, 5.2, 2.9, 0.95, t, i === 3 ? C.accent2 : C.accent1, 14, i === 3));
  source(s, "comparaison qualitative établie par le groupe.");
}

// ================================================================== 4. SECURITE
nouvelle("4 · Sécurité des réseaux LTE");
{
  const s = diapo("Modèle de sécurité 3GPP : la hiérarchie des clés");
  image(s, "etsi_cles.png", 0.55, 1.35, 6.5, 5.2, "Hiérarchie des clés E-UTRAN");
  carte(s, 7.4, 1.5, 5.35, 4.9, "Lecture de la figure", ["K : clé permanente, uniquement dans l’USIM et le centre d’authentification", "CK, IK : calculées à partir de K", "K_ASME : clé de la session entre UE et MME", "K_NASenc, K_NASint : protègent la signalisation NAS", "K_eNB : donne les clés de chiffrement et d’intégrité sur la radio", "La clé K ne circule jamais sur le réseau"], C.accent1, 15);
  source(s, "3GPP / ETSI TS 133 401 V18.1.0, figure 6.2-1.", URL.etsi);
}
{
  const s = diapo("Authentification EPS-AKA et chiffrement");
  image(s, "etsi_aka.png", 0.55, 1.35, 6.2, 2.5, "Procédure EPS AKA réussie");
  puces(s, [["1.", "Le MME demande au HSS un vecteur : RAND, AUTN, XRES, K_ASME"], ["2.", "Le MME envoie RAND et AUTN à l’UE"], ["3.", "L’USIM vérifie AUTN : le réseau est authentifié"], ["4.", "L’UE renvoie RES ; le MME compare RES et XRES"], ["5.", "Les clés de protection sont activées (Security Mode Command)"]], 0.55, 4.05, 6.3, 2.5, 15);
  tableau(s, [["Algorithme", "Chiffrement", "Intégrité"], ["Nul", "EEA0", "EIA0 (usage limité)"], ["SNOW 3G", "128-EEA1", "128-EIA1"], ["AES", "128-EEA2", "128-EIA2"], ["ZUC", "128-EEA3", "128-EIA3"]], 7.2, 1.45, 5.55, [1.85, 1.85, 1.85], 14, 0.45);
  carte(s, 7.2, 4.0, 5.55, 2.45, "Observé dans notre configuration", "La MME place EIA2 en tête pour l’intégrité, mais EEA0 (aucun chiffrement) en tête pour le chiffrement. L’algorithme réellement négocié n’a pas été relevé : à corriger en plaçant EEA2 en premier.", C.accent5, 14);
  source(s, "3GPP / ETSI TS 133 401, figure 6.1.1-1 ; fichier mme.yaml du projet.", URL.etsi);
}
{
  const s = diapo("Menaces et vulnérabilités");
  image(s, "shaik_dos.png", 0.55, 1.4, 6.3, 3.0, "Attaque par déni de service avec un faux eNodeB");
  texte(s, "Un faux eNodeB envoie un rejet non protégé : le terminal perd l’accès au service.", 0.55, 4.55, 6.3, 0.6, { fontSize: 14, italic: true });
  carte(s, 7.2, 1.45, 5.55, 4.9, "Familles de menaces", ["Fuites de localisation à partir de la signalisation (pagination, rapports radio)", "Déni de service : rétrogradation vers 2G/3G ou refus de tous les services", "Collecte de l’IMSI par une fausse station de base lorsqu’il circule en clair", "Perte, vol ou prêt du terminal et de la SIM", "Cœur de réseau et base d’abonnés mal protégés"], C.accent5, 15);
  texte(s, "Les attaques de l’article ont été démontrées avec srsLTE et des radios logicielles (USRP).", 0.55, 5.35, 6.3, 0.7, { fontSize: 14 });
  source(s, "Shaik et al., NDSS 2016, figure 8.", URL.shaik);
}
{
  const s = diapo("Limites de l’authentification par SIM seule");
  boite(s, 0.9, 1.7, 3.2, 1.2, "La SIM prouve", C.accent6, 20, true); texte(s, "la possession d’une clé secrète par le terminal", 0.9, 3.05, 3.2, 0.8, { align: "center" });
  boite(s, 5.1, 1.7, 3.2, 1.2, "Elle ne prouve pas", C.accent5, 20, true); texte(s, "l’identité de la personne qui utilise le terminal", 5.1, 3.05, 3.2, 0.8, { align: "center" });
  boite(s, 9.3, 1.7, 3.2, 1.2, "Réponse proposée", C.accent1, 20, true); texte(s, "un second facteur lié à la personne : le visage", 9.3, 3.05, 3.2, 0.8, { align: "center" });
  fleche(s, 4.15, 2.3, 5.05, 2.3); fleche(s, 8.35, 2.3, 9.25, 2.3);
  tableau(s, [["Situation", "SIM seule", "SIM + visage"], ["Terminal volé et déverrouillé", "accès obtenu", "refusé si le visage diffère"], ["SIM prêtée à un collègue", "accès obtenu", "refusé"], ["Carte avec une mauvaise clé", "refusé", "refusé"], ["Photo de l’abonné présentée à la caméra", "—", "peut passer sans détection du vivant"]], 0.9, 4.2, 11.6, [4.6, 3.0, 4.0], 14, 0.44);
}

// ================================================================== 5. BIOMETRIE
nouvelle("5 · Fondamentaux de la biométrie");
{
  const s = diapo("Identification, vérification et modalités");
  carte(s, 0.55, 1.5, 6.0, 2.2, "Vérification (1:1)", "« Es-tu bien la personne annoncée ? » La mesure est comparée au seul gabarit de l’identité déclarée. C’est notre cas : l’IMSI désigne le gabarit.", C.accent6, 15);
  carte(s, 6.75, 1.5, 6.0, 2.2, "Identification (1:N)", "« Qui es-tu ? » La mesure est comparée à toute une base. Plus coûteuse, plus intrusive, et le risque d’erreur augmente avec la taille de la base.", C.accent2, 15);
  tableau(s, [["Modalité", "Type", "Atout", "Point faible"], ["Visage", "physiologique", "capture simple par caméra, sans contact", "sensible à l’éclairage ; imitable par photo"], ["Empreinte digitale", "physiologique", "précise et répandue", "contact, traces laissées"], ["Iris", "physiologique", "très discriminant", "capteur spécifique"], ["Voix", "comportementale", "à distance", "bruit, imitation par synthèse"], ["Démarche, frappe clavier", "comportementale", "vérification continue", "variabilité élevée"]], 0.55, 3.95, 12.2, [2.7, 2.1, 3.7, 3.7], 13, 0.4);
  source(s, "Jain, Ross, Prabhakar, « An Introduction to Biometric Recognition », IEEE TCSVT, 2004.", "https://doi.org/10.1109/TCSVT.2003.818349", 0.55, 6.62);
}
{
  const s = diapo("Architecture d’un système biométrique");
  const b = [["Capteur", "caméra"], ["Détection", "localiser le visage"], ["Extraction", "128 nombres (dlib)"], ["Comparaison", "distance euclidienne"], ["Décision", `accepté si < ${fr(D.seuil, 1)}`]];
  b.forEach(([t, d], i) => { const x = 0.55 + i * 2.5; boite(s, x, 2.0, 2.15, 1.0, t, C.accent1, 16, true); texte(s, d, x, 3.15, 2.15, 0.5, { align: "center", fontSize: 14 }); if (i < 4) fleche(s, x + 2.18, 2.5, x + 2.47, 2.5); });
  boite(s, 8.05, 4.3, 2.15, 0.95, "Base de gabarits", C.accent2, 14); fleche(s, 9.12, 4.3, 9.12, 3.7, C.accent2);
  boite(s, 5.55, 4.3, 2.15, 0.95, "Enrôlement", C.accent3, 14); fleche(s, 7.72, 4.77, 8.02, 4.77, C.accent3); fleche(s, 6.62, 3.65, 6.62, 4.27, C.accent3);
  carte(s, 0.55, 5.45, 12.2, 1.05, "Deux phases : l’enrôlement crée le gabarit de référence ; la vérification compare une nouvelle mesure à ce gabarit.", "", C.text2);
  source(s, "schéma du groupe d’après Jain et al., 2004.", "https://doi.org/10.1109/TCSVT.2003.818349");
}
{
  const s = diapo("Métriques de performance : FAR, FRR, EER");
  carte(s, 0.55, 1.45, 4.3, 1.35, "FAR (fausses acceptations)", "imposteurs acceptés ÷ tentatives d’imposteurs", C.accent2, 15);
  carte(s, 0.55, 2.95, 4.3, 1.35, "FRR (faux rejets)", "légitimes refusés ÷ tentatives légitimes", C.accent1, 15);
  carte(s, 0.55, 4.45, 4.3, 2.0, "EER (taux d’égale erreur)", `Point où FAR = FRR. Sur LFW : ${fr(m.EER_pct, 2)} % au seuil ${fr(m.seuil_EER, 3)}.\nBaisser le seuil renforce la sécurité mais refuse plus de personnes légitimes.`, C.accent3, 14);
  const idx = D.bio.seuils.map((v, i) => i).filter(i => D.bio.seuils[i] >= 0.45 && D.bio.seuils[i] <= 0.75 && i % 4 === 0);
  courbes(s, 5.1, 1.35, 7.65, 5.2, "FAR et FRR selon le seuil (LFW, nos mesures)", idx.map(i => fr(D.bio.seuils[i], 2)),
    [["FAR (%)", idx.map(i => +D.bio.far[i].toFixed(2))], ["FRR (%)", idx.map(i => +D.bio.frr[i].toFixed(2))]], "%", "seuil de distance", { couleurs: [H.accent2, H.accent1] });
  source(s, `évaluation du groupe sur ${m.paires} paires LFW (images 250 × 250) ; définitions : ISO/IEC 19795-1.`, "https://www.iso.org/standard/73515.html");
}
{
  const s = diapo("Attaques et protection des gabarits");
  tableau(s, [["Point d’attaque", "Exemple", "Protection"], ["Capteur", "photo, vidéo, masque", "détection d’attaque de présentation (ISO/IEC 30107)"], ["Transmission", "interception, rejeu", "chiffrement de bout en bout, défi aléatoire"], ["Base de gabarits", "vol ou modification", "chiffrement, support détenu par la personne"], ["Comparaison / décision", "logiciel modifié", "intégrité du code, journalisation"], ["Terminal (mode gabarit)", "faux gabarit envoyé", "environnement de confiance sur le terminal"]], 0.55, 1.4, 12.2, [3.0, 3.6, 5.6], 14, 0.45);
  [["Non-inversibilité", "ne pas pouvoir reconstruire le visage à partir du gabarit protégé"], ["Révocabilité", "pouvoir annuler un gabarit compromis et en créer un autre"], ["Non-corrélation", "ne pas pouvoir relier les gabarits d’une personne entre systèmes"]].forEach(([t, d], i) => carte(s, 0.55 + i * 4.15, 4.4, 3.9, 1.7, t, d, C.accent1, 14));
  texte(s, "NIST SP 800-63B-4 : détection d’attaque de présentation obligatoire pour le visage ; absente de notre prototype.", 0.55, 6.25, 12.2, 0.3, { fontSize: 13, bold: true, color: C.accent5 });
  source(s, "Nagar, « Biometric Template Security », thèse, MSU, 2012 ; NIST SP 800-63B-4, §3.2.3.", URL.nagar);
}

// ================================================================== 6. INTEGRATION
nouvelle("6 · Intégration biométrie et LTE privé");
{
  const s = diapo("Authentification à deux facteurs : le déroulement");
  const X = [1.35, 4.0, 6.65, 9.3, 11.95], noms = ["UE / USIM", "eNodeB", "MME", "HSS", "Serveur"];
  noms.forEach((n, i) => { boite(s, X[i] - 0.75, 1.35, 1.5, 0.45, n, C.text2, 13); s.addShape(pres.shapes.LINE, { x: X[i], y: 1.82, w: 0, h: 4.75, line: { color: "C8D2DE", width: 1 } }); });
  [[0, 2, "Attach Request (IMSI)", C.accent2], [2, 3, "demande de vecteur (S6a)", C.accent2], [3, 2, "RAND, AUTN, XRES", C.accent2], [2, 0, "Authentication Request", C.accent2], [0, 2, "Authentication Response (RES)", C.accent2],
    [2, 0, "Attach Accept : adresse IP", C.accent2], [0, 4, "GET /challenge/{IMSI}", C.accent1], [4, 0, "défi applicatif RAND", C.accent1], [0, 4, "HMAC-SHA256(K, RAND) + image ou gabarit", C.accent1], [4, 0, "décision : SIM valide ET distance < 0,6", C.accent6]]
    .forEach(([a, b, t, c], i) => { const y = 2.2 + i * 0.45; fleche(s, X[a], y, X[b], y, c); texte(s, t, Math.min(X[a], X[b]), y - 0.26, Math.abs(X[b] - X[a]), 0.25, { fontSize: 12, align: "center" }); });
  source(s, "schéma du groupe d’après 3GPP TS 33.401 et le serveur d’authentification du projet. Messages simplifiés.", URL.etsi);
}
{
  const s = diapo("Image ou gabarit : compression et chiffrement");
  barres(s, 0.55, 1.35, 6.4, 4.1, "Octets envoyés par authentification (mesurés)", ["Gabarit", "120 px", "250 px q30", "250 px q75", "250 px q95", "480 px", "640 px"],
    [["octets", [s2("normal", "template").octets, s2("normal", "image", 120).octets, s2("normal", "image", 250, 30).octets, s2("normal", "image").octets, s2("normal", "image", 250, 95).octets, s2("normal", "image", 480).octets, s2("normal", "image", 640).octets]]], "octets", { format: "#,##0" });
  tableau(s, [["", "Image", "Gabarit"], ["Calcul du visage", "serveur", "terminal"], ["Volume", "4 à 38 Ko", "512 octets"], ["Confiance au terminal", "faible", "forte"], ["Si intercepté", "visage visible", "donnée biométrique sensible"]], 7.2, 1.45, 5.55, [2.05, 1.55, 1.95], 13, 0.45);
  carte(s, 7.2, 4.0, 5.55, 2.45, "Chiffrement", "La protection PDCP ne couvre que la radio. Pour protéger les données jusqu’au serveur, il faut TLS (HTTPS). Notre prototype utilise HTTP : c’est une limite.", C.accent5, 14);
  texte(s, "128 nombres réels sur 32 bits = 512 octets. La compression JPEG réduit le volume ; au-delà d’un certain point, elle dégrade la reconnaissance.", 0.55, 5.65, 6.4, 0.8, { fontSize: 14 });
  source(s, `mesures du groupe, campagne ${D.s2.campagne}.`);
}
{
  const s = diapo("Dimensionnement : bande passante, latence et QoS");
  const ul = s1(50, "debit_ul").moyenne, rtt = s1(50, "rtt_ms").mediane, im = s2("normal", "image"), air = im.octets + Math.ceil(im.octets / 1360) * 42;
  carte(s, 0.55, 1.4, 6.1, 3.1, "Exemple : image 250 px à 10 MHz", "", C.accent1);
  texte(s, `Segments TCP : ⌈${fr(im.octets)} / 1360⌉ = ${Math.ceil(im.octets / 1360)}\nAvec en-têtes : ${fr(air)} octets\nÉmission : ${fr(air)} × 8 / ${fr(ul, 2)} Mb/s = ${fr(air * 8 / ul / 1000, 1)} ms\nRTT médian mesuré : ${fr(rtt, 1)} ms\nCapacité radio : ≈ ${fr(ul * 1e6 / (air * 8))} authentifications/s\nCapacité serveur : 1000 / ${fr(im.serveur, 1)} ms ≈ ${fr(1000 / im.serveur)} /s`, 0.75, 2.05, 5.8, 2.35, { fontSize: 15 });
  barres(s, 6.9, 1.35, 5.85, 3.2, "Authentifications par seconde (calcul)", ["Radio 10 MHz", "Serveur (1 fil)"], [["auth./s", [Math.round(ul * 1e6 / (air * 8)), Math.round(1000 / im.serveur)]]], "auth./s");
  tableau(s, [["QCI", "Type", "Priorité", "Budget de délai", "Exemple"], ["1", "GBR", "2", "100 ms", "voix"], ["5", "non-GBR", "1", "100 ms", "signalisation IMS"], ["9 (notre cas)", "non-GBR", "9", "300 ms", "données par défaut"]], 0.55, 4.75, 12.2, [2.2, 2.2, 1.6, 2.4, 3.8], 13, 0.38);
  texte(s, "Conclusion : pour l’envoi d’images, le serveur sature bien avant la radio.", 0.55, 6.3, 12.2, 0.3, { bold: true, fontSize: 14, color: C.accent2 });
  source(s, "calculs du groupe à partir des mesures ; classes QCI : 3GPP TS 23.203.", "https://www.3gpp.org/DynaReport/23203.htm");
}
{
  const s = diapo("Scénarios de test et paramètres réseau");
  tableau(s, [["Scénario", "Ce qu’on fait varier", "Ce qu’on mesure", "Outil"], ["1 · Validation", "25, 50, 100 PRB (5, 10, 20 MHz)", "attachement, IP, RTT, gigue, pertes, débit ; FAR, FRR, EER", "Open5GS, srsRAN, ping, iperf3, LFW"], ["2 · Image / gabarit", "qualité 30, 50, 75, 95 ; largeur 120, 250, 480, 640 px ; 4 profils réseau", "délai, volume, décision", "tc netem, client et serveur Python"], ["3 · Charge", "1 à 128 UE ; 5, 10, 20 MHz ; 3 tailles", "délai, gigue, débit, pertes, succès", "NS-3.43 LENA"]], 0.55, 1.4, 12.2, [2.2, 3.9, 3.6, 2.5], 14, 0.75);
  tableau(s, [["Profil (par sens)", "Délai", "Gigue", "Pertes", "Débit"], ["Normal", "—", "—", "—", "—"], ["Latence", "100 ms", "20 ms", "—", "—"], ["Pertes", "10 ms", "2 ms", "5 %", "—"], ["Débit limité", "—", "—", "—", "2 Mb/s"]], 0.55, 4.6, 8.2, [2.6, 1.4, 1.4, 1.4, 1.4], 13, 0.37);
  carte(s, 9.0, 4.6, 3.75, 1.85, "Répétitions", "100 pings et 5 mesures de débit ; 30 essais par configuration ; 5 répétitions NS-3.", C.accent3, 14);
}

// ================================================================== 7. OUTILS
nouvelle("7 · Outils et technologies");
{
  const s = diapo("Analyse biométrique : Python, OpenCV et LFW");
  image(s, "lfw_exemples.png", 0.55, 1.4, 7.4, 3.0, "Exemples d’images LFW, FRGC et BioID");
  texte(s, "Figure d’origine : première ligne LFW, deuxième FRGC, troisième BioID.", 0.55, 4.5, 7.4, 0.35, { fontSize: 12, italic: true });
  carte(s, 8.25, 1.45, 4.5, 3.35, "Labeled Faces in the Wild", ["13 233 images de 5 749 personnes", "Photos prises en conditions non contrôlées", "Protocole : 6 000 paires en 10 groupes", "Moitié même personne, moitié différentes"], C.accent1, 15);
  tableau(s, [["Outil", "Rôle", "Version"], ["Python", "scripts et serveur", "3.10"], ["OpenCV", "lecture, redimensionnement, JPEG", "4.10.0"], ["dlib / face_recognition", "détection et gabarit 128-D", "dlib 20.0.1"], ["scikit-learn", "données LFW, courbes ROC", "1.7.2"]], 0.55, 4.95, 12.2, [3.4, 5.8, 3.0], 13, 0.31);
  source(s, "Huang et al., « Labeled Faces in the Wild », 2007/2008, figure 1.", URL.lfw);
}
{
  const s = diapo("Émulation réseau et radio virtuelle");
  carte(s, 0.55, 1.45, 5.4, 3.0, "tc netem (Linux)", ["Ajoute délai, gigue, pertes et limite de débit sur une interface", "Appliqué sur tun_srsue (montant) et ogstun (descendant)", "Reproductible et sans matériel"], C.accent2, 15);
  boite(s, 0.55, 4.75, 5.4, 1.5, "tc qdisc add dev ogstun root netem\ndelay 100ms 20ms", C.text2, 15, true);
  image(s, "srs_grc.png", 6.25, 1.35, 6.5, 3.0, "Liaison ZeroMQ entre eNB et UE");
  carte(s, 6.25, 4.55, 6.5, 1.9, "ZeroMQ : la radio sans antenne", "srsENB et srsUE échangent les échantillons radio en bande de base par des sockets TCP. La pile LTE est réelle ; le canal radio physique ne l’est pas.", C.accent1, 14);
  source(s, "srsRAN Project, « ZeroMQ Virtual Radios » ; page de manuel tc-netem(8).", URL.zmq);
}
{
  const s = diapo("Simulation LTE : srsRAN, Open5GS et NS-3");
  image(s, "srs_s1.png", 0.55, 1.35, 12.2, 2.2, "srsUE, courtier GRC, eNodeB et cœur Open5GS");
  tableau(s, [["Composant", "Rôle dans le projet", "Version", "Nature"], ["Open5GS", "MME, HSS, SGW, PGW (SMF/UPF), PCRF", "2.8.0", "logiciel réel"], ["srsRAN 4G", "eNodeB (srsENB) et terminal (srsUE)", "ZeroMQ", "pile réelle, radio virtuelle"], ["NS-3 (LENA)", "montée en charge jusqu’à 128 UE", "3.43", "simulation"], ["NetAnim / PyViz", "visualisation des simulations", "3.109 / intégré", "illustration"], ["iperf3, ping", "débit et latence", "3.9", "mesure"]], 0.55, 3.75, 12.2, [2.6, 5.0, 2.0, 2.6], 13, 0.45);
  source(s, "srsRAN Project, « Intra-eNB & S1 Handover » (architecture avec Open5GS) ; versions relevées sur la machine du projet.", URL.handover);
}

// ================================================================== 8. SIMULATION
nouvelle("8 · Simulation et expérimentation");
{
  const s = diapo("Objectif et environnement de simulation");
  texte(s, "Objectif : valider la chaîne de bout en bout, puis mesurer le coût réseau de la biométrie.", 0.55, 1.32, 12.2, 0.35, { fontSize: 15, bold: true });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.55, y: 1.85, w: 7.4, h: 4.6, rectRadius: 0.1, fill: { color: C.background2 }, line: { color: C.background2 } });
  texte(s, "Machine virtuelle Ubuntu 22.04 (VMware)", 0.75, 1.95, 6, 0.3, { bold: true, fontSize: 13 });
  boite(s, 0.85, 2.55, 2.5, 1.1, "Espace réseau « ue1 »\nsrsUE · tun_srsue", C.accent1, 13); boite(s, 5.0, 2.55, 2.6, 1.1, "srsENB", C.accent5, 15);
  fleche(s, 3.38, 3.1, 4.97, 3.1); texte(s, "ZeroMQ\n2000 / 2001", 3.35, 3.2, 1.65, 0.5, { fontSize: 11, align: "center" });
  boite(s, 5.0, 4.25, 2.6, 0.9, "Open5GS\nMME · HSS · SGW · PGW", C.accent2, 13); fleche(s, 6.3, 3.68, 6.3, 4.22); texte(s, "S1", 6.4, 3.8, 0.6, 0.25, { fontSize: 11 });
  boite(s, 0.85, 5.35, 2.9, 0.85, "Serveur d’authentification\n10.45.0.1:8000", C.accent6, 13); fleche(s, 4.97, 4.85, 3.78, 5.65); texte(s, "ogstun (SGi)", 4.55, 5.5, 1.5, 0.25, { fontSize: 11 });
  image(s, "webui.png", 8.2, 1.85, 4.55, 2.6, "Interface web Open5GS");
  carte(s, 8.2, 4.55, 4.55, 1.9, "Abonnés", "Provisionnés dans Open5GS (capture avec le premier abonné ; trois abonnés de test ajoutés ensuite). Un seul UE radio actif.", C.accent1, 13);
  source(s, "schéma et capture du groupe.");
}
{
  const s = diapo("Paramètres de simulation et indicateurs");
  tableau(s, [["Paramètre radio", "Valeur"], ["Duplexage / bande", "FDD, bande 7 (EARFCN 3350)"], ["Porteuses DL / UL", "2680 / 2560 MHz"], ["PLMN, TAC, PCI", "001-01, 7, 1"], ["Largeurs", "25, 50, 100 PRB"], ["Modulation montante", "jusqu’à 16QAM (64QAM désactivée)"], ["APN, MTU", "internet, 1400 octets"], ["NS-3", "Proportional Fair, Friis, SRS 160"]], 0.55, 1.4, 6.0, [2.4, 3.6], 14, 0.5);
  tableau(s, [["Indicateur", "Définition"], ["RTT", "temps d’un aller-retour (ping)"], ["Gigue", "écart moyen entre mesures successives"], ["Débit", "données reçues par seconde (iperf3, TCP)"], ["Pertes", "paquets non reçus ÷ envoyés"], ["Délai d’authentification", "du début du défi à la décision"], ["FAR, FRR, EER", "erreurs biométriques"], ["IC 95 %", "incertitude sur la moyenne"]], 6.75, 1.4, 6.0, [2.4, 3.6], 14, 0.5);
  source(s, "fichiers de configuration du projet (rr.conf, enb.conf, parametres.env).");
}
{
  const s = diapo("Scénario 1 : débit et latence du réseau LTE");
  barres(s, 0.55, 1.35, 6.9, 4.5, "Débit mesuré (iperf3)", MHZ, [["descendant", PRB.map(p => +s1(p, "debit_dl").moyenne.toFixed(1))], ["montant", PRB.map(p => +s1(p, "debit_ul").moyenne.toFixed(1))]], "Mb/s", { format: "0.0" });
  barres(s, 7.65, 1.35, 5.1, 4.5, "RTT moyen (100 pings)", MHZ, [["RTT", PRB.map(p => +s1(p, "rtt_ms").moyenne.toFixed(1))]], "ms", { format: "0.0" });
  texte(s, "La largeur de bande augmente le débit ; la latence reste proche de 31 ms. Attachement, adresse IP et 0 % de pertes au ping.", 0.55, 6.0, 12.2, 0.45, { fontSize: 15, bold: true });
  source(s, `mesures du groupe sur la chaîne Open5GS + srsRAN, campagne ${D.s1.campagne}.`);
}
{
  const s = diapo("Théorie et mesure : capacité et efficacité spectrale");
  const q = { debit_dl: 6, debit_ul: 4 }, brut = (n, k) => n * 168 * q[k] / 1000;
  barres(s, 0.55, 1.35, 6.2, 3.65, "Débit descendant", MHZ, [["borne brute", PRB.map(n => brut(n, "debit_dl"))], ["mesuré", PRB.map(n => +s1(n, "debit_dl").moyenne.toFixed(1))]], "Mb/s", { format: "0.0", couleurs: [H.accent3, H.accent1] });
  barres(s, 6.9, 1.35, 5.85, 3.65, "Débit montant", MHZ, [["borne brute", PRB.map(n => brut(n, "debit_ul"))], ["mesuré", PRB.map(n => +s1(n, "debit_ul").moyenne.toFixed(1))]], "Mb/s", { format: "0.0", couleurs: [H.accent3, H.accent1] });
  tableau(s, [["", "5 MHz", "10 MHz", "20 MHz"], ["Efficacité DL (bit/s/Hz)", ...PRB.map((n, i) => fr(s1(n, "debit_dl").moyenne / [5, 10, 20][i], 2))], ["Efficacité UL (bit/s/Hz)", ...PRB.map((n, i) => fr(s1(n, "debit_ul").moyenne / [5, 10, 20][i], 2))]], 0.55, 5.15, 7.3, [3.1, 1.4, 1.4, 1.4], 13, 0.38);
  texte(s, "Borne = PRB × 168 éléments de ressource × bits par symbole (6 en DL, 4 en UL) × 1000.\nÉcart : signaux de référence, contrôle, codage, TCP/IP. Le point DL à 20 MHz, plus bas, est probablement limité par la machine virtuelle (non vérifié).", 8.05, 5.1, 4.7, 1.5, { fontSize: 12 });
  source(s, `calcul du groupe et campagne ${D.s1.campagne}.`);
}
{
  const s = diapo("Scénario 1 : précision biométrique sur LFW");
  [[fr(m.EER_pct, 2) + " %", "EER"], [fr(m.FAR_pct, 2) + " %", "FAR au seuil 0,6"], [fr(m.FRR_pct, 2) + " %", "FRR au seuil 0,6"], [fr(m.echec_detection_pct, 2) + " %", "visages non détectés"]].forEach(([v, l], i) => stat(s, 0.55 + i * 3.1, 1.35, 2.9, v, l, [C.accent3, C.accent2, C.accent1, C.text2][i]));
  const idx = D.bio.legitimes.map((_, i) => i).filter(i => D.bio.bords[i] >= 0.15 && D.bio.bords[i] < 1.1);
  courbes(s, 0.55, 2.75, 8.4, 3.8, "Répartition des distances", idx.map(i => fr(D.bio.bords[i], 2)), [["même personne (%)", idx.map(i => +(100 * D.bio.legitimes[i] / D.bio.n_legitimes).toFixed(2))], ["personnes différentes (%)", idx.map(i => +(100 * D.bio.imposteurs[i] / D.bio.n_imposteurs).toFixed(2))]], "% des paires", "distance", { points: false, extra: { catAxisLabelFrequency: 4 } });
  const n = D.nist;
  carte(s, 9.2, 2.85, 3.55, 3.6, "Face à l’exigence NIST", `NIST demande un taux de fausses acceptations ≤ 1 sur 10 000.\n\nAu seuil 0,6 : ${fr(m.FAR_pct, 2)} %, exigence non atteinte.\n\nAu seuil ${fr(n["0.0001"].seuil, 3)} : aucune fausse acceptation sur ${n["0.0001"].n} paires, mais FRR de ${fr(n["0.0001"].frr)} %.`, C.accent5, 14);
  source(s, `évaluation du groupe (précision 10-fold ${fr(m.precision_10fold_pct, 2)} %) ; ${n["0.0001"].n} imposteurs ne suffisent pas à prouver 1/10 000. NIST SP 800-63B-4.`, URL.nist);
}
{
  const s = diapo("Scénario 2 : délai selon le profil réseau");
  barres(s, 0.55, 1.3, 12.2, 4.55, "Délai moyen d’authentification", PROFILS.map(p => p[1]), ENVOIS.map(([n, mode, w]) => [n, PROFILS.map(([p]) => Math.round(s2(p, mode, w).total))]), "ms");
  const t = s2("pertes", "template").total, i = s2("pertes", "image").total;
  texte(s, `Réseau normal : gabarit et image 250 px à égalité. Avec pertes (${fr(t)} contre ${fr(i)} ms) ou débit réduit, le gabarit résiste mieux. La latence pénalise les deux.`, 0.55, 6.0, 12.2, 0.5, { fontSize: 15, bold: true });
  source(s, `mesures du groupe, ${D.s2.essais} essais, campagne ${D.s2.campagne}.`);
}
{
  const s = diapo("Où passe le temps ? Décomposition et validation");
  const comp = k => ENVOIS.map(([, mode, w]) => { const c = s2("normal", mode, w); return Math.round([c.preparation, c.defi, c.requete - c.serveur, c.serveur][k]); });
  barres(s, 0.55, 1.3, 6.6, 5.2, "Décomposition du délai (profil normal)", ENVOIS.map(e => e[0]), [["terminal", comp(0)], ["défi", comp(1)], ["réseau", comp(2)], ["serveur", comp(3)]], "ms", { empile: true, extra: { dataLabelFormatCode: '[<5]"";0' } });
  const v = [["120 px", 120, 75], ["250 px", 250, 75], ["250 px q95", 250, 95], ["480 px", 480, 75], ["640 px", 640, 75]].map(([n, w, q]) => { const a = s2("normal", "image", w, q), b = s2("debit", "image", w, q); return [n, fr(a.octets), fr(a.octets * 8 / 2000), fr(b.total - a.total)]; });
  texte(s, "À 2 Mb/s : ajout = octets × 8 / débit", 7.35, 1.38, 5.4, 0.32, { bold: true, fontSize: 14 });
  tableau(s, [["Image", "Octets", "Calculé (ms)", "Mesuré (ms)"], ...v], 7.35, 1.85, 5.4, [1.65, 1.15, 1.3, 1.3], 13, 0.4);
  carte(s, 7.35, 4.45, 5.4, 2.05, "Lecture", "Pour les grandes images, le calcul sur le serveur domine. Avec la latence ajoutée (200 ms par aller-retour), une petite requête coûte environ deux allers-retours (+380 à +390 ms).", C.accent3, 14);
  source(s, `campagne ${D.s2.campagne} ; « calculé » ignore les en-têtes et le débit radio normal.`);
}
{
  const s = diapo("Effet de la résolution et de la compression");
  const g = D.bio.degradation;
  barres(s, 0.55, 1.3, 8.4, 5.2, "Refus d’une personne légitime (non-détections comprises)", g.map(d => d.condition.replace("largeur ", "").replace("JPEG ", "")), [["FRR système (%)", g.map(d => +d.FRR_systeme_pct.toFixed(1))]], "%", { format: "0.0" });
  carte(s, 9.15, 1.45, 3.6, 2.35, "Résolution", "À 60 px, le visage n’est presque plus détecté. À partir d’environ 180 px, le gain devient négligeable.", C.accent5, 14);
  carte(s, 9.15, 4.0, 3.6, 2.4, "Compression JPEG", "La qualité 10 multiplie les refus. Entre 30 et 95, ils restent proches de 3 à 4 %.", C.accent1, 14);
  source(s, "évaluation du groupe sur 1 000 paires LFW (images 250 × 250), seuil 0,6.");
}
{
  const s = diapo("Scénario 3 : montée en charge avec NS-3");
  courbes(s, 0.55, 1.3, 7.4, 4.7, "Délai moyen, image 640 px", UES.map(String), [5, 10, 20].map(b => [b + " MHz", UES.map(n => Math.round(s3("image_640", b, n).delai_ms))]), "ms", "UE simultanés", { couleurs: BANDES });
  const cell = (b, n) => { const v = s3("image_640", b, n), ok = v.succes_pct >= 99; return { text: `${fr(v.delai_ms)} ms ${ok ? "✓" : "✗"}`, options: ok ? {} : { color: C.accent5, bold: true } }; };
  tableau(s, [["UE", "5 MHz", "10 MHz", "20 MHz"], ...[16, 32, 64, 128].map(n => [String(n), cell(5, n), cell(10, n), cell(20, n)])], 8.15, 1.45, 4.6, [0.7, 1.3, 1.3, 1.3], 13, 0.45);
  carte(s, 8.15, 3.95, 4.6, 2.05, "Saturation", "✓ / ✗ : succès sous 1 s. À 5 MHz, la limite est dépassée à 64 UE ; à 10 MHz à 128 UE. Aucune perte de paquets : la congestion se voit sur le délai.", C.accent2, 14);
  texte(s, "Simulation en UDP montant seulement : ni AKA, ni TCP, ni calcul du visage.", 0.55, 6.15, 12.2, 0.35, { fontSize: 14, italic: true });
  source(s, `simulations du groupe (${D.s3.simulations} exécutions), campagne ${D.s3.campagne}.`);
}
{
  const s = diapo("Gabarit contre image sous charge (NS-3)");
  courbes(s, 0.55, 1.3, 6.1, 4.6, "Délai à 5 MHz", UES.map(String), [["gabarit", UES.map(n => Math.round(s3("template", 5, n).delai_ms))], ["image 250 px", UES.map(n => Math.round(s3("image", 5, n).delai_ms))], ["image 640 px", UES.map(n => Math.round(s3("image_640", 5, n).delai_ms))]], "ms", "UE simultanés");
  const agr = (b, n) => +(n * s3("image_640", b, n).taille_octets * 8 / s3("image_640", b, n).delai_ms / 1000).toFixed(1);
  courbes(s, 6.85, 1.3, 5.9, 4.6, "Débit agrégé effectif, image 640 px", UES.map(String), [5, 10, 20].map(b => [b + " MHz", UES.map(n => agr(b, n))]), "Mb/s", "UE simultanés", { couleurs: BANDES });
  texte(s, `Le gabarit reste à ${fr(s3("template", 5, 128).delai_ms)} ms avec 128 UE. Le débit plafonne vers ${fr(agr(5, 128))}, ${fr(agr(10, 128))} et ${fr(agr(20, 128))} Mb/s. NS-3 est plus optimiste que la chaîne réelle : comparer les tendances.`, 0.55, 6.05, 12.2, 0.55, { fontSize: 14, bold: true });
  source(s, `campagne ${D.s3.campagne} ; débit agrégé ≈ N × octets × 8 / délai moyen.`);
}
{
  const s = diapo("Démonstration : qui obtient l’accès ?");
  const dm = c => D.demo.find(x => x.cas === c), dist = c => dm(c).distance === null ? "—" : fr(dm(c).distance, 3);
  tableau(s, [["Cas", "SIM", "Visage", "Verdict mesuré", "Distance", "Qui refuse"], ["Abonné légitime", "valide", "le sien", { text: "AUTORISÉ", options: { color: C.accent6, bold: true } }, dist("autorise"), "—"], ["Imposteur", "valide", "autre", { text: "REFUSÉ", options: { color: C.accent5, bold: true } }, dist("imposteur"), "serveur (visage)"], ["Clé SIM fausse", "invalide", "—", { text: "REFUSÉ", options: { color: C.accent5, bold: true } }, "—", "réseau (échec AKA)"], ["IMSI inconnu", "inconnue", "—", { text: "REFUSÉ", options: { color: C.accent5, bold: true } }, "—", "réseau (Attach Reject)"]], 0.55, 1.4, 12.2, [2.6, 1.4, 1.4, 2.4, 1.4, 3.0], 14, 0.45);
  image(s, "netanim_cas.png", 0.55, 3.85, 6.6, 2.7, "Illustration NetAnim des quatre cas");
  carte(s, 7.35, 3.9, 5.4, 2.6, "4 cas conformes sur 4", `Joués sur la chaîne Open5GS + srsRAN + serveur.\n\nL’animation NetAnim ILLUSTRE ces verdicts : NS-3 ne réalise aucune authentification.`, C.accent6, 15);
  source(s, `essai ${dm("autorise").campagne} ; capture NetAnim du groupe.`);
}
{
  const s = diapo("L’interface du projet et la visualisation");
  image(s, "ui_accueil.png", 0.55, 1.3, 6.1, 4.8, "Tableau de bord de l’interface");
  image(s, "pyviz.png", 6.85, 1.3, 5.9, 3.7, "Réseau simulé dans PyViz");
  carte(s, 6.85, 5.1, 5.9, 1.35, "Démonstration en direct", "IMSI, vérification SIM sur le réseau, caméra, décision, mesures et calculs.", C.accent1, 14);
  texte(s, "Interface web développée pour le projet", 0.55, 6.15, 6.1, 0.35, { align: "center", fontSize: 13, italic: true });
  source(s, "captures du groupe. Dans PyViz, les liaisons radio en pointillés sont dessinées à titre illustratif.");
}
{
  const s = diapo("Analyse des résultats et limites de l’étude");
  carte(s, 0.55, 1.4, 6.0, 5.1, "Ce que l’étude montre", ["La chaîne SIM + visage fonctionne de bout en bout", "La bande augmente le débit, pas la latence", "Le gabarit économise le réseau et résiste mieux aux pertes et au débit réduit", "Pour l’image, le serveur est le premier goulot d’étranglement", "Sous forte charge, image et bande étroite font dépasser 1 s", "Le seuil 0,6 privilégie le confort au détriment de la sécurité"], C.accent6, 15);
  carte(s, 6.75, 1.4, 6.0, 5.1, "Limites", ["Un seul UE radio ; pas de canal radio réel (ZeroMQ)", "Authentifications de plusieurs membres sur la chaîne réelle : non réalisées", "Scénario 2 : une seule paire de photos ; ses 100 % d’acceptation ne sont pas un taux biométrique", "Pas de détection du vivant", "HTTP sans TLS ; EEA0 prioritaire", "NS-3 : ni AKA, ni TCP, ni calcul du visage", "Machine virtuelle : délais dépendants du processeur"], C.accent5, 15);
}

// ================================================================== 9. JURIDIQUE
nouvelle("9 · Cadre juridique (Maroc)");
{
  const s = diapo("Loi 09-08 et rôle de la CNDP");
  image(s, "loi.png", 0.55, 1.35, 3.4, 5.2, "Loi 09-08, page de titre");
  tableau(s, [["Référence", "Ce qu’elle prévoit"], ["Article 1", "l’image d’une personne identifiable est une donnée à caractère personnel"], ["Article 3", "finalités déterminées ; données non excessives ; durée de conservation limitée"], ["Article 4", "consentement indubitable de la personne (sauf exceptions prévues)"], ["Articles 12 et 21", "autorisation préalable pour les traitements sensibles listés par la loi"], ["Fiche CNDP", "les données biométriques sont soumises à la loi 09-08 ; un dispositif biométrique exige une autorisation"]], 4.2, 1.45, 8.55, [2.1, 6.45], 14, 0.6);
  carte(s, 4.2, 5.2, 8.55, 1.3, "CNDP", "Commission Nationale de contrôle de la protection des Données à caractère Personnel : déclarations, autorisations et contrôle.", C.accent1, 13);
  source(s, "Dahir n° 1-09-15 du 18/02/2009 portant loi 09-08 ; fiche CNDP « Le contrôle d’accès par biométrie ».", URL.loi);
}
{
  const s = diapo("Reconnaissance faciale : moratoire et usage");
  image(s, "cndp_194.png", 0.55, 1.35, 3.0, 4.3, "Délibération D-194-2019");
  image(s, "cndp_fiche.png", 3.75, 1.35, 3.2, 4.3, "Fiche CNDP contrôle d’accès par biométrie");
  [["30/08/2019", "D-194-2019 : moratoire de 7 mois à compter du 2 septembre 2019"], ["26/03/2020", "D-97-2020 : prolongation jusqu’au 31 décembre 2020 ; expérimentation au cas par cas"], ["30/12/2020", "D-195-EUS/2020 : définition de l’usage des technologies de reconnaissance faciale"]].forEach(([d, t], i) => { boite(s, 7.2, 1.4 + i * 0.95, 1.55, 0.75, d, C.accent2, 13, true); texte(s, t, 8.9, 1.4 + i * 0.95, 3.85, 0.8, { fontSize: 13, valign: "middle" }); });
  carte(s, 7.2, 4.35, 5.55, 2.1, "Conditions pour un contrôle d’accès (fiche CNDP)", ["Local ou site sensible, alternatives insuffisantes", "Gabarit plutôt que donnée brute", "Support détenu par la personne ; base centrale par exception", "Demande d’autorisation à la CNDP"], C.accent1, 13);
  texte(s, "Le texte en vigueur à la date du déploiement doit être vérifié auprès de la CNDP.", 0.55, 5.85, 6.4, 0.6, { fontSize: 13, italic: true });
  source(s, "CNDP : délibérations D-194-2019 et D-97-2020, fiche « contrôle d’accès par biométrie » (liens en références).", null, 0.55, 6.62);
}
{
  const s = diapo("Étude de cas : notre prototype face aux exigences");
  const o = { text: "Respecté", options: { color: C.accent6, bold: true } }, p = { text: "Partiel", options: { color: C.accent2, bold: true } }, n = { text: "Non", options: { color: C.accent5, bold: true } };
  tableau(s, [["Exigence", "Dans notre prototype", "Bilan", "Action proposée"], ["Information préalable", "écran d’information avant la saisie", p, "ajouter organisme, contact, n° d’autorisation"], ["Consentement", "case à cocher obligatoire", o, "conserver une preuve datée"], ["Finalité et proportionnalité", "contrôle d’accès, vérification 1:1 par IMSI", p, "justifier l’insuffisance des alternatives"], ["Donnée brute non conservée", "photo présentée non enregistrée ; photos de test conservées", p, "supprimer les photos après enrôlement"], ["Support détenu par la personne", "gabarit dans un fichier sur le serveur", n, "gabarit sur carte ou USIM"], ["Autorisation CNDP", "prototype académique", n, "obligatoire avant tout usage réel"], ["Sécurité et suppression", "ni TLS ni procédure de retrait", n, "chiffrement, effacement au retrait des droits"]], 0.55, 1.4, 12.2, [2.9, 4.0, 1.1, 4.2], 13, 0.55);
  texte(s, "Un prototype techniquement fonctionnel n’est pas pour autant un traitement autorisé.", 0.55, 6.15, 12.2, 0.35, { fontSize: 15, bold: true });
  source(s, "analyse du groupe d’après la loi 09-08 et la fiche CNDP.", URL.fiche);
}
{
  const s = diapo("Perspectives d’évolution");
  [["5G privée", ["Identifiant d’abonné chiffré (SUCI) contre la collecte d’IMSI", "5G-AKA et tranches réseau dédiées", "Latence plus faible"], C.accent1], ["Biométrie continue", ["Vérifier pendant la session, pas seulement à l’entrée", "Équilibre à trouver avec la vie privée"], C.accent3], ["IA embarquée", ["Gabarit et détection du vivant sur le terminal", "Moins de données sur le réseau", "Environnement d’exécution de confiance"], C.accent2], ["Améliorer le prototype", ["TLS, EEA2 prioritaire", "Gabarits protégés et révocables", "Plusieurs UE réels et essais radio"], C.text2]].forEach(([t, l, c], i) => carte(s, 0.55 + i * 3.1, 1.5, 2.9, 4.8, t, l, c, 15));
  source(s, "propositions du groupe ; SUCI et 5G-AKA : 3GPP TS 33.501.", "https://www.3gpp.org/DynaReport/33501.htm");
}

// ================================================================== 10. CONCLUSION
nouvelle("10 · Conclusion");
{
  const s = diapo("Conclusion");
  [["Réseau", `LTE privé virtualisé fonctionnel : jusqu’à ${fr(s1(100, "debit_dl").moyenne, 1)} Mb/s en descente, RTT ≈ ${fr(s1(50, "rtt_ms").moyenne)} ms`, C.accent1],
    ["Authentification", `SIM (EPS-AKA) puis visage : 4 cas sur 4 conformes ; environ ${fr(s2("normal", "template").total)} ms par décision en réseau normal`, C.accent6],
    ["Biométrie", `EER ${fr(m.EER_pct, 2)} % sur LFW ; le seuil doit être choisi selon le niveau de sécurité voulu`, C.accent3],
    ["Choix de méthode", "le gabarit est préférable sur un réseau dégradé ou chargé, si le terminal est de confiance", C.accent2],
    ["Conformité", "un déploiement réel exige autorisation CNDP, protection des gabarits, chiffrement et détection du vivant", C.accent5]].forEach(([t, d, c], i) => { const y = 1.45 + i * 1.02; boite(s, 0.55, y, 2.8, 0.82, t, c, 16, true); texte(s, d, 3.6, y, 9.15, 0.82, { fontSize: 17, valign: "middle" }); });
}
const REFS = [
  ["3GPP / ETSI, TS 133 401 V18.1.0, Security architecture, 2024.", URL.etsi], ["Shaik et al., Practical Attacks Against Privacy and Availability in 4G/LTE, NDSS 2016.", URL.shaik],
  ["Piro, Baldo, Miozzo, An LTE module for the ns-3 network simulator, SIMUTools 2011.", "https://doi.org/10.4108/icst.simutools.2011.245571"], ["Baldo, The ns-3 LTE Module, ns-3 Training, CTTC, 2014.", "https://www.nsnam.org/tutorials/consortium14/ns-3-training-session-6.pdf"],
  ["ns-3, LTE module, documentation (design et utilisateur).", URL.nsdesign], ["srsRAN Project, srsRAN 4G with ZeroMQ Virtual Radios.", URL.zmq], ["srsRAN Project, Intra-eNB & S1 Handover.", URL.handover], ["Open5GS, Quickstart.", URL.open5gs], ["Linux man-pages, tc-netem(8).", URL.netem],
  ["Huang et al., Labeled Faces in the Wild, rapport 07-49, 2007.", URL.lfw], ["Jain, Ross, Prabhakar, An Introduction to Biometric Recognition, IEEE TCSVT, 2004.", "https://doi.org/10.1109/TCSVT.2003.818349"], ["Nagar, Biometric Template Security, thèse, Michigan State University, 2012.", URL.nagar],
  ["NIST, SP 800-63B-4, Digital Identity Guidelines, 2025.", URL.nist], ["ISO/IEC 19795-1:2021, Biometric performance testing and reporting.", "https://www.iso.org/standard/73515.html"], ["ISO/IEC 30107-3:2023, Biometric presentation attack detection.", "https://www.iso.org/standard/79520.html"],
  ["Royaume du Maroc, Dahir n° 1-09-15, loi n° 09-08, 2009.", URL.loi], ["CNDP, Le contrôle d’accès par biométrie, fiche pratique.", URL.fiche], ["CNDP, Délibération D-194-2019, moratoire sur la reconnaissance faciale.", URL.d194], ["CNDP, Délibération D-97-2020, prolongation du moratoire.", URL.d97]];
[[0, 10], [10, 19]].forEach(([a, b], k) => {
  const s = diapo(`Références (${k + 1}/2)`);
  s.addText(REFS.slice(a, b).map(([t, u], i, l) => [{ text: `[${a + i + 1}] ${t}`, options: { breakLine: true } }, { text: u, options: { hyperlink: { url: u }, color: C.accent1, fontSize: 10, breakLine: i < l.length - 1 } }]).flat(),
    { isTextBox: true, x: 0.55, y: 1.35, w: 12.2, h: 5.6, fontSize: 13, color: C.text1, margin: 0, valign: "top" });
});
{
  const s = pres.addSlide({ masterName: "SOMBRE", sectionTitle: section });
  s.addText("Merci pour votre attention", { placeholder: "title" });
  texte(s, "Questions et discussion", 0.9, 3.9, 11.5, 0.6, { fontSize: 22, align: "center", color: C.background1 });
  texte(s, "Khadija ABDOUNE · Laila AIT ALI · Aya SADOQ — Groupe A4 — Pr. Haidine", 0.9, 5.7, 11.5, 0.4, { fontSize: 15, align: "center", color: C.background1 });
}

(async () => { await pres.writeFile({ fileName: SORTIE }); await applyTheme(SORTIE, THEME); console.log("écrit :", SORTIE); })()
  .catch(e => { console.error(e.message || e); process.exit(1); });
