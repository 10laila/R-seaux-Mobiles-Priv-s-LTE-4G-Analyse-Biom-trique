"use strict";
let D;
const moyenne = t => t.reduce((a, b) => a + b, 0) / t.length;
const s1 = (prb, mesure) => D.s1.synthese.find(x => x.prb === prb && x.mesure === mesure);
const s2 = (profile, mode, width = 250, quality = 75) => D.s2.configs.find(c => c.profile === profile && c.mode === mode && c.width === width && c.quality === quality);
const BW = {25: 5, 50: 10, 100: 20}, PRB = [25, 50, 100];
const PROFILS = [["normal", "Normal"], ["latence", "Latence"], ["pertes", "Pertes"], ["debit", "Débit limité"]];
const ENVOIS = () => [["Gabarit", "template", 250], ["Image 250 px", "image", 250], ["Image 480 px", "image", 480], ["Image 640 px", "image", 640]];
const grille = (...x) => el("div", {class: "grille"}, x);
const carte = (titre, ...x) => el("div", {class: "carte"}, titre && el("h3", {}, titre), x);
const formule = t => el("div", {class: "formule"}, t);
const note = t => el("p", {class: "note"}, t);
const tuile = (valeur, nom, source) => el("div", {class: "tuile"}, el("b", {}, valeur), el("span", {}, nom), el("small", {}, source));
const entete = (p, titre, texte) => p.append(el("h2", {}, titre), el("p", {class: "chapeau"}, texte));

function histogrammeLFW(D, distance, l = 640) {
  const b = D.bio, x = b.legitimes.map((_, i) => +(b.bords[i] + .0125).toFixed(4));
  const reperes = [{x: D.seuil, nom: `seuil ${nf(D.seuil, 2)}`}];
  if (distance !== undefined) reperes.push({x: distance, nom: `votre tentative ${nf(distance, 3)}`, couleur: "#c62828", dy: 16});
  return courbes({titre: "Distances entre visages sur LFW" + (distance !== undefined ? " et position de votre tentative" : ""),
    sousTitre: `${nf(b.n_legitimes, 0)} paires de la même personne, ${nf(b.n_imposteurs, 0)} paires de personnes différentes`,
    x, series: [{nom: "même personne (%)", couleur: COUL[0], y: b.legitimes.map(v => 100 * v / b.n_legitimes)},
      {nom: "personnes différentes (%)", couleur: COUL[1], y: b.imposteurs.map(v => 100 * v / b.n_imposteurs)}],
    yTitre: "% des paires", xTitre: "distance", points: false, reperes, l, H: 360});
}

const PAGES = {
  accueil: ["Tableau de bord", p => {
    entete(p, "Vue d'ensemble", "Un réseau mobile privé 4G virtualisé contrôle l'accès d'un abonné avec deux facteurs : sa carte SIM (réseau) puis son visage (application).");
    const dl = s1(100, "debit_dl"), ul = s1(100, "debit_ul"), rtt = s1(50, "rtt_ms"), tn = s2("normal", "template"), im = s2("normal", "image");
    p.append(el("div", {class: "tuiles"},
      tuile(`${nf(dl.moyenne)} Mb/s`, "débit descendant à 20 MHz", D.s1.campagne), tuile(`${nf(ul.moyenne)} Mb/s`, "débit montant à 20 MHz", D.s1.campagne),
      tuile(`${nf(rtt.moyenne)} ms`, "RTT moyen à 10 MHz", `${rtt.n} pings`), tuile(`${nf(im.total, 0)} ms`, "authentification par image (profil normal)", `${im.n} essais`),
      tuile(`${nf(tn.total, 0)} ms`, "authentification par gabarit", `${tn.n} essais`), tuile(`${nf(D.bio.metriques.EER_pct, 2)} %`, "taux d'égale erreur (EER)", `LFW, ${D.bio.metriques.paires} paires`),
      tuile(String(D.abonnes.length), "abonnés dans le HSS", `${D.abonnes.filter(a => a.visage).length} avec visage enrôlé`), tuile(String(D.s3.simulations), "simulations NS-3", D.s3.campagne)));
    p.append(figure(schArchitecture(D)));
    p.append(carte("Les deux facteurs d'accès", tableau(["", "Facteur 1 : SIM", "Facteur 2 : visage"], [
      ["Où", "réseau : UE ↔ MME ↔ HSS", "application : terminal ↔ serveur"], ["Preuve", "possession de la clé K (EPS-AKA, Milenage)", "ressemblance avec le gabarit enrôlé"],
      ["Décision", "RES = XRES, sinon Attach refusé", `distance < ${D.seuil}`], ["En cas d'échec", "pas d'adresse IP : le serveur est injoignable", "accès refusé, 3 tentatives puis blocage"]])));
    const etat = el("div"); p.append(carte("État des services (maintenant)", etat));
    fetch("/api/services").then(r => r.json()).then(s => etat.replaceChildren(tableau(["service", "état"], Object.entries(s).map(([n, e]) => [n, (e === "active" ? "✔ " : "✘ ") + e]))));
  }],

  architecture: ["Architecture", p => {
    entete(p, "Architecture du réseau (EPS)", "E-UTRAN (srsRAN) et cœur EPC (Open5GS). Cliquez sur un élément pour afficher ses propriétés.");
    const infos = infosNoeuds(D), detail = carte("Propriétés", note("Cliquez sur un nœud du schéma."));
    const choisir = id => { const [titre, lignes] = infos[id]; detail.replaceChildren(el("h3", {}, titre), tableau(["propriété", "valeur"], lignes)); };
    p.append(figure(schArchitecture(D, {choisir})), detail); choisir("MME");
    const a = D.configuration.adresses;
    p.append(carte("Interfaces de référence", tableau(["interface", "entre", "plan", "protocole", "transport", "adresses configurées"], [
      ["LTE-Uu", "UE ↔ eNodeB", "contrôle + usager", "RRC / PDCP / RLC / MAC", "radio virtuelle ZeroMQ", "tcp 2000 et 2001"],
      ["S1-MME", "eNodeB ↔ MME", "contrôle", "S1AP", "SCTP 36412", `${a.enb_s1c} ↔ ${a.mme_s1ap}`], ["S1-U", "eNodeB ↔ SGW-U", "usager", "GTP-U", "UDP 2152", `${a.enb_s1u} ↔ ${a.sgwu_gtpu}`],
      ["S6a", "MME ↔ HSS", "contrôle", "Diameter", "3868", `${a.mme_s6a} ↔ ${a.hss_s6a}`], ["S11", "MME ↔ SGW-C", "contrôle", "GTPv2-C", "UDP 2123", `${a.mme_gtpc} ↔ ${a.sgwc_gtpc}`],
      ["S5-C", "SGW-C ↔ PGW-C", "contrôle", "GTPv2-C", "UDP 2123", `${a.sgwc_gtpc} ↔ ${a.smf_gtpc}`], ["S5-U", "SGW-U ↔ PGW-U", "usager", "GTP-U", "UDP 2152", `${a.sgwu_gtpu} ↔ ${a.upf_gtpu}`],
      ["Sxa", "SGW-C ↔ SGW-U", "contrôle", "PFCP", "UDP 8805", `${a.sgwc_pfcp} ↔ ${a.sgwu_pfcp}`], ["Sxb", "PGW-C ↔ PGW-U", "contrôle", "PFCP", "UDP 8805", `${a.smf_pfcp} ↔ ${a.upf_pfcp}`],
      ["Gx", "PGW-C ↔ PCRF", "contrôle", "Diameter", "3868", `${a.smf_gx} ↔ ${a.pcrf_gx}`], ["SGi", "PGW-U ↔ réseau de données", "usager", "IP", "interface ogstun", a.passerelle]])),
      figure(schPile(true)), figure(schPile(false)),
      figure(schEncapsulation([["PDCP", 2, "#e3f0fd"], ["IP", 20, "#fff0df"], ["UDP", 8, "#f4e8f8"], ["Données", 512, "#cfe9d3"]], "Encapsulation sur la radio (couche PDCP), paquet UDP de 512 octets", "En-têtes RLC, MAC et codage physique non comptés")),
      figure(schEncapsulation([["L2", 2, "#dfe4ea"], ["IP ext.", 20, "#fff0df"], ["UDP ext.", 8, "#f4e8f8"], ["GTP-U", 12, "#e3f0fd"], ["IP", 20, "#fff0df"], ["UDP", 8, "#f4e8f8"], ["Données", 512, "#cfe9d3"]], "Encapsulation sur S1-U dans la simulation NS-3 (tunnel GTP-U)", "Tailles observées dans NS-3 : le tunnel ajoute 40 octets par paquet")));
  }],

  radio: ["Radio LTE", p => {
    const r = D.configuration.radio;
    entete(p, "Interface radio", "Paramètres de la cellule, structure de la trame et comparaison entre capacité brute calculée et débit mesuré.");
    p.append(carte("Paramètres de la cellule", tableau(["paramètre", "valeur", "paramètre", "valeur"], [
      ["Duplexage", "FDD", "Bande E-UTRA", r.bande], ["EARFCN descendant", r.earfcn_dl, "Fréquences DL / UL", `${r.f_dl_mhz} / ${r.f_ul_mhz} MHz`],
      ["PLMN (MCC-MNC)", `${r.mcc}-${r.mnc}`, "TAC", r.tac], ["PCI", r.pci, "eNB ID / Cell ID", `${r.enb_id} / ${r.cell_id}`],
      ["PRB testés", "25, 50, 100", "Largeurs", "5, 10, 20 MHz"], ["Fréquence d'échantillonnage", "5,76 · 11,52 · 23,04 Méch/s", "Espacement des sous-porteuses", "15 kHz"],
      ["64QAM en montée", r.ul_64qam ? "activée" : "désactivée (16QAM)", "Support radio", "ZeroMQ : échantillons en TCP, sans canal radio réel"]])),
      figure(schSpectre(r)), figure(schTrame()), grille(figure(schGrille(r.pci)),
        carte("Calculer la capacité brute", formule("débit brut = N_PRB × 12 sous-porteuses × 14 symboles × Q_m bits × 1000 sous-trames/s"),
          formule("10 MHz, descendant, 64QAM (Q_m = 6) :\n50 × 12 × 14 × 6 × 1000 = 50,4 Mbit/s"), formule(`10 MHz, montant, 16QAM (Q_m = 4) :\n50 × 12 × 14 × 4 × 1000 = 33,6 Mbit/s`),
          note("Cette borne suppose que tous les éléments de ressource portent des données, sans codage. En réalité, les signaux de référence, les canaux de contrôle, le codage canal et les en-têtes TCP/IP réduisent le débit. Hypothèse : une seule antenne, 64QAM au maximum en descente."))));
    const q = {debit_dl: 6, debit_ul: r.ul_64qam ? 6 : 4}, brut = (n, s) => n * 168 * q[s] / 1000, lignes = [];
    for (const [s, nom] of [["debit_dl", "descendant"], ["debit_ul", "montant"]]) for (const n of PRB)
      lignes.push([nom, `${BW[n]} MHz`, n, nf(brut(n, s)), nf(s1(n, s).moyenne, 2), nf(100 * s1(n, s).moyenne / brut(n, s)) + " %", nf(s1(n, s).moyenne / BW[n], 2)]);
    const comparaison = (s, titre) => figure(barres({titre, sousTitre: `Mesure iperf3 (${D.s1.campagne}) et borne brute calculée`, categories: PRB.map(n => `${BW[n]} MHz`),
      series: [{nom: "borne brute calculée", couleur: COUL[2], valeurs: PRB.map(n => brut(n, s))}, {nom: "mesuré", couleur: COUL[0], valeurs: PRB.map(n => s1(n, s).moyenne)}], yTitre: "Mbit/s"}),
      [["sens", "bande", "PRB", "brut (Mb/s)", "mesuré (Mb/s)", "mesuré / brut", "bit/s/Hz"], lignes]);
    p.append(grille(comparaison("debit_dl", "Débit descendant : théorie et mesure"), comparaison("debit_ul", "Débit montant : théorie et mesure"),
      figure(barres({titre: "Efficacité spectrale mesurée", sousTitre: "débit mesuré ÷ largeur du canal", categories: PRB.map(n => `${BW[n]} MHz`),
        series: [{nom: "descendant", couleur: COUL[0], valeurs: PRB.map(n => s1(n, "debit_dl").moyenne / BW[n])}, {nom: "montant", couleur: COUL[1], valeurs: PRB.map(n => s1(n, "debit_ul").moyenne / BW[n])}], yTitre: "bit/s/Hz", dec: 2}))),
      carte("Détail des calculs", tableau(["sens", "bande", "PRB", "brut (Mb/s)", "mesuré (Mb/s)", "mesuré / brut", "bit/s/Hz"], lignes)));
  }],

  securite: ["SIM & procédures", p => {
    entete(p, "Abonné, sécurité et procédures", "Comment le réseau identifie un abonné par son IMSI et vérifie qu'il possède la bonne clé.");
    const r = D.configuration.radio, imsi = D.abonnes[0]?.imsi || "001010123456780";
    p.append(carte("Structure de l'IMSI", formule(`${imsi}\nMCC = ${imsi.slice(0, 3)} (réseau de test) · MNC = ${imsi.slice(3, 5)} · MSIN = ${imsi.slice(5)}`),
      note(`Le couple MCC-MNC correspond au PLMN diffusé par la cellule (${r.mcc}-${r.mnc}).`)),
      carte("Abonnés provisionnés dans le HSS (clés non affichées)", tableau(["IMSI", "APN", "QCI", "priorité ARP", "AMBR DL", "AMBR UL", "visage enrôlé"],
        D.abonnes.map(a => [a.imsi, a.apn, a.qci, a.arp, a.ambr_dl, a.ambr_ul, a.visage ? "oui" : "non"]))),
      figure(schSequence()), figure(schCles()),
      grille(carte("Porteur par défaut (QCI 9)", tableau(["propriété", "valeur"], [["Type", "non-GBR (aucun débit garanti)"], ["Priorité (3GPP TS 23.203)", "9"], ["Budget de délai", "300 ms"], ["Taux d'erreur paquet visé", "10⁻⁶"], ["Mode RLC (rb.conf)", "AM : avec accusés et retransmissions"]])),
        carte("Sécurité NAS configurée sur la MME", tableau(["fonction", "ordre de préférence"], [["Intégrité", D.configuration.securite.integrite.join(" > ")], ["Chiffrement", D.configuration.securite.chiffrement.join(" > ")]]),
          D.configuration.securite.chiffrement[0] === "EEA0" ? el("div", {class: "alerte"}, "EEA0 (aucun chiffrement) est placé en premier : la signalisation peut ne pas être chiffrée. L'algorithme réellement négocié n'a pas été relevé. À citer dans les limites.") : null)));
    const dernier = D.demo || [];
    p.append(carte("Quatre cas joués sur la chaîne réelle", tableau(["cas", "IMSI", "verdict", "distance", "motif du réseau", "campagne"],
      dernier.map(c => [c.cas, c.imsi, c.verdict, nf(c.distance, 4), c.motif_reseau || "–", c.campagne]))));
  }],

  direct: ["Authentification", p => Direct.monter(p, D)],

  mesures: ["Débit & latence", p => {
    entete(p, "Scénario 1 : performances du réseau LTE", `Mesures réelles sur la chaîne Open5GS + srsRAN, campagne ${D.s1.campagne}. Barres d'erreur : intervalle de confiance à 95 %.`);
    const cats = PRB.map(n => `${BW[n]} MHz`);
    const serie = (nom, couleur, m) => ({nom, couleur, valeurs: PRB.map(n => s1(n, m).moyenne), ic: PRB.map(n => s1(n, m).ic95)});
    const lignes = D.s1.synthese.map(x => [x.mesure, x.bw_mhz + " MHz", x.n, nf(x.moyenne, 2), nf(x.ic95, 2), nf(x.mediane, 2)]);
    p.append(grille(figure(barres({titre: "Débit selon la largeur de bande", sousTitre: "iperf3 en TCP, 5 répétitions", categories: cats,
      series: [serie("descendant", COUL[0], "debit_dl"), serie("montant", COUL[1], "debit_ul")], yTitre: "Mbit/s"}), [["mesure", "bande", "n", "moyenne", "IC 95 %", "médiane"], lignes]),
      figure(barres({titre: "RTT : moyenne et médiane", sousTitre: "100 pings par largeur de bande", categories: cats, series: [serie("moyenne", COUL[0], "rtt_ms"),
        {nom: "médiane", couleur: COUL[2], valeurs: PRB.map(n => s1(n, "rtt_ms").mediane)}], yTitre: "ms"}))));
    const n = Math.min(...PRB.map(k => D.s1.rtt[k].length));
    p.append(figure(courbes({titre: "RTT ping par ping", sousTitre: "La latence ne dépend presque pas de la largeur de bande", x: [...Array(n).keys()].map(i => i + 1),
      series: PRB.map((k, i) => ({nom: `${BW[k]} MHz`, couleur: ORDRE[i], y: D.s1.rtt[k].slice(0, n)})), yTitre: "ms", xTitre: "ping n°", points: false, l: 1100, H: 360}),
      [["ping", ...cats], [...Array(n).keys()].map(i => [i + 1, ...PRB.map(k => nf(D.s1.rtt[k][i]))])]),
      grille(figure(barres({titre: "Gigue du RTT", sousTitre: "moyenne des écarts entre deux pings successifs", categories: cats, series: [{nom: "gigue", couleur: COUL[0], valeurs: PRB.map(k => D.s1.gigue_rtt[k])}], yTitre: "ms", dec: 2})),
        carte("Formules utilisées", formule("RTT moyen = (1/n) · Σ RTT_i"), formule("gigue = (1/(n−1)) · Σ |RTT_i − RTT_(i−1)|"), formule("IC 95 % = t(0,975 ; n−1) × écart-type / √n"),
          tableau(["bande", "pertes (ping)", "débit DL ÷ UL"], PRB.map(k => [`${BW[k]} MHz`, nf(D.s1.pertes[k]) + " %", nf(s1(k, "debit_dl").moyenne / s1(k, "debit_ul").moyenne, 2)])),
          note(`De 5 à 20 MHz (×4), le débit descendant est multiplié par ${nf(s1(100, "debit_dl").moyenne / s1(25, "debit_dl").moyenne, 2)} et le montant par ${nf(s1(100, "debit_ul").moyenne / s1(25, "debit_ul").moyenne, 2)}.`))));
  }],

  methodes: ["Image / gabarit", p => {
    entete(p, "Scénario 2 : envoyer l'image ou le gabarit ?", `${D.s2.essais} tentatives sur la chaîne LTE avec tc-netem, campagne ${D.s2.campagne}. La première tentative de chaque série est écartée.`);
    const P = D.s2.profils, limite = x => x === "-" ? "–" : x.replace("mbit", " Mbit/s"), ou = (x, u) => x === "0" ? "–" : `${x} ${u}`;
    PROFILS[3][1] = `Débit ${limite(P.debit[3])}`;
    p.append(carte("Profils réseau (appliqués dans chaque sens)", tableau(["profil", "délai ajouté", "gigue", "pertes", "débit limité"],
      PROFILS.map(([k, nom]) => [nom, ou(P[k][0], "ms"), ou(P[k][1], "ms"), ou(P[k][2], "%"), limite(P[k][3])]))));
    const lignes = D.s2.configs.map(c => [c.profile, c.mode, c.quality, c.width, nf(c.octets, 0), c.n, nf(c.total), nf(c.ic95), nf(c.mediane), nf(c.p95), nf(c.distance, 3), nf(c.acceptation, 0) + " %"]);
    const cols = ["profil", "mode", "qualité", "largeur", "octets", "n", "moyenne ms", "IC 95 %", "médiane", "95e centile", "distance", "acceptés"];
    p.append(figure(barres({titre: "Délai d'authentification selon le profil réseau", sousTitre: "moyenne et IC 95 %", categories: PROFILS.map(x => x[1]),
      series: ENVOIS().map(([nom, mode, w], i) => ({nom, couleur: COUL[i], valeurs: PROFILS.map(([k]) => s2(k, mode, w).total), ic: PROFILS.map(([k]) => s2(k, mode, w).ic95)})), yTitre: "ms", dec: 0, l: 1100, H: 380}), [cols, lignes]));
    const comp = (nom, cle) => ({nom, couleur: COUL[cle], valeurs: ENVOIS().map(([, mode, w]) => { const c = s2("normal", mode, w);
      return [c.preparation, c.defi, c.requete - c.serveur, c.serveur][cle]; })});
    p.append(grille(figure(barres({titre: "Où passe le temps ? (profil normal)", sousTitre: "décomposition du délai moyen mesuré", categories: ENVOIS().map(x => x[0]),
      series: [comp("préparation (terminal)", 0), comp("défi SIM", 1), comp("requête : réseau", 2), comp("calcul serveur", 3)], empile: true, yTitre: "ms", dec: 0}),
      [["envoi", "préparation", "défi", "réseau", "serveur", "total"], ENVOIS().map(([nom, mode, w]) => { const c = s2("normal", mode, w); return [nom, nf(c.preparation), nf(c.defi), nf(c.requete - c.serveur), nf(c.serveur), nf(c.total)]; })]),
      figure(barres({titre: "Volume envoyé par authentification", sousTitre: "octets de données biométriques", categories: ENVOIS().map(x => x[0]),
        series: [{nom: "octets", couleur: COUL[0], valeurs: ENVOIS().map(([, mode, w]) => s2("normal", mode, w).octets)}], yTitre: "octets", dec: 0}))));
    const q = [30, 50, 75, 95], w = [120, 250, 480, 640];
    p.append(grille(
      figure(courbes({titre: "Effet de la qualité JPEG (largeur 250 px)", sousTitre: "délai moyen", x: q, categoriel: true, series: PROFILS.map(([k, nom], i) => ({nom, couleur: COUL[i], y: q.map(v => s2(k, "image", 250, v).total)})), yTitre: "ms", xTitre: "qualité JPEG"})),
      figure(courbes({titre: "Effet de la résolution (qualité 75)", sousTitre: "délai moyen", x: w, categoriel: true, series: PROFILS.map(([k, nom], i) => ({nom, couleur: COUL[i], y: w.map(v => s2(k, "image", v).total)})), yTitre: "ms", xTitre: "largeur (px)"})),
      figure(barres({titre: "95e centile du délai", sousTitre: "5 % des tentatives sont plus lentes", categories: PROFILS.map(x => x[1]),
        series: ENVOIS().map(([nom, mode, wi], i) => ({nom, couleur: COUL[i], valeurs: PROFILS.map(([k]) => s2(k, mode, wi).p95)})), yTitre: "ms", dec: 0, etiquettes: false})),
      figure(barres({titre: "Distance faciale selon la résolution", sousTitre: `une seule paire de photos ; seuil ${D.seuil}`, categories: w.map(v => v + " px"),
        series: [{nom: "distance", couleur: COUL[0], valeurs: w.map(v => s2("normal", "image", v).distance)}], yTitre: "distance", dec: 3}))),
      carte("Toutes les configurations", tableau(cols, lignes)),
      el("div", {class: "alerte"}, "Les taux d'acceptation portent sur une seule paire de photos : ils ne mesurent pas la précision biométrique (voir l'onglet Biométrie)."));
  }],

  calculs: ["Calculateur", p => {
    entete(p, "Calculs de dimensionnement", "Changez la taille de la requête et la largeur de bande : les calculs utilisent les débits et RTT mesurés.");
    const taille = el("input", {type: "range", min: 512, max: 40000, step: 2, value: Math.round(s2("normal", "image").octets)});
    const bande = el("select", {}, PRB.map(n => el("option", {value: n, selected: n === D.configuration.radio.prb}, `${BW[n]} MHz (${n} PRB)`)));
    const affiche = el("b"), zone = el("div"), mss = D.configuration.mtu - 40;
    const calc = () => {
      const L = +taille.value, n = +bande.value, ul = s1(n, "debit_ul").moyenne, rtt = s1(n, "rtt_ms").mediane;
      const seg = Math.ceil(L / mss), surcharge = seg * 42, air = L + surcharge, t = air * 8 / ul / 1000;
      const proche = D.s2.configs.filter(c => c.profile === "normal").sort((a, b) => Math.abs(a.octets - L) - Math.abs(b.octets - L))[0];
      const radio = ul * 1e6 / (air * 8), serveur = 1000 / proche.serveur;
      affiche.textContent = ` ${nf(L, 0)} octets`;
      zone.replaceChildren(
        formule(`1. Segments TCP     = ⌈L / (MTU − 40)⌉ = ⌈${nf(L, 0)} / ${mss}⌉ = ${seg}\n2. En-têtes         = ${seg} × (20 TCP + 20 IP + 2 PDCP) = ${nf(surcharge, 0)} octets\n3. Efficacité       = L / (L + en-têtes) = ${nf(100 * L / air)} %\n4. Temps d'émission = (L + en-têtes) × 8 / débit montant\n                    = ${nf(air, 0)} × 8 / ${nf(ul, 2)} Mbit/s = ${nf(t, 2)} ms\n5. Un RTT (médiane) = ${nf(rtt)} ms  →  RTT + émission = ${nf(rtt + t)} ms`),
        formule(`6. Capacité radio   = débit montant / bits par requête = ${nf(radio, 0)} authentifications/s\n7. Capacité serveur = 1000 / temps de calcul (${nf(proche.serveur, 2)} ms, ${proche.mode}) = ${nf(serveur, 0)} authentifications/s\n8. Goulot d'étranglement : ${radio < serveur ? "la RADIO" : "le SERVEUR"} → au plus ${nf(Math.min(radio, serveur), 0)} authentifications/s`),
        note("Modèle : un seul fil de calcul sur le serveur, liaison montante utilisée entièrement, sans retransmission ni établissement de connexion. Le temps de calcul vient de la configuration mesurée la plus proche en taille."));
    };
    taille.oninput = bande.onchange = calc;
    p.append(carte("Paramètres", el("label", {}, "Taille de la requête : ", taille, affiche), el("label", {}, "Largeur de bande : ", bande), zone)); calc();
    const tailles = [512, 5000, 10000, 15000, 20000, 25000, 30000, 35000, 40000];
    p.append(figure(courbes({titre: "Temps d'émission radio selon la taille de la requête", sousTitre: "calcul à partir des débits montants mesurés, en-têtes compris", x: tailles,
      series: PRB.map((n, i) => ({nom: `${BW[n]} MHz`, couleur: ORDRE[i], y: tailles.map(L => (L + Math.ceil(L / mss) * 42) * 8 / s1(n, "debit_ul").moyenne / 1000)})), yTitre: "ms", xTitre: "taille (octets)", dec: 2, l: 1100}),
      [["octets", "5 MHz (ms)", "10 MHz (ms)", "20 MHz (ms)"], tailles.map(L => [L, ...PRB.map(n => nf((L + Math.ceil(L / mss) * 42) * 8 / s1(n, "debit_ul").moyenne / 1000, 2))])]));
    const cap = ENVOIS().map(([nom, mode, w]) => { const c = s2("normal", mode, w), air = c.octets + Math.ceil(c.octets / mss) * 42;
      return {nom, radio: s1(50, "debit_ul").moyenne * 1e6 / (air * 8), serveur: 1000 / c.serveur}; });
    p.append(grille(figure(barres({titre: "Capacité radio à 10 MHz", sousTitre: "authentifications par seconde (calcul)", categories: cap.map(c => c.nom), series: [{nom: "radio", couleur: COUL[0], valeurs: cap.map(c => c.radio)}], yTitre: "auth./s", dec: 0})),
      figure(barres({titre: "Capacité du serveur (un fil de calcul)", sousTitre: "1000 / temps de calcul mesuré", categories: cap.map(c => c.nom), series: [{nom: "serveur", couleur: COUL[1], valeurs: cap.map(c => c.serveur)}], yTitre: "auth./s", dec: 0}))),
      carte("Goulot d'étranglement par méthode", tableau(["envoi", "radio (auth./s)", "serveur (auth./s)", "limite"], cap.map(c => [c.nom, nf(c.radio, 0), nf(c.serveur, 0), c.radio < c.serveur ? "radio" : "serveur"])),
      note(`Avec le gabarit, le calcul du visage n'est plus fait par le serveur mais par chaque terminal (${nf(s2("normal", "template").preparation)} ms en moyenne).`)));
    const ajout = 2 * Number(D.s2.profils.latence[0]);
    const lat = ENVOIS().map(([nom, mode, w]) => { const a = s2("normal", mode, w).total, b = s2("latence", mode, w).total; return [nom, nf(a), nf(b), nf(b - a), nf((b - a) / ajout, 2)]; });
    p.append(carte("Combien d'allers-retours coûte une authentification ?", formule("Le profil « latence » ajoute 100 ms dans chaque sens, soit 200 ms par aller-retour.\nnombre d'allers-retours ≈ (délai_latence − délai_normal) / 200 ms"),
      tableau(["envoi", "normal (ms)", "latence (ms)", "différence (ms)", "allers-retours estimés"], lat),
      note("Le protocole en demande au moins deux : le défi (GET) puis l'envoi (POST). La connexion TCP et la taille du message peuvent en ajouter.")));
    const mod = ENVOIS().map(([nom, mode, w]) => { const c = s2("normal", mode, w), em = (c.octets + Math.ceil(c.octets / mss) * 42) * 8 / s1(50, "debit_ul").moyenne / 1000;
      return {nom, mesure: c.requete - c.serveur, em, rtt: s1(50, "rtt_ms").mediane}; });
    p.append(figure(barres({titre: "Requête réseau : mesure et modèle simple (10 MHz)", sousTitre: "modèle = 1 RTT + temps d'émission", categories: mod.map(m => m.nom),
      series: [{nom: "mesuré (requête − serveur)", couleur: COUL[0], valeurs: mod.map(m => m.mesure)}, {nom: "modèle", couleur: COUL[2], valeurs: mod.map(m => m.rtt + m.em)}], yTitre: "ms", l: 1100})),
      note("L'écart croît avec la taille : le modèle ignore le démarrage progressif de TCP, l'allocation des ressources montantes et les retransmissions."));
  }],

  biometrie: ["Biométrie", p => {
    const b = D.bio, m = b.metriques;
    entete(p, "Précision de la reconnaissance faciale", "Évaluation sur la base publique LFW (dlib / face_recognition), indépendante du réseau.");
    p.append(el("div", {class: "tuiles"}, tuile(nf(m.EER_pct, 2) + " %", "EER", `seuil ${nf(m.seuil_EER, 3)}`), tuile(nf(m.FAR_pct, 2) + " %", `FAR au seuil ${m.seuil}`, "imposteurs acceptés"),
      tuile(nf(m.FRR_pct, 2) + " %", `FRR au seuil ${m.seuil}`, "légitimes refusés"), tuile(nf(m.AUC, 4), "aire sous la courbe ROC", ""), tuile(nf(m.echec_detection_pct, 2) + " %", "visage non détecté", `sur ${m.paires} paires`), tuile(nf(m.precision_10fold_pct, 2) + " %", "précision 10-fold", `± ${nf(m.precision_IC95_pct, 2)}`)));
    p.append(figure(histogrammeLFW(D, undefined, 1100)));
    const curseur = el("input", {type: "range", min: 0, max: b.seuils.length - 1, value: b.seuils.findIndex(s => s >= D.seuil)}), res = el("div");
    const maj = () => { const i = +curseur.value; res.replaceChildren(formule(`Seuil = ${nf(b.seuils[i], 3)}\nFAR = imposteurs acceptés / imposteurs  = ${nf(b.far[i], 2)} %   (≈ ${nf(b.far[i] * b.n_imposteurs / 100, 0)} sur ${b.n_imposteurs})\nFRR = légitimes refusés / légitimes     = ${nf(b.frr[i], 2)} %   (≈ ${nf(b.frr[i] * b.n_legitimes / 100, 0)} sur ${b.n_legitimes})`)); };
    curseur.oninput = maj; p.append(carte("Essayez un autre seuil", el("label", {}, "Seuil : ", curseur), res)); maj();
    const roc = b.far.map((f, i) => [f, 100 - b.frr[i]]).filter(v => v[0] <= 10), det = b.far.map((f, i) => [f, b.frr[i]]).filter(v => v[0] <= 10 && v[1] <= 20);
    p.append(grille(figure(courbes({titre: "FAR et FRR selon le seuil", sousTitre: "baisser le seuil protège mieux mais refuse plus de légitimes", x: b.seuils, series: [{nom: "FAR (%)", couleur: COUL[1], y: b.far}, {nom: "FRR (%)", couleur: COUL[0], y: b.frr}], yTitre: "%", xTitre: "seuil", points: false, ymax: 20, reperes: [{x: D.seuil, nom: "seuil retenu"}], dec: 2}),
      [["seuil", "FAR %", "FRR %"], b.seuils.map((s, i) => [nf(s, 3), nf(b.far[i], 2), nf(b.frr[i], 2)]).filter((_, i) => i % 10 === 0)]),
      figure(courbes({titre: "Courbe ROC (zone FAR ≤ 10 %)", sousTitre: "taux de vrais positifs en fonction du FAR", x: roc.map(v => v[0]), series: [{nom: "TPR (%)", couleur: COUL[0], y: roc.map(v => v[1])}], yTitre: "TPR (%)", xTitre: "FAR (%)", points: false, ymax: 100, dec: 2})),
      figure(courbes({titre: "Courbe DET (échelles linéaires)", sousTitre: "compromis entre les deux erreurs", x: det.map(v => v[0]), series: [{nom: "FRR (%)", couleur: COUL[0], y: det.map(v => v[1])}], yTitre: "FRR (%)", xTitre: "FAR (%)", points: false, ymax: 20, dec: 2})),
      figure(barres({titre: "Refus système selon la dégradation", sousTitre: "non-détections comprises, 1 000 paires", categories: b.degradation.map(d => d.condition.replace("largeur ", "").replace("JPEG ", "")),
        series: [{nom: "FRR système", couleur: COUL[0], valeurs: b.degradation.map(d => d.FRR_systeme_pct)}], yTitre: "%"}),
        [["condition", "octets", "non détecté %", "EER %", "FRR système %"], b.degradation.map(d => [d.condition, d.taille_moy_octets, nf(d.echec_detection_pct), nf(d.EER_pct, 2), nf(d.FRR_systeme_pct)])])));
  }],

  charge: ["Charge NS-3", p => {
    entete(p, "Scénario 3 : montée en charge (simulation NS-3 LENA)", `${D.s3.simulations} simulations, campagne ${D.s3.campagne}. Transfert montant en UDP seulement : ni AKA, ni TCP, ni calcul du visage.`);
    const trafics = [["template", "Gabarit"], ["image", "Image 250 px"], ["image_640", "Image 640 px"]], ues = [...new Set(D.s3.synthese.map(x => x.n_ue))].sort((a, b) => a - b);
    const v = (t, bw, n) => D.s3.synthese.find(x => x.trafic === t && x.bw_mhz === bw && x.n_ue === n), bandes = [5, 10, 20];
    const lignes = D.s3.synthese.map(x => [x.trafic, x.taille_octets, x.bw_mhz, x.n_ue, nf(x.delai_ms), nf(x.ic95), nf(x.gigue_ms, 2), nf(x.debit_mbps, 2), nf(x.pertes_pct), nf(x.succes_pct, 0)]);
    const cols = ["requête", "octets", "MHz", "UE", "délai ms", "IC 95 %", "gigue ms", "débit en rafale Mb/s", "pertes %", "succès %"];
    const fig = (t, nom, champ, titre, unite, dec) => figure(courbes({titre: `${titre} : ${nom}`, sousTitre: `${v(t, 5, ues[0]).taille_octets} octets par UE`, x: ues, categoriel: true,
      series: bandes.map((bw, i) => ({nom: `${bw} MHz`, couleur: ORDRE[i], y: ues.map(n => v(t, bw, n)[champ])})), yTitre: unite, xTitre: "nombre d'UE simultanés", dec}), [cols, lignes.filter(l => l[0] === t)]);
    p.append(el("h3", {}, "Délai"), grille(trafics.map(([t, n]) => fig(t, n, "delai_ms", "Délai moyen", "ms", 1))));
    p.append(el("h3", {}, "Débit en rafale"), grille(trafics.map(([t, n]) => fig(t, n, "debit_mbps", "Débit", "Mbit/s", 2))));
    p.append(el("h3", {}, "Gigue"), grille(trafics.slice(1).map(([t, n]) => fig(t, n, "gigue_ms", "Gigue", "ms", 2))));
    const agr = (bw, n) => n * v("image_640", bw, n).taille_octets * 8 / v("image_640", bw, n).delai_ms / 1000;
    const nmax = ues.at(-1);
    p.append(carte("Débit agrégé effectif sous charge", formule(`débit agrégé ≈ N × L × 8 / délai moyen\n${nmax} UE, image 640 px, 20 MHz : ${nmax} × ${v("image_640", 20, nmax).taille_octets} × 8 / ${nf(v("image_640", 20, nmax).delai_ms)} ms = ${nf(agr(20, nmax))} Mbit/s`),
      tableau(["bande", ...ues.map(n => n + " UE")], bandes.map(bw => [bw + " MHz", ...ues.map(n => nf(agr(bw, n)) + " Mb/s")])), note("Approximation : le délai moyen par UE n'est pas la durée totale de la rafale.")),
      figure(courbes({titre: "Taux de succès sous 1 s : image 640 px", sousTitre: "tous les paquets reçus en moins de 1000 ms", x: ues, categoriel: true,
        series: bandes.map((bw, i) => ({nom: `${bw} MHz`, couleur: ORDRE[i], y: ues.map(n => v("image_640", bw, n).succes_pct)})), yTitre: "% d'UE", xTitre: "nombre d'UE simultanés", ymax: 100, l: 1100})),
      carte("Tous les points simulés", tableau(cols, lignes)));
  }],

  synthese: ["Synthèse", p => {
    entete(p, "Comparaisons et limites", "Ce que les mesures permettent de conclure, et ce qu'elles ne permettent pas.");
    const t = s2("normal", "template"), i = s2("normal", "image"), g = s2("normal", "image", 640);
    p.append(carte("Image ou gabarit (profil normal)", tableau(["critère", "gabarit", "image 250 px", "image 640 px"], [
      ["octets envoyés", nf(t.octets, 0), nf(i.octets, 0), nf(g.octets, 0)], ["délai moyen (ms)", nf(t.total), nf(i.total), nf(g.total)], ["95e centile (ms)", nf(t.p95), nf(i.p95), nf(g.p95)],
      ["préparation au terminal (ms)", nf(t.preparation), nf(i.preparation), nf(g.preparation)], ["calcul serveur (ms)", nf(t.serveur, 2), nf(i.serveur), nf(g.serveur)],
      ["confiance accordée au terminal", "forte : il calcule le gabarit", "faible", "faible"]])),
      carte("Largeur de bande : ce que l'on gagne", tableau(["indicateur", "5 MHz", "10 MHz", "20 MHz"], [["débit descendant (Mb/s)", ...PRB.map(n => nf(s1(n, "debit_dl").moyenne, 2))], ["débit montant (Mb/s)", ...PRB.map(n => nf(s1(n, "debit_ul").moyenne, 2))], ["RTT moyen (ms)", ...PRB.map(n => nf(s1(n, "rtt_ms").moyenne))]]),
        note("La bande augmente le débit ; la latence reste presque constante.")),
      carte("Chaîne réelle et simulation : ne pas mélanger", tableau(["", "Open5GS + srsRAN (réel virtualisé)", "NS-3 LENA (simulation)"], [["UE radio", "1", `1 à ${Math.max(...D.s3.synthese.map(x => x.n_ue))}`], ["Transport", "HTTP sur TCP", "UDP"], ["Authentification", "EPS-AKA + visage", "aucune"], ["Mesures", "RTT, débit, délai applicatif", "délai radio, gigue, pertes, débit"], ["Usage", "valider le fonctionnement", "étudier la tendance sous charge"]])),
      carte("Limites", el("ul", {}, ["Un seul UE radio sur la chaîne réelle ; pas de canal radio physique (ZeroMQ).", "Scénario 2 : une seule paire de photos ; les taux biométriques viennent de LFW.", "Aucune détection du vivant : une photo de l'abonné peut être acceptée.",
        "Échanges HTTP non chiffrés par l'application.", "EEA0 placé en tête des préférences de chiffrement de la MME.", "En mode gabarit, le serveur fait confiance au calcul du terminal.", "NS-3 : ni AKA, ni TCP, ni calcul du visage.", "Authentifications simultanées de plusieurs membres sur la chaîne réelle : non réalisées."].map(x => el("li", {}, x)))));
  }],
};

function afficher() {
  const nom = PAGES[location.hash.slice(1)] ? location.hash.slice(1) : "accueil", page = document.getElementById("page");
  for (const a of document.querySelectorAll("nav a")) a.classList.toggle("actif", a.hash === "#" + nom);
  document.getElementById("bulle").style.display = "none";
  page.replaceChildren(); const bloc = el("div"); page.append(bloc);
  try { PAGES[nom][1](bloc); }
  catch (e) { console.error(e); bloc.append(el("div", {class: "alerte refus"}, `Cette page ne peut pas être affichée : ${e.message}. Vérifiez les données (scripts/figures.py).`)); }
  const png = bloc.querySelectorAll("button.png");
  if (png.length > 2) bloc.querySelector(".chapeau")?.after(el("p", {}, el("button", {onclick: () => bloc.querySelectorAll("button.png").forEach((x, i) => setTimeout(() => x.click(), 600 * i))}, "Télécharger toutes les figures de cette page (PNG)")));
  scrollTo(0, 0);
}

(async () => {
  D = await (await fetch("/api/donnees")).json();
  document.getElementById("menu").append(...Object.entries(PAGES).map(([k, [titre]]) => el("a", {href: "#" + k}, titre)));
  if (Object.keys(D.erreurs).length) document.querySelector("header p").textContent += " · Sources manquantes : " + Object.keys(D.erreurs).join(", ");
  addEventListener("hashchange", afficher); afficher();
})();
