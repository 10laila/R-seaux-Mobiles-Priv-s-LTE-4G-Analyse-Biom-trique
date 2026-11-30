"use strict";
/* Schémas du réseau. Les adresses et paramètres viennent des fichiers de configuration. */
const PLAN = {c: "#d9620f", u: "#1766c2", r: "#4a5361"};   // contrôle, usager, radio

function fleche(s, x1, y1, x2, y2, couleur, a = {}) {
  s.append(el("line", {x1, y1, x2, y2, stroke: couleur, "stroke-width": 2, ...a}));
  const an = Math.atan2(y2 - y1, x2 - x1), p = d => `${x2 - 9 * Math.cos(an + d)},${y2 - 9 * Math.sin(an + d)}`;
  s.append(el("polygon", {points: `${x2},${y2} ${p(.45)} ${p(-.45)}`, fill: couleur}));
}
function boite(s, cx, cy, l, h, fond, bord, lignes, a = {}) {
  const g = el("g", a);
  g.append(el("rect", {x: cx - l / 2, y: cy - h / 2, width: l, height: h, rx: 9, fill: fond, stroke: bord, "stroke-width": 2}));
  lignes.forEach((t, i) => g.append(T(cx, cy - (lignes.length - 1) * 7.5 + i * 15 + 4, t,
    {"text-anchor": "middle", "font-weight": i ? 400 : 700, "font-size": i ? 10.5 : 13, fill: i ? "#4a5361" : "#191919"})));
  s.append(g); return g;
}

function infosNoeuds(d) {
  const a = d.configuration.adresses, r = d.configuration.radio, n = d.abonnes.length;
  return {
    UE: ["Terminal (srsUE)", [["Rôle", "Contient l'USIM (IMSI, K, OPc) ; fait la mesure radio, l'attachement et envoie la requête d'accès"], ["Réseau", "Namespace Linux ue1, interface tun_srsue"], ["Adresse IP", "Attribuée par le PGW dans 10.45.0.0/16"], ["Authentification USIM", r.algo_usim]]],
    eNB: ["eNodeB (srsENB)", [["Rôle", "Station de base : ordonnancement radio, RRC, relais vers l'EPC"], ["Identifiant eNB", r.enb_id], ["Cellule / PCI", `${r.cell_id} / ${r.pci}`], ["PLMN / TAC", `${r.mcc}-${r.mnc} / ${r.tac}`], ["S1-MME", a.enb_s1c], ["S1-U", a.enb_s1u], ["Radio", `ZeroMQ : tcp 2000 (descendant), 2001 (montant)`]]],
    MME: ["MME (open5gs-mmed)", [["Rôle", "Signalisation NAS : attachement, EPS-AKA, mobilité, création des porteurs"], ["Adresse S1AP / GTP-C", `${a.mme_s1ap} / ${a.mme_gtpc}`], ["Intégrité NAS (préférence)", d.configuration.securite.integrite.join(" > ")], ["Chiffrement NAS (préférence)", d.configuration.securite.chiffrement.join(" > ")]]],
    HSS: ["HSS (open5gs-hssd + MongoDB)", [["Rôle", "Base des abonnés ; calcule les vecteurs d'authentification (RAND, AUTN, XRES, K_ASME)"], ["Abonnés enregistrés", String(n)], ["Interface S6a (Diameter)", `${a.hss_s6a}:3868`]]],
    SGWC: ["SGW-C (open5gs-sgwcd)", [["Rôle", "Plan de contrôle de la passerelle de service"], ["GTP-C / PFCP", `${a.sgwc_gtpc} / ${a.sgwc_pfcp}`]]],
    SGWU: ["SGW-U (open5gs-sgwud)", [["Rôle", "Ancrage du plan usager ; relaie les tunnels GTP-U entre eNodeB et PGW"], ["GTP-U / PFCP", `${a.sgwu_gtpu} / ${a.sgwu_pfcp}`]]],
    PGWC: ["PGW-C (open5gs-smfd)", [["Rôle", "Attribue l'adresse IP, gère la session et l'APN internet"], ["GTP-C / PFCP", `${a.smf_gtpc} / ${a.smf_pfcp}`], ["MTU annoncée", d.configuration.mtu + " octets"]]],
    PGWU: ["PGW-U (open5gs-upfd)", [["Rôle", "Sortie vers le réseau de données (SGi), interface ogstun"], ["GTP-U / PFCP", `${a.upf_gtpu} / ${a.upf_pfcp}`], ["Passerelle SGi", a.passerelle]]],
    PCRF: ["PCRF (open5gs-pcrfd)", [["Rôle", "Règles de qualité de service et de facturation"], ["Interface Gx", `${a.pcrf_gx}:3868`]]],
    APP: ["Serveur d'authentification (FastAPI)", [["Rôle", "2e facteur : défi SIM applicatif (HMAC-SHA256) et comparaison du visage"], ["Adresse", `${a.passerelle}:8000`], ["Décision", `accepté si défi valide ET distance < ${d.seuil}`]]],
  };
}

function schArchitecture(d, {choisir, actifs = []} = {}) {
  const a = d.configuration.adresses, s = racine(1100, 500, "Architecture du réseau LTE privé (EPS)",
    "Orange : plan de contrôle · Bleu : plan usager · Adresses lues dans la configuration");
  s.append(el("rect", {x: 335, y: 55, width: 610, height: 400, rx: 16, fill: "#f3f6fa", stroke: "#c8d2de", "stroke-dasharray": "6 5"}));
  s.append(T(350, 446, "EPC : cœur de réseau Open5GS", {"font-weight": 700, fill: "#4a5361"}));
  s.append(el("rect", {x: 170, y: 335, width: 140, height: 115, rx: 12, fill: "#fff", stroke: "#c8d2de", "stroke-dasharray": "6 5"}));
  s.append(T(240, 440, "E-UTRAN", {"text-anchor": "middle", fill: "#4a5361", "font-weight": 700}));
  const lien = (x1, y1, x2, y2, plan, nom, detail, lx, ly) => {
    s.append(el("line", {x1, y1, x2, y2, stroke: PLAN[plan], "stroke-width": plan === "u" ? 4 : 2.2, "stroke-dasharray": plan === "r" ? "7 5" : null}));
    const mx = lx ?? (x1 + x2) / 2, my = ly ?? (y1 + y2) / 2, w = Math.max(nom.length * 8, detail.length * 5.8) + 8;
    s.append(el("rect", {x: mx - w / 2, y: my - 15, width: w, height: 29, rx: 5, fill: "#fff", opacity: .94}));
    s.append(T(mx, my - 3, nom, {"text-anchor": "middle", "font-weight": 700, "font-size": 12, fill: PLAN[plan]}));
    s.append(T(mx, my + 10, detail, {"text-anchor": "middle", "font-size": 10, fill: "#4a5361"}));
  };
  lien(115, 390, 190, 390, "r", "Uu", "ZMQ", 152, 358);
  lien(265, 358, 400, 262, "c", "S1-MME", "S1AP / SCTP 36412");
  lien(290, 390, 575, 390, "u", "S1-U", "GTP-U / UDP 2152", 450, 390);
  lien(420, 200, 420, 122, "c", "S6a", "Diameter 3868");
  lien(485, 230, 575, 230, "c", "S11", "GTP-C 2123", 530, 230);
  lien(705, 230, 795, 230, "c", "S5-C", "GTP-C 2123", 750, 230);
  lien(640, 261, 640, 359, "c", "Sxa", "PFCP 8805");
  lien(860, 261, 860, 359, "c", "Sxb", "PFCP 8805");
  lien(705, 390, 795, 390, "u", "S5-U", "GTP-U 2152", 750, 390);
  lien(860, 200, 860, 122, "c", "Gx", "Diameter 3868");
  lien(925, 390, 985, 390, "u", "SGi", "IP", 955, 358);
  const n = [["UE", 62, 390, 106, "#e3f0fd", "#1e88e5", ["UE", "srsUE", "10.45.x.x"]],
    ["eNB", 240, 390, 100, "#fde8e7", "#e53935", ["eNodeB", "srsENB", a.enb_s1u]],
    ["MME", 420, 230, 130, "#eceef1", "#6b7280", ["MME", a.mme_s1ap]],
    ["HSS", 420, 91, 130, "#eceef1", "#6b7280", ["HSS", "MongoDB", a.hss_s6a]],
    ["SGWC", 640, 230, 130, "#f4e8f8", "#8e24aa", ["SGW-C", a.sgwc_gtpc]],
    ["SGWU", 640, 390, 130, "#f4e8f8", "#8e24aa", ["SGW-U", a.sgwu_gtpu]],
    ["PGWC", 860, 230, 130, "#fff0df", "#e07b00", ["PGW-C (SMF)", a.smf_gtpc]],
    ["PGWU", 860, 390, 130, "#fff0df", "#e07b00", ["PGW-U (UPF)", a.upf_gtpu]],
    ["PCRF", 860, 91, 130, "#eceef1", "#6b7280", ["PCRF", a.pcrf_gx]],
    ["APP", 1038, 390, 106, "#e5f4e7", "#2e7d32", ["Serveur", "SIM+visage", ":8000"]]];
  for (const [id, x, y, l, fond, bord, lignes] of n) {
    const actif = actifs.includes(id);
    const g = boite(s, x, y, l, 62, actif ? "#fff3b0" : fond, bord, lignes,
      choisir ? {style: "cursor:pointer", onclick: () => choisir(id)} : {});
    if (choisir) bulle(g, "Cliquer pour voir les propriétés");
  }
  return s;
}

function schPile(plan) {
  const usager = plan === true;
  const s = racine(1100, 360, usager ? "Pile de protocoles : plan usager" : "Pile de protocoles : plan de contrôle",
    usager ? "Le paquet IP de l'UE traverse le cœur dans des tunnels GTP-U" : "La signalisation NAS va de l'UE à la MME sans être interprétée par l'eNodeB");
  const cols = usager ? [
    ["UE", 90, ["Application", "IP", "PDCP", "RLC", "MAC", "PHY"]], ["eNodeB (radio)", 290, [null, null, "PDCP", "RLC", "MAC", "PHY"]],
    ["eNodeB (S1-U)", 420, [null, null, "GTP-U", "UDP", "IP", "L2 / L1"]], ["SGW (S1-U)", 620, [null, null, "GTP-U", "UDP", "IP", "L2 / L1"]],
    ["SGW (S5-U)", 750, [null, null, "GTP-U", "UDP", "IP", "L2 / L1"]], ["PGW", 950, [null, "IP", "GTP-U", "UDP", "IP", "L2 / L1"]]]
    : [["UE", 140, ["NAS (EMM/ESM)", "RRC", "PDCP", "RLC", "MAC", "PHY"]], ["eNodeB (radio)", 390, [null, "RRC", "PDCP", "RLC", "MAC", "PHY"]],
    ["eNodeB (S1-MME)", 540, [null, null, "S1AP", "SCTP", "IP", "L2 / L1"]], ["MME", 830, ["NAS (EMM/ESM)", null, "S1AP", "SCTP", "IP", "L2 / L1"]]];
  const teintes = ["#e5f4e7", "#e3f0fd", "#fff0df", "#f4e8f8", "#eceef1", "#dfe4ea"];
  for (const [nom, x, couches] of cols) {
    s.append(T(x, 68, nom, {"text-anchor": "middle", "font-weight": 700}));
    couches.forEach((c, i) => { if (!c) return; boite(s, x, 98 + i * 40, 120, 34, teintes[i], "#8a919b", [c]); });
  }
  const relie = (i, a, b, texte) => { s.append(el("line", {x1: a + 60, x2: b - 60, y1: 98 + i * 40, y2: 98 + i * 40, stroke: usager ? PLAN.u : PLAN.c, "stroke-width": 2, "stroke-dasharray": "6 4"}));
    if (texte) s.append(T((a + b) / 2, 92 + i * 40, texte, {"text-anchor": "middle", "font-size": 11, fill: "#4a5361"})); };
  if (usager) { relie(1, 90, 950, "paquet IP de bout en bout (UE ↔ PGW)"); relie(5, 90, 290, "Uu"); relie(5, 420, 620, "S1-U"); relie(5, 750, 950, "S5-U"); }
  else { relie(0, 140, 830, "NAS de bout en bout (UE ↔ MME)"); relie(5, 140, 390, "Uu"); relie(5, 540, 830, "S1-MME"); }
  return s;
}

const ETAPES = [
  [0, 1, "Accès aléatoire (RACH) et connexion RRC"], [0, 2, "Attach Request (IMSI)"],
  [2, 3, "S6a : Authentication-Information-Request"], [3, 2, "S6a : RAND, AUTN, XRES, K_ASME"],
  [2, 0, "Authentication Request (RAND, AUTN)"], [0, 0, "USIM : vérifie AUTN puis calcule RES"],
  [0, 2, "Authentication Response (RES)"], [2, 2, "MME : RES = XRES ?"],
  [2, 0, "Security Mode Command / Complete"], [2, 3, "S6a : Update-Location (profil, APN)"],
  [2, 4, "S11 : Create Session Request"], [4, 2, "Create Session Response (adresse IP, TEID)"],
  [2, 0, "Attach Accept + porteur par défaut (IP)"], [0, 5, "HTTP : GET /challenge/{imsi}"],
  [5, 0, "RAND applicatif"], [0, 5, "POST : HMAC(K, RAND) + image ou gabarit"],
  [5, 5, "Visage : distance < seuil ?"], [5, 0, "Décision : accès autorisé ou refusé"]];

function schSequence({fait = ETAPES.length, courant = -1, echec = -1} = {}) {
  const s = racine(1100, 660, "Procédure complète : attachement LTE, EPS-AKA puis contrôle du visage",
    "Les messages UE ↔ MME passent par l'eNodeB");
  const X = [100, 270, 470, 660, 850, 1010], noms = ["UE / USIM", "eNodeB", "MME", "HSS", "SGW / PGW", "Serveur"];
  noms.forEach((n, i) => { boite(s, X[i], 68, 120, 30, "#eef3f9", "#8a919b", [n]);
    s.append(el("line", {x1: X[i], x2: X[i], y1: 84, y2: 648, stroke: "#c8d2de"})); });
  ETAPES.forEach(([de, vers, texte], i) => {
    const y = 108 + i * 30.5, radio = i < 13;
    const c = i === echec ? "#c62828" : i < fait ? (radio ? PLAN.c : PLAN.u) : "#b6bdc6";
    if (i === courant) s.append(el("rect", {x: 20, y: y - 20, width: 1060, height: 27, fill: "#fff3b0", rx: 5}));
    const libelle = `${i + 1}. ${texte}${i === echec ? "  ✘ ÉCHEC" : ""}`;
    const encre = {"font-size": 11.5, fill: i < fait || i === echec ? "#191919" : "#8a919b", "text-anchor": "middle"};
    if (de === vers) {
      const x = X[de]; boite(s, Math.min(Math.max(x, 150), 950), y - 5, 270, 22, "#fff", c, [""]);
      s.append(T(Math.min(Math.max(x, 150), 950), y - 1, libelle, encre));
    } else {
      fleche(s, X[de], y, X[vers], y, c);
      s.append(T((X[de] + X[vers]) / 2, y - 5, libelle, {...encre, stroke: "#fff", "stroke-width": 3, "paint-order": "stroke"}));
    }
  });
  return s;
}

function schCles() {
  const s = racine(1100, 380, "Hiérarchie des clés EPS (3GPP TS 33.401)", "La clé K ne quitte jamais l'USIM ni le HSS ; seules les clés dérivées circulent dans le réseau");
  const n = {K: [550, 80, "K", "USIM et HSS"], CK: [550, 140, "CK, IK", "USIM et HSS (Milenage)"], A: [550, 200, "K_ASME", "UE et MME"],
    NE: [200, 270, "K_NASenc", "chiffrement NAS"], NI: [390, 270, "K_NASint", "intégrité NAS"], B: [740, 270, "K_eNB", "UE et eNodeB"],
    RE: [580, 340, "K_RRCenc", "chiffrement RRC"], RI: [740, 340, "K_RRCint", "intégrité RRC"], UP: [900, 340, "K_UPenc", "chiffrement usager"]};
  for (const [a, b] of [["K", "CK"], ["CK", "A"], ["A", "NE"], ["A", "NI"], ["A", "B"], ["B", "RE"], ["B", "RI"], ["B", "UP"]])
    fleche(s, n[a][0], n[a][1] + 21, n[b][0], n[b][1] - 22, "#8a919b");
  for (const [x, y, t, st] of Object.values(n)) boite(s, x, y, 150, 40, "#eef3f9", "#2a78d6", [t, st]);
  return s;
}

function schTrame() {
  const s = racine(1100, 250, "Structure de la trame radio LTE (FDD, préfixe cyclique normal)", "1 trame = 10 ms = 10 sous-trames = 20 intervalles ; 1 sous-trame (TTI) = 14 symboles OFDM");
  for (let i = 0; i < 10; i++) boite(s, 80 + i * 104, 85, 98, 34, i === 3 ? "#bcd8f7" : "#eef3f9", "#2a78d6", [`SF ${i} (1 ms)`]);
  s.append(el("path", {d: "M343 102L80 140M441 102L1020 140", stroke: "#8a919b", fill: "none", "stroke-dasharray": "5 4"}));
  for (let j = 0; j < 2; j++) { s.append(T(80 + j * 470 + 235, 134, `Intervalle ${j} (0,5 ms)`, {"text-anchor": "middle", "font-weight": 700}));
    for (let k = 0; k < 7; k++) boite(s, 80 + j * 470 + 34 + k * 67, 165, 62, 36, "#fff", "#8a919b", [`s${k}`]); }
  s.append(T(550, 215, "Un bloc de ressources (PRB) = 12 sous-porteuses de 15 kHz = 180 kHz pendant 0,5 ms", {"text-anchor": "middle", "font-size": 13}));
  return s;
}

function schGrille(pci) {
  const s = racine(640, 400, `Grille de ressources : 1 paire de PRB, antenne unique, PCI ${pci}`, "168 éléments de ressource (12 sous-porteuses × 14 symboles)");
  let ref = 0, ctrl = 0;
  for (let l = 0; l < 14; l++) for (let k = 0; k < 12; k++) {
    const ls = l % 7, estRef = (ls === 0 || ls === 4) && k % 6 === ((ls === 0 ? 0 : 3) + pci) % 6;
    const estCtrl = !estRef && l < 2;
    ref += estRef; ctrl += estCtrl;
    s.append(bulle(el("rect", {x: 62 + l * 40 + (l > 6 ? 6 : 0), y: 62 + (11 - k) * 22, width: 38, height: 20, rx: 2,
      fill: estRef ? "#f47230" : estCtrl ? "#f2a600" : "#cfe2f8"}), `symbole ${l}, sous-porteuse ${k}\n${estRef ? "signal de référence (CRS)" : estCtrl ? "contrôle (PDCCH)" : "données (PDSCH)"}`));
  }
  for (let k = 0; k < 12; k += 1) s.append(T(54, 76 + (11 - k) * 22, k, {"text-anchor": "end", "font-size": 10}));
  for (let l = 0; l < 14; l++) s.append(T(81 + l * 40 + (l > 6 ? 6 : 0), 340, l % 7, {"text-anchor": "middle", "font-size": 10}));
  s.append(T(20, 195, "sous-porteuse", {transform: "rotate(-90 20 195)", "text-anchor": "middle", fill: "#5f6670"}));
  s.append(T(345, 356, "symbole OFDM (2 intervalles)", {"text-anchor": "middle", fill: "#5f6670"}));
  legende(s, [{nom: `Référence : ${ref}`, couleur: "#f47230"}, {nom: `Contrôle (ex. 2 symboles) : ${ctrl}`, couleur: "#f2a600"}, {nom: `Données : ${168 - ref - ctrl}`, couleur: "#cfe2f8"}], 384);
  return s;
}

function schSpectre(r) {
  const s = racine(1100, 250, `Occupation spectrale en bande ${r.bande} (FDD) : EARFCN ${r.earfcn_dl}`, "Largeur utile = nombre de PRB × 180 kHz ; le reste du canal sert de bande de garde");
  [[25, 5], [50, 10], [100, 20]].forEach(([prb, bw], i) => {
    const y = 66 + i * 52, w = bw * 30, u = prb * .18 * 30;
    s.append(T(20, y + 22, `${bw} MHz`, {"font-weight": 700}));
    s.append(el("rect", {x: 110, y, width: w, height: 34, fill: "#eef0f3", stroke: "#8a919b"}));
    s.append(el("rect", {x: 110 + (w - u) / 2, y, width: u, height: 34, fill: ORDRE[i]}));
    s.append(T(125 + w, y + 22, `${prb} PRB = ${nf(prb * .18, 1)} MHz utiles (${prb * 12} sous-porteuses)${prb === r.prb ? "  ← configuration par défaut" : ""}`));
  });
  s.append(T(20, 234, `Porteuse descendante : ${nf(r.f_dl_mhz, 1)} MHz · porteuse montante : ${nf(r.f_ul_mhz, 1)} MHz · écart duplex : ${nf(r.f_dl_mhz - r.f_ul_mhz, 0)} MHz`, {"font-size": 13}));
  return s;
}

/* proportion d'en-têtes dans un paquet envoyé par la radio */
function schEncapsulation(couches, titre, sousTitre) {
  const s = racine(1100, 170, titre, sousTitre), total = couches.reduce((a, c) => a + c[1], 0);
  const large = couches.map(c => Math.max(78, c[1] / total * 1060)), k = 1060 / large.reduce((a, b) => a + b, 0);
  let x = 20;
  couches.forEach(([nom, octets, couleur], i) => { const w = large[i] * k;
    boite(s, x + w / 2, 90, w - 3, 52, couleur, "#4a5361", [nom, `${octets} octets`]); x += w; });
  s.append(T(550, 145, `Total transmis : ${total} octets · efficacité = ${couches.at(-1)[1]} / ${total} = ${nf(100 * couches.at(-1)[1] / total, 1)} %  (largeurs non proportionnelles)`, {"text-anchor": "middle", "font-size": 13}));
  return s;
}
