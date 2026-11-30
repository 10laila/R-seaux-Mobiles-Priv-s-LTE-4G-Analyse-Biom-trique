"use strict";
/* Authentification en direct : IMSI -> attachement LTE réel -> visage -> décision. */
const Direct = (() => {
  let D, flux = null, prete = false, minuterie = null, derniereCle = "", Z = {};

  async function poster(chemin, corps, type = "application/json", entetes = {}) {
    const r = await fetch(chemin, {method: "POST", body: corps, headers: {"X-App": "1", "Content-Type": type, ...entetes}});
    const d = await r.json();
    alerte(r.ok ? "" : d.erreur);
    await rafraichir();
  }
  const alerte = t => { Z.alerte.hidden = !t; Z.alerte.textContent = t || ""; };
  function couper() { if (flux) { flux.getTracks().forEach(t => t.stop()); flux = null; } Z.video.hidden = true; Z.photo.hidden = true; }
  function effacer() { Z.toile.getContext("2d").clearRect(0, 0, Z.toile.width, Z.toile.height); Z.toile.width = Z.toile.height = 0;
    Z.toile.hidden = true; prete = false; Z.fichier.value = ""; Z.envoyer.disabled = true; Z.estimation.textContent = ""; }

  function dessiner(source, l, h) {
    const e = Math.min(1, 1280 / l); Z.toile.width = l * e; Z.toile.height = h * e;
    Z.toile.getContext("2d").drawImage(source, 0, 0, Z.toile.width, Z.toile.height);
    Z.toile.hidden = false; prete = true; Z.envoyer.disabled = false;
    // taille réellement envoyée : mêmes largeur et qualité que le terminal (480 px, 75)
    const p = document.createElement("canvas"), k = Math.min(1, 480 / Z.toile.width);
    p.width = Z.toile.width * k; p.height = Z.toile.height * k; p.getContext("2d").drawImage(Z.toile, 0, 0, p.width, p.height);
    p.toBlob(b => { const ul = D.s1?.synthese.find(x => x.prb === D.configuration.radio.prb && x.mesure === "debit_ul")?.moyenne;
      Z.estimation.textContent = ul ? `Estimation avant envoi : image ≈ ${nf(b.size, 0)} octets, soit ${nf(b.size * 8 / ul / 1000, 1)} ms de temps d'émission au débit montant mesuré (${nf(ul, 2)} Mbit/s). Gabarit : 512 octets, ${nf(512 * 8 / ul / 1000, 2)} ms.` : ""; }, "image/jpeg", .75);
  }

  async function camera() {
    couper(); effacer(); alerte("");
    try { flux = await navigator.mediaDevices.getUserMedia({video: {width: {ideal: 640}, height: {ideal: 480}, frameRate: {ideal: 15}}}); }
    catch (e) { return alerte(`Caméra indisponible (${e.name}). Connectez la webcam à la machine virtuelle ou choisissez un fichier.`); }
    const courant = flux;
    Z.photo.hidden = false; Z.photo.disabled = true;
    Z.video.onloadeddata = () => { Z.photo.disabled = false; alerte(""); };
    Z.video.srcObject = flux; Z.video.hidden = false; Z.video.play().catch(() => {});
    setTimeout(() => { if (flux === courant && Z.photo.disabled) alerte("La caméra ne transmet aucune image. Reconnectez-la ou choisissez un fichier."); }, 6000);
  }

  function monter(page, donnees) {
    D = donnees; derniereCle = "";
    const connus = D.abonnes.map(a => el("option", {value: a.imsi}, `${a.imsi} (${a.visage ? "visage enrôlé" : "sans visage"})`));
    Z = {
      alerte: el("div", {class: "alerte refus", hidden: true}), bandeau: el("div", {class: "alerte", hidden: true}),
      imsi: el("input", {type: "text", maxlength: 15, list: "imsis", placeholder: "15 chiffres", size: 20}),
      accord: el("input", {type: "checkbox"}), verifier: el("button", {class: "principal", disabled: true}, "1. Vérifier la SIM"),
      terminer: el("button", {hidden: true}, "Terminer la session (arrête la radio)"),
      video: el("video", {hidden: true, muted: true, playsinline: true}), toile: el("canvas", {id: "apercu", hidden: true}),
      fichier: el("input", {type: "file", accept: "image/*"}), photo: el("button", {hidden: true}, "Prendre la photo"),
      mode: el("select", {}, el("option", {value: "image"}, "Envoyer l'image (calcul au serveur)"), el("option", {value: "template"}, "Envoyer le gabarit (calcul au terminal)")),
      envoyer: el("button", {class: "principal", disabled: true}, "2. S'authentifier"), estimation: el("p", {class: "note"}),
      etat: el("div", {class: "alerte"}), capture: el("div", {class: "carte", hidden: true}),
      schemas: el("div"), mesures: el("div"), journaux: el("div"), resultats: el("div")};
    const maj = () => Z.verifier.disabled = !(Z.accord.checked && /^\d{15}$/.test(Z.imsi.value));
    Z.accord.onchange = Z.imsi.oninput = maj;
    Z.verifier.onclick = () => poster("/api/sim", JSON.stringify({imsi: Z.imsi.value, consentement: Z.accord.checked}));
    Z.terminer.onclick = () => { couper(); effacer(); poster("/api/terminer", "{}"); };
    Z.fichier.onchange = async e => { const f = e.target.files[0]; if (!f) return;
      try { const b = await createImageBitmap(f); couper(); dessiner(b, b.width, b.height); b.close(); } catch { alerte("Fichier image illisible."); } };
    Z.photo.onclick = () => { if (!Z.video.videoWidth) return alerte("Aucune image reçue de la caméra.");
      dessiner(Z.video, Z.video.videoWidth, Z.video.videoHeight); couper(); };
    Z.envoyer.onclick = () => { if (!prete) return; Z.envoyer.disabled = true; const mode = Z.mode.value;
      Z.toile.toBlob(b => { effacer(); poster("/api/visage", b, "image/jpeg", {"X-Mode": mode}); }, "image/jpeg", .92); };
    Z.capture.append(el("h3", {}, "Capture du visage par le terminal"),
      el("div", {}, el("button", {onclick: camera}, "Activer la caméra"), " ", Z.photo, " ", el("label", {}, "ou fichier : ", Z.fichier)),
      Z.video, el("div", {}, Z.toile), el("div", {}, Z.mode, " ", Z.envoyer), Z.estimation);
    page.append(
      el("h2", {}, "Authentification en direct"),
      el("p", {class: "chapeau"}, "L'abonné est identifié par son IMSI, le réseau vérifie sa clé SIM (EPS-AKA réel entre srsUE et Open5GS), puis le visage est envoyé à travers la radio virtuelle jusqu'au serveur."),
      Z.bandeau,
      el("div", {class: "carte"}, el("h3", {}, "Identification de l'abonné"),
        el("p", {class: "note"}, "Information : la photo sert uniquement à cette décision ; elle n'est pas enregistrée. L'IMSI, la décision et la distance sont journalisés sur cette machine. Participation volontaire."),
        el("datalist", {id: "imsis"}, connus), el("label", {}, "IMSI : ", Z.imsi),
        el("label", {}, Z.accord, " J'accepte ces conditions"), el("div", {}, Z.verifier, " ", Z.terminer)),
      Z.alerte, Z.etat, Z.capture, Z.mesures, Z.resultats, Z.schemas, Z.journaux);
    rafraichir(); minuterie = setInterval(rafraichir, 1000);
  }

  function progression(e) {
    const m = e.message || "";
    if (e.phase === "accueil") return {fait: 0};
    if (e.phase === "sim") return m.includes("Attachement") ? {fait: 0, courant: 1} : {fait: 0, courant: 2};
    if (e.phase === "visage") return {fait: 13, courant: 13};
    if (e.phase === "envoi") return {fait: 13, courant: 15};
    if (e.phase === "accepte") return {fait: 18};
    if (m.includes("IMSI inconnu d'Open5GS")) return {fait: 0, echec: 2};
    if (m.includes("AKA") && m.includes("clé")) return {fait: 5, echec: 5};
    if (m.includes("Attach Reject")) return {fait: 3, echec: 3};
    if (m.includes("visage") || m.includes("Visage")) return {fait: 16, echec: 16};
    return {fait: 0};
  }

  async function rafraichir() {
    if (!document.body.contains(Z.etat)) { clearInterval(minuterie); couper(); return; }
    let e; try { e = await (await fetch("/api/etat")).json(); } catch { return alerte("L'interface ne répond plus."); }
    Z.bandeau.hidden = e.direct;
    if (!e.direct) Z.bandeau.textContent = `Mode consultation : le direct est désactivé. ${e.raison}`;
    Z.verifier.hidden = !["accueil", "accepte", "refuse"].includes(e.phase);
    Z.capture.hidden = e.phase !== "visage";
    if (e.phase !== "visage") { couper(); effacer(); }
    Z.envoyer.disabled = !prete || !!e.mesure_en_cours;
    Z.terminer.hidden = !["visage", "accepte", "refuse"].includes(e.phase);
    Z.etat.hidden = !e.message; Z.etat.textContent = `${e.message} · tentatives restantes : ${e.restantes ?? "–"}${e.adresse ? " · adresse IP de l'UE : " + e.adresse : ""}`;
    Z.etat.className = "alerte" + (e.phase === "accepte" ? " ok" : e.phase === "refuse" ? " refus" : "");
    const cle = JSON.stringify([e.phase, e.message, e.mesures, e.mesure_en_cours, e.historique, e.chronologie?.length, e.preuves?.length]);
    if (cle === derniereCle) return; derniereCle = cle;

    const actifs = {accueil: [], sim: ["UE", "eNB", "MME", "HSS"], visage: ["UE", "eNB", "MME", "HSS", "SGWC", "SGWU", "PGWC", "PGWU"],
      envoi: ["UE", "eNB", "SGWU", "PGWU", "APP"], accepte: ["UE", "eNB", "SGWU", "PGWU", "APP"], refuse: []}[e.phase];
    Z.schemas.replaceChildren(figure(schArchitecture(D, {actifs})), figure(schSequence(progression(e))));

    // mesures radio en direct
    const m = e.mesures || {}, blocs = [];
    if (e.direct && ["visage", "accepte"].includes(e.phase)) blocs.push(el("div", {class: "carte"}, el("h3", {}, "Mesures en direct à travers la radio"),
      el("button", {disabled: !!e.mesure_en_cours, onclick: () => poster("/api/mesurer", JSON.stringify({genre: "ping"}))}, "Mesurer le RTT (20 pings)"), " ",
      el("button", {disabled: !!e.mesure_en_cours, onclick: () => poster("/api/mesurer", JSON.stringify({genre: "debit"}))}, "Mesurer le débit (iperf3, ≈ 15 s)"),
      e.mesure_en_cours ? el("p", {class: "note"}, `Mesure en cours : ${e.mesure_en_cours}…`) : null,
      m.erreur ? el("p", {class: "alerte refus"}, m.erreur) : null));
    const figs = [];
    if (m.ping?.temps.length) { const t = m.ping.temps, moy = t.reduce((a, b) => a + b, 0) / t.length;
      figs.push(figure(courbes({titre: "RTT mesuré maintenant (ping UE → passerelle)", sousTitre: `moyenne ${nf(moy)} ms · min ${nf(Math.min(...t))} · max ${nf(Math.max(...t))} · pertes ${nf(m.ping.pertes, 0)} %`,
        categoriel: true, x: t.map((_, i) => i + 1), series: [{nom: "RTT (ms)", couleur: COUL[0], y: t}], yTitre: "ms", xTitre: "ping n°"}), [["ping", "ms"], t.map((v, i) => [i + 1, nf(v)])])); }
    if (m.debit) { const ref = s => D.s1?.synthese.find(x => x.prb === m.debit.prb && x.mesure === s)?.moyenne;
      figs.push(figure(barres({titre: "Débit mesuré maintenant (iperf3, TCP)", sousTitre: `${m.debit.prb} PRB, comparé à la campagne ${D.s1?.campagne ?? ""}`,
        categories: ["Montant", "Descendant"], series: [{nom: "maintenant", couleur: COUL[0], valeurs: [m.debit.montant, m.debit.descendant]},
          {nom: "campagne (moyenne)", couleur: COUL[1], valeurs: [ref("debit_ul"), ref("debit_dl")]}], yTitre: "Mbit/s", dec: 2}))); }
    if (figs.length) blocs.push(el("div", {class: "grille"}, figs));
    Z.mesures.replaceChildren(...blocs);

    // résultats des tentatives de cette exécution
    const h = e.historique || [], res = [];
    if (h.length) {
      const d = h.at(-1);
      const serveur = d.server_ms ?? 0, total = d.t_total_ms ?? 0;
      res.push(el("div", {class: "carte"}, el("h3", {}, "Tentatives de cette session"), tableau(
        ["heure", "mode", "SIM", "visage", "décision", "distance", "octets", "délai total (ms)", "calcul serveur (ms)"],
        h.map(x => [x.heure, x.mode, x.sim_ok ? "valide" : "–", x.face_ok ? "reconnu" : "non", x.accepted ? "AUTORISÉ" : "REFUSÉ", nf(x.distance, 4), nf(x.payload_bytes, 0), nf(total && x.t_total_ms), nf(x.server_ms)]))));
      const figs2 = [];
      if (d.distance !== null && D.bio) figs2.push(figure(histogrammeLFW(D, d.distance)));
      if (total) figs2.push(figure(barres({titre: "Délai de la dernière tentative", sousTitre: `${nf(d.payload_bytes, 0)} octets envoyés`, categories: [d.mode],
        series: [{nom: "calcul serveur", couleur: COUL[1], valeurs: [serveur]}, {nom: "réseau (défi + requête)", couleur: COUL[0], valeurs: [total - serveur]}], empile: true, yTitre: "ms"})));
      res.push(el("div", {class: "grille"}, figs2));
    }
    if (e.chronologie?.length > 1) res.push(el("div", {class: "carte"}, el("h3", {}, "Chronologie réelle de la session"),
      tableau(["t (s)", "durée jusqu'à l'étape suivante (s)", "phase", "message"], e.chronologie.map((c, i, a) => [nf(c.t, 2), a[i + 1] ? nf(a[i + 1].t - c.t, 2) : "–", c.phase, c.message]))));
    Z.resultats.replaceChildren(...res);

    const j = [];
    if (e.preuves?.length) j.push(el("div", {class: "carte"}, el("h3", {}, "Journal réel du terminal (srsUE)"), el("div", {class: "journal"}, e.preuves.join("\n"))));
    if (e.coeur?.length) j.push(el("div", {class: "carte"}, el("h3", {}, "Journal réel du cœur (MME / HSS)"), el("div", {class: "journal"}, e.coeur.join("\n"))));
    Z.journaux.replaceChildren(...j);
  }
  return {monter};
})();
