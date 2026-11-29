#!/usr/bin/env python3
"""
Scénario 3 — Montée en charge de l'authentification biométrique sur LTE (NS-3 / LENA).

Chaque UE envoie, au même instant (± jitter aléatoire), une requête d'authentification
en uplink vers un serveur placé derrière le PGW :
  - mode "template" : vecteur 128-D float64 + en-tête SIM  ~ 1 200 octets
  - mode "image"    : visage JPEG 250x250 qualité 75        ~ 20 000 octets
La requête est segmentée en paquets UDP de 1 000 octets. FlowMonitor mesure, par UE :
  délai de complétion = (dernier paquet reçu) - (premier paquet émis),
  délai moyen par paquet, gigue, pertes, débit.

Usage : python3 lena_auth_load.py --ues 8 --rb 50 --mode image --run 1
Sortie : une ligne CSV sur stdout (agrégat de la simulation).
"""
import argparse, math, sys
from ns import ns

p = argparse.ArgumentParser()
p.add_argument("--ues", type=int, default=4)
p.add_argument("--rb", type=int, default=50, help="25=5 MHz, 50=10 MHz, 100=20 MHz")
p.add_argument("--mode", choices=["template", "image"], default="template")
p.add_argument("--run", type=int, default=1)
p.add_argument("--dist", type=float, default=300.0, help="rayon max UE-eNB (m)")
p.add_argument("--header", action="store_true")
a = p.parse_args()

PAYLOAD = {"template": 1200, "image": 20000}[a.mode]
PKT = 1000
NPKT = math.ceil(PAYLOAD / PKT)
START = 1.0          # s : instant de l'authentification
SIMTIME = 4.0

ns.RngSeedManager.SetSeed(12345)
ns.RngSeedManager.SetRun(a.run)

ns.Config.SetDefault("ns3::LteEnbNetDevice::UlBandwidth", ns.UintegerValue(a.rb))
ns.Config.SetDefault("ns3::LteEnbNetDevice::DlBandwidth", ns.UintegerValue(a.rb))
ns.Config.SetDefault("ns3::LteEnbRrc::SrsPeriodicity", ns.UintegerValue(80))
ns.Config.SetDefault("ns3::LteHelper::UseIdealRrc", ns.BooleanValue(True))
# Tampon RLC UM agrandi (défaut 10 kB) : sinon une image de 20 kB envoyée en rafale déborde le tampon
ns.Config.SetDefault("ns3::LteRlcUm::MaxTxBufferSize", ns.UintegerValue(512 * 1024))
ns.Config.SetDefault("ns3::LteEnbPhy::TxPower", ns.DoubleValue(30.0))
ns.Config.SetDefault("ns3::LteUePhy::TxPower", ns.DoubleValue(23.0))

lte = ns.CreateObject[ns.LteHelper]()
epc = ns.CreateObject[ns.PointToPointEpcHelper]()
lte.SetEpcHelper(epc)
lte.SetSchedulerType("ns3::PfFfMacScheduler")
lte.SetAttribute("PathlossModel", ns.StringValue("ns3::FriisPropagationLossModel"))
pgw = epc.GetPgwNode()

# Serveur d'authentification (remote host) relié au PGW par un lien 1 Gb/s, 2 ms
remote = ns.NodeContainer(); remote.Create(1)
host = remote.Get(0)
inet = ns.InternetStackHelper(); inet.Install(remote)
p2p = ns.PointToPointHelper()
p2p.SetDeviceAttribute("DataRate", ns.StringValue("1Gbps"))
p2p.SetChannelAttribute("Delay", ns.StringValue("2ms"))
devs = p2p.Install(pgw, host)
ipv4h = ns.Ipv4AddressHelper()
ipv4h.SetBase(ns.Ipv4Address("1.0.0.0"), ns.Ipv4Mask("255.0.0.0"))
ifs = ipv4h.Assign(devs)
hostAddr = ifs.GetAddress(1)
rh = ns.Ipv4StaticRoutingHelper()
hostRt = rh.GetStaticRouting(host.GetObject[ns.Ipv4]())
hostRt.AddNetworkRouteTo(ns.Ipv4Address("7.0.0.0"), ns.Ipv4Mask("255.0.0.0"), 1)

enbs = ns.NodeContainer(); enbs.Create(1)
ues = ns.NodeContainer(); ues.Create(a.ues)

mob = ns.MobilityHelper()
mob.SetMobilityModel("ns3::ConstantPositionMobilityModel")
mob.Install(enbs)
alloc = ns.CreateObject[ns.RandomDiscPositionAllocator]()
alloc.SetAttribute("Rho", ns.StringValue(f"ns3::UniformRandomVariable[Min=20|Max={a.dist}]"))
mob.SetPositionAllocator(alloc)
mob.Install(ues)

enbDevs = lte.InstallEnbDevice(enbs)
ueDevs = lte.InstallUeDevice(ues)
inet.Install(ues)
ueIfs = epc.AssignUeIpv4Address(ueDevs)
for i in range(a.ues):
    r = rh.GetStaticRouting(ues.Get(i).GetObject[ns.Ipv4]())
    r.SetDefaultRoute(epc.GetUeDefaultGatewayAddress(), 1)
lte.Attach(ueDevs, enbDevs.Get(0))

uv = ns.CreateObject[ns.UniformRandomVariable]()
port0 = 9000
for i in range(a.ues):
    port = port0 + i
    sink = ns.UdpServerHelper(port)
    sa = sink.Install(host); sa.Start(ns.Seconds(0.5)); sa.Stop(ns.Seconds(SIMTIME))
    cl = ns.UdpClientHelper(hostAddr.ConvertTo(), port)
    cl.SetAttribute("MaxPackets", ns.UintegerValue(NPKT))
    cl.SetAttribute("Interval", ns.TimeValue(ns.MicroSeconds(100)))
    cl.SetAttribute("PacketSize", ns.UintegerValue(PKT))
    ca = cl.Install(ues.Get(i))
    ca.Start(ns.Seconds(START + uv.GetValue(0, 0.010)))   # authentifications quasi simultanées
    ca.Stop(ns.Seconds(SIMTIME))

fmh = ns.FlowMonitorHelper()
fmh.Install(ues)
fmh.Install(remote)
mon = fmh.GetMonitor()
ns.Simulator.Stop(ns.Seconds(SIMTIME))
ns.Simulator.Run()

mon.CheckForLostPackets()
stats = mon.GetFlowStats()
comp, dly, jit, txp, rxp, rxb = [], [], [], 0, 0, 0
for kv in stats:
    s = kv.second
    if s.txPackets == 0:
        continue
    txp += s.txPackets; rxp += s.rxPackets; rxb += s.rxBytes
    if s.rxPackets > 0:
        comp.append((s.timeLastRxPacket.GetSeconds() - s.timeFirstTxPacket.GetSeconds()) * 1000)
        dly.append(s.delaySum.GetSeconds() / s.rxPackets * 1000)
        if s.rxPackets > 1:
            jit.append(s.jitterSum.GetSeconds() / (s.rxPackets - 1) * 1000)
ns.Simulator.Destroy()

loss = 100.0 * (txp - rxp) / txp if txp else float("nan")
mean = lambda v: sum(v) / len(v) if v else float("nan")
span = max(comp) / 1000 if comp else float("nan")
thr = rxb * 8 / span / 1e6 if comp else float("nan")   # débit agrégé pendant la rafale
bw = {25: 5, 50: 10, 100: 20}.get(a.rb, a.rb)
if a.header:
    print("mode,bw_mhz,n_ue,run,flows,mean_completion_ms,max_completion_ms,mean_pkt_delay_ms,mean_jitter_ms,loss_pct,burst_thr_mbps")
print(f"{a.mode},{bw},{a.ues},{a.run},{len(comp)},{mean(comp):.3f},{max(comp) if comp else float('nan'):.3f},"
      f"{mean(dly):.3f},{mean(jit):.3f},{loss:.3f},{thr:.3f}")
