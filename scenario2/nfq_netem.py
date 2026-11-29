#!/usr/bin/env python3
"""
Émulateur réseau en espace utilisateur (remplaçant de tc-netem quand le noyau
n'a pas le module sch_netem, p.ex. certains noyaux WSL2/VM).

Les paquets dirigés vers la file NFQUEUE (iptables -j NFQUEUE --queue-num Q) sont :
  - supprimés avec la probabilité --loss (en %),
  - retardés de --delay ms ± --jitter ms (loi normale tronquée à 0).
Le débit est limité séparément par une qdisc tbf du noyau.

Usage : python3 nfq_netem.py --queue 1 --delay 100 --jitter 20 --loss 0
"""
import argparse, heapq, random, threading, time
from netfilterqueue import NetfilterQueue

ap = argparse.ArgumentParser()
ap.add_argument("--queue", type=int, default=1)
ap.add_argument("--delay", type=float, default=0.0)
ap.add_argument("--jitter", type=float, default=0.0)
ap.add_argument("--loss", type=float, default=0.0)
ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args()
rng = random.Random(a.seed)

heap, cv, seq = [], threading.Condition(), 0


def releaser():
    while True:
        with cv:
            while not heap:
                cv.wait()
            due, _, pkt = heap[0]
            now = time.monotonic()
            if due > now:
                cv.wait(due - now)
                continue
            heapq.heappop(heap)
        pkt.accept()


def handle(pkt):
    global seq
    if a.loss and rng.random() * 100 < a.loss:
        pkt.drop(); return
    d = max(0.0, rng.gauss(a.delay, a.jitter)) if a.jitter else a.delay
    if d <= 0:
        pkt.accept(); return
    pkt.retain()
    with cv:
        seq += 1
        heapq.heappush(heap, (time.monotonic() + d / 1000, seq, pkt))
        cv.notify()


threading.Thread(target=releaser, daemon=True).start()
q = NetfilterQueue(); q.bind(a.queue, handle)
try:
    q.run()
finally:
    q.unbind()
