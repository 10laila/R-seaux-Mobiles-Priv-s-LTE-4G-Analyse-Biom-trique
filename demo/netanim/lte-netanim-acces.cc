/*
 * ILLUSTRATION NetAnim du controle d'acces (4 cas).
 *
 * NS-3 ne realise AUCUNE authentification : ni AKA, ni comparaison de visage. Les verdicts
 * sont ceux mesures sur la chaine reelle (results/demo/*.csv), passes en parametres par
 * scripts/netanim_acces.py, puis affiches avec des couleurs et des etiquettes.
 *
 * Seul le transport de paquets UDP est simule : un cas accepte par le reseau envoie des
 * paquets vers le serveur et recoit une reponse ; un cas refuse par le reseau n'a pas
 * d'interface LTE et n'envoie rien. Le HSS est un noeud dessine, sans trafic.
 *
 * Les tailles, nombres et instants des paquets sont choisis pour la lisibilite :
 * ce ne sont pas des mesures.
 */
#include "ns3/animation-interface.h"
#include "ns3/applications-module.h"
#include "ns3/core-module.h"
#include "ns3/internet-module.h"
#include "ns3/lte-module.h"
#include "ns3/mobility-module.h"
#include "ns3/network-module.h"
#include "ns3/point-to-point-module.h"

#include <iostream>

using namespace ns3;

namespace
{
struct Couleur
{
    uint8_t r, v, b;
};

const Couleur ATTENTE{150, 150, 150};
const Couleur EN_COURS{240, 200, 0};
const Couleur ACCEPTE{30, 160, 60};
const Couleur REFUSE{210, 40, 40};

const uint32_t N_CAS = 4;
const char* NOMS[N_CAS] = {"autorise", "imposteur", "mauvaise_cle", "imsi_inconnu"};
const char* TITRES[N_CAS] = {"bon abonne, bon visage",
                             "bon abonne, autre visage",
                             "cle SIM fausse",
                             "IMSI inconnu"};

/* Change l'etiquette et la couleur d'un noeud a l'instant t de l'animation. */
void
Afficher(AnimationInterface& anim, double t, Ptr<Node> noeud, std::string texte, Couleur c)
{
    Simulator::Schedule(Seconds(t), [&anim, noeud, texte, c]() {
        anim.UpdateNodeDescription(noeud, texte);
        anim.UpdateNodeColor(noeud, c.r, c.v, c.b);
    });
}
} // namespace

int
main(int argc, char* argv[])
{
    std::string verdicts[N_CAS];
    std::string distances[N_CAS];
    std::string source = "inconnue";
    std::string sortie = "netanim_acces.xml";

    CommandLine cmd(__FILE__);
    for (uint32_t i = 0; i < N_CAS; ++i)
    {
        cmd.AddValue(std::string("verdict_") + NOMS[i], "Verdict mesure", verdicts[i]);
        cmd.AddValue(std::string("distance_") + NOMS[i], "Distance mesuree", distances[i]);
    }
    cmd.AddValue("source", "Campagne de demonstration d'origine", source);
    cmd.AddValue("sortie", "Fichier XML pour NetAnim", sortie);
    cmd.Parse(argc, argv);

    for (uint32_t i = 0; i < N_CAS; ++i)
    {
        NS_ABORT_MSG_UNLESS(verdicts[i] == "AUTORISE" || verdicts[i] == "REFUSE_BIOMETRIE" ||
                                verdicts[i] == "REFUSE_RESEAU",
                            "Verdict manquant ou inconnu pour le cas " << NOMS[i]);
    }

    Ptr<PointToPointEpcHelper> epc = CreateObject<PointToPointEpcHelper>();
    Ptr<LteHelper> lte = CreateObject<LteHelper>();
    lte->SetEpcHelper(epc);

    Ptr<Node> pgw = epc->GetPgwNode();
    Ptr<Node> sgw = epc->GetSgwNode();
    Ptr<Node> mme = NodeList::GetNode(sgw->GetId() + 1);

    NodeContainer enb;
    enb.Create(1);
    NodeContainer ues;
    ues.Create(N_CAS);
    NodeContainer autres; // serveur, HSS dessine, bandeau
    autres.Create(3);
    Ptr<Node> serveur = autres.Get(0);
    Ptr<Node> hss = autres.Get(1);
    Ptr<Node> bandeau = autres.Get(2);

    MobilityHelper mobilite;
    mobilite.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    auto placer = [&mobilite](Ptr<Node> n, double x, double y) {
        mobilite.Install(n);
        n->GetObject<MobilityModel>()->SetPosition(Vector(x, y, 0.0));
    };
    placer(bandeau, 30, 0);
    for (uint32_t i = 0; i < N_CAS; ++i)
    {
        placer(ues.Get(i), 30, 70 + 70.0 * i);
    }
    placer(enb.Get(0), 250, 175);
    placer(sgw, 360, 175);
    placer(pgw, 470, 175);
    placer(serveur, 590, 175);
    placer(mme, 360, 80);
    placer(hss, 470, 80);

    InternetStackHelper internet;
    internet.Install(serveur);
    PointToPointHelper p2p;
    p2p.SetDeviceAttribute("DataRate", StringValue("1Gbps"));
    p2p.SetChannelAttribute("Delay", StringValue("2ms"));
    NetDeviceContainer lien = p2p.Install(pgw, serveur);
    Ipv4AddressHelper ipv4;
    ipv4.SetBase("1.0.0.0", "255.0.0.0");
    Ipv4Address adresseServeur = ipv4.Assign(lien).GetAddress(1);
    Ipv4StaticRoutingHelper routage;
    routage.GetStaticRouting(serveur->GetObject<Ipv4>())
        ->AddNetworkRouteTo(Ipv4Address("7.0.0.0"), Ipv4Mask("255.0.0.0"), 1);

    // Seuls les cas acceptes par le reseau recoivent une interface LTE
    NodeContainer attaches;
    for (uint32_t i = 0; i < N_CAS; ++i)
    {
        if (verdicts[i] != "REFUSE_RESEAU")
        {
            attaches.Add(ues.Get(i));
        }
    }
    NetDeviceContainer enbDev = lte->InstallEnbDevice(enb);
    NetDeviceContainer ueDev = lte->InstallUeDevice(attaches);
    internet.Install(attaches);
    Ipv4InterfaceContainer adressesUe = epc->AssignUeIpv4Address(ueDev);
    for (uint32_t k = 0; k < attaches.GetN(); ++k)
    {
        routage.GetStaticRouting(attaches.Get(k)->GetObject<Ipv4>())
            ->SetDefaultRoute(epc->GetUeDefaultGatewayAddress(), 1);
    }
    if (attaches.GetN() > 0)
    {
        lte->Attach(ueDev, enbDev.Get(0));
    }

    // Un cas toutes les 3 secondes
    const double premier = 1.0;
    const double pas = 3.0;
    const double fin = premier + N_CAS * pas + 1.0;

    auto envoyer = [fin](Ptr<Node> de, Ptr<Node> vers, Ipv4Address adresse, uint16_t port,
                         uint32_t nombre, uint32_t octets, double t) {
        UdpServerHelper puits(port);
        ApplicationContainer s = puits.Install(vers);
        s.Start(Seconds(0.5));
        s.Stop(Seconds(fin));
        UdpClientHelper client(adresse, port);
        client.SetAttribute("MaxPackets", UintegerValue(nombre));
        client.SetAttribute("Interval", TimeValue(MilliSeconds(100)));
        client.SetAttribute("PacketSize", UintegerValue(octets));
        ApplicationContainer c = client.Install(de);
        c.Start(Seconds(t));
        c.Stop(Seconds(fin));
        return DynamicCast<UdpServer>(s.Get(0));
    };

    std::vector<Ptr<UdpServer>> recus(N_CAS);
    uint32_t k = 0;
    for (uint32_t i = 0; i < N_CAS; ++i)
    {
        if (verdicts[i] == "REFUSE_RESEAU")
        {
            continue;
        }
        const double t = premier + i * pas;
        recus[i] = envoyer(ues.Get(i), serveur, adresseServeur, 9000 + i, 8, 500, t + 0.4);
        envoyer(serveur, ues.Get(i), adressesUe.GetAddress(k), 9100 + i, 2, 64, t + 1.7);
        ++k;
    }

    AnimationInterface anim(sortie);
    anim.EnablePacketMetadata(true);
    anim.SetStopTime(Seconds(fin));

    for (uint32_t n = 0; n < NodeList::GetNNodes(); ++n)
    {
        anim.UpdateNodeSize(n, 12, 12);
    }

    auto fixe = [&anim](Ptr<Node> n, std::string texte, Couleur c) {
        anim.UpdateNodeDescription(n, texte);
        anim.UpdateNodeColor(n, c.r, c.v, c.b);
    };
    fixe(bandeau, "ILLUSTRATION - verdicts rejoues de " + source, {0, 0, 0});
    fixe(enb.Get(0), "eNodeB", {40, 90, 200});
    fixe(sgw, "SGW", {140, 70, 190});
    fixe(pgw, "PGW", {230, 150, 30});
    fixe(mme, "MME", {110, 110, 110});
    fixe(hss, "HSS (dessin)", {110, 110, 110});
    fixe(serveur, "Serveur visage", {0, 140, 150});

    for (uint32_t i = 0; i < N_CAS; ++i)
    {
        Ptr<Node> ue = ues.Get(i);
        const std::string nom = "Cas " + std::to_string(i + 1) + " " + TITRES[i];
        const double t = premier + i * pas;
        fixe(ue, nom, ATTENTE);
        if (verdicts[i] == "REFUSE_RESEAU")
        {
            Afficher(anim, t, ue, nom + " : demande d'attachement", EN_COURS);
            Afficher(anim, t + 0.8, hss, "HSS (dessin) : refus cas " + std::to_string(i + 1),
                     REFUSE);
            Afficher(anim, t + 1.2, ue, "Cas " + std::to_string(i + 1) + " REFUSE reseau (" +
                                            TITRES[i] + ")",
                     REFUSE);
            Afficher(anim, t + 2.6, hss, "HSS (dessin)", {110, 110, 110});
        }
        else
        {
            const bool ok = verdicts[i] == "AUTORISE";
            Afficher(anim, t, ue, nom + " : SIM acceptee, envoi photo", EN_COURS);
            Afficher(anim, t + 2.0, ue,
                     "Cas " + std::to_string(i + 1) +
                         (ok ? " AUTORISE (distance " : " REFUSE visage (distance ") +
                         distances[i] + ")",
                     ok ? ACCEPTE : REFUSE);
        }
    }

    Simulator::Stop(Seconds(fin));
    Simulator::Run();

    for (uint32_t i = 0; i < N_CAS; ++i)
    {
        std::cout << NOMS[i] << " : " << verdicts[i] << ", paquets recus par le serveur : "
                  << (recus[i] ? recus[i]->GetReceived() : 0) << std::endl;
    }
    Simulator::Destroy();
    return 0;
}
