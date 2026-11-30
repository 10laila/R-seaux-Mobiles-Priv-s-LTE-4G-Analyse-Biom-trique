/*
 * Scénario 3 : montée en charge de l'authentification biométrique sur LTE (NS-3 / LENA).
 * Portage C++ de lena_auth_load.py (les bindings Python de NS-3 sont désactivés).
 *
 * Chaque UE envoie, quasi en même temps (étalement de 10 ms), une requête de "taille"
 * octets en UDP vers un serveur placé derrière le PGW. Seul le transfert montant est
 * simulé : ni AKA, ni calcul biométrique, ni retransmission applicative.
 *
 *  délai d'authentification = dernier paquet reçu - premier paquet émis (par UE)
 *  succès                   = tous les paquets reçus ET délai <= delaiMax
 */
#include "ns3/applications-module.h"
#include "ns3/core-module.h"
#include "ns3/flow-monitor-module.h"
#include "ns3/internet-module.h"
#include "ns3/lte-module.h"
#include "ns3/mobility-module.h"
#include "ns3/network-module.h"
#include "ns3/point-to-point-module.h"

#include <algorithm>
#include <cmath>
#include <cstdio>

using namespace ns3;

int
main(int argc, char* argv[])
{
    uint32_t ues = 4;
    uint32_t rb = 50;
    uint32_t taille = 512;
    uint32_t run = 1;
    uint32_t graine = 12345;
    double delaiMax = 1000.0;
    double rayon = 300.0;
    std::string trafic = "template";

    CommandLine cmd(__FILE__);
    cmd.AddValue("ues", "Nombre d'UE", ues);
    cmd.AddValue("rb", "Blocs de ressources : 25, 50 ou 100", rb);
    cmd.AddValue("trafic", "Nom du type de requete", trafic);
    cmd.AddValue("taille", "Taille de la requete en octets", taille);
    cmd.AddValue("run", "Numero de repetition", run);
    cmd.AddValue("graine", "Graine aleatoire", graine);
    cmd.AddValue("delaiMax", "Delai maximal pour un succes (ms)", delaiMax);
    cmd.AddValue("rayon", "Distance maximale UE-eNB (m)", rayon);
    cmd.Parse(argc, argv);

    const uint32_t nPaquets = (taille + 999) / 1000;
    const uint32_t taillePaquet = std::max<uint32_t>(12, (taille + nPaquets - 1) / nPaquets);
    const double debut = 1.0;
    const double duree = 6.0;

    RngSeedManager::SetSeed(graine);
    RngSeedManager::SetRun(run);

    Config::SetDefault("ns3::LteEnbNetDevice::UlBandwidth", UintegerValue(rb));
    Config::SetDefault("ns3::LteEnbNetDevice::DlBandwidth", UintegerValue(rb));
    Config::SetDefault("ns3::LteEnbRrc::SrsPeriodicity", UintegerValue(160));
    Config::SetDefault("ns3::LteHelper::UseIdealRrc", BooleanValue(true));
    // Tampon RLC UM agrandi : sinon une image envoyee en rafale deborde le tampon par defaut
    Config::SetDefault("ns3::LteRlcUm::MaxTxBufferSize", UintegerValue(512 * 1024));
    Config::SetDefault("ns3::LteEnbPhy::TxPower", DoubleValue(30.0));
    Config::SetDefault("ns3::LteUePhy::TxPower", DoubleValue(23.0));

    Ptr<LteHelper> lte = CreateObject<LteHelper>();
    Ptr<PointToPointEpcHelper> epc = CreateObject<PointToPointEpcHelper>();
    lte->SetEpcHelper(epc);
    lte->SetSchedulerType("ns3::PfFfMacScheduler");
    lte->SetPathlossModelType(TypeId::LookupByName("ns3::FriisPropagationLossModel"));
    Ptr<Node> pgw = epc->GetPgwNode();

    NodeContainer distant;
    distant.Create(1);
    Ptr<Node> serveur = distant.Get(0);
    InternetStackHelper internet;
    internet.Install(distant);
    PointToPointHelper p2p;
    p2p.SetDeviceAttribute("DataRate", StringValue("1Gbps"));
    p2p.SetChannelAttribute("Delay", StringValue("2ms"));
    NetDeviceContainer liens = p2p.Install(pgw, serveur);
    Ipv4AddressHelper ipv4;
    ipv4.SetBase("1.0.0.0", "255.0.0.0");
    Ipv4InterfaceContainer adresses = ipv4.Assign(liens);
    Ipv4StaticRoutingHelper routage;
    routage.GetStaticRouting(serveur->GetObject<Ipv4>())
        ->AddNetworkRouteTo(Ipv4Address("7.0.0.0"), Ipv4Mask("255.0.0.0"), 1);

    NodeContainer enbs;
    enbs.Create(1);
    NodeContainer terminaux;
    terminaux.Create(ues);

    MobilityHelper mobilite;
    mobilite.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    mobilite.Install(enbs);
    Ptr<RandomDiscPositionAllocator> disque = CreateObject<RandomDiscPositionAllocator>();
    disque->SetAttribute("Rho",
                         StringValue("ns3::UniformRandomVariable[Min=20|Max=" +
                                     std::to_string(rayon) + "]"));
    mobilite.SetPositionAllocator(disque);
    mobilite.Install(terminaux);

    NetDeviceContainer enbDev = lte->InstallEnbDevice(enbs);
    NetDeviceContainer ueDev = lte->InstallUeDevice(terminaux);
    internet.Install(terminaux);
    epc->AssignUeIpv4Address(ueDev);
    for (uint32_t i = 0; i < ues; ++i)
    {
        routage.GetStaticRouting(terminaux.Get(i)->GetObject<Ipv4>())
            ->SetDefaultRoute(epc->GetUeDefaultGatewayAddress(), 1);
    }
    lte->Attach(ueDev, enbDev.Get(0));

    Ptr<UniformRandomVariable> alea = CreateObject<UniformRandomVariable>();
    for (uint32_t i = 0; i < ues; ++i)
    {
        uint16_t port = 9000 + i;
        UdpServerHelper puits(port);
        ApplicationContainer s = puits.Install(serveur);
        s.Start(Seconds(0.5));
        s.Stop(Seconds(duree));
        UdpClientHelper client(adresses.GetAddress(1), port);
        client.SetAttribute("MaxPackets", UintegerValue(nPaquets));
        client.SetAttribute("Interval", TimeValue(MicroSeconds(100)));
        client.SetAttribute("PacketSize", UintegerValue(taillePaquet));
        ApplicationContainer c = client.Install(terminaux.Get(i));
        c.Start(Seconds(debut + alea->GetValue(0, 0.010)));
        c.Stop(Seconds(duree));
    }

    FlowMonitorHelper aide;
    aide.Install(terminaux);
    aide.Install(distant);
    Ptr<FlowMonitor> moniteur = aide.GetMonitor();
    Simulator::Stop(Seconds(duree));
    Simulator::Run();
    moniteur->CheckForLostPackets();

    uint64_t emis = 0;
    uint64_t recus = 0;
    uint64_t octets = 0;
    uint32_t flux = 0;
    uint32_t succes = 0;
    uint32_t fluxGigue = 0;
    double sommeDelai = 0;
    double maxDelai = 0;
    double sommePaquet = 0;
    double sommeGigue = 0;
    for (const auto& kv : moniteur->GetFlowStats())
    {
        const FlowMonitor::FlowStats& f = kv.second;
        if (f.txPackets == 0)
        {
            continue;
        }
        emis += f.txPackets;
        recus += f.rxPackets;
        octets += f.rxBytes;
        if (f.rxPackets == 0)
        {
            continue;
        }
        double delai = (f.timeLastRxPacket - f.timeFirstTxPacket).GetSeconds() * 1000;
        ++flux;
        sommeDelai += delai;
        maxDelai = std::max(maxDelai, delai);
        sommePaquet += f.delaySum.GetSeconds() / f.rxPackets * 1000;
        if (f.rxPackets > 1)
        {
            sommeGigue += f.jitterSum.GetSeconds() / (f.rxPackets - 1) * 1000;
            ++fluxGigue;
        }
        if (f.rxPackets == nPaquets && delai <= delaiMax)
        {
            ++succes;
        }
    }
    Simulator::Destroy();

    const double nan = std::nan("");
    // trafic,taille,prb,n_ue,run,graine,flux,delai_moyen,delai_max,delai_paquet,gigue,pertes,debit,succes
    std::printf("%s,%u,%u,%u,%u,%u,%u,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f\n",
                trafic.c_str(), taille, rb, ues, run, graine, flux,
                flux ? sommeDelai / flux : nan,
                flux ? maxDelai : nan,
                flux ? sommePaquet / flux : nan,
                fluxGigue ? sommeGigue / fluxGigue : nan,
                emis ? 100.0 * (emis - recus) / emis : nan,
                flux ? octets * 8 / (maxDelai / 1000) / 1e6 : nan,
                100.0 * succes / ues);
    return 0;
}
