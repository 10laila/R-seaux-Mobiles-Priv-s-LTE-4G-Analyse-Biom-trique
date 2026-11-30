#!/bin/bash
# Scénario 3 (partie radio) — balayage NS-3 LENA :
#   mode {template, image} x bande {5,10,20 MHz} x UE {1,2,4,8,16,32} x 5 répétitions
# Usage : ./run_ns3_sweep.sh   (≈ 1 h sur 2 cœurs ; P=nb de simulations en parallèle)
cd "$(dirname "$0")"; mkdir -p ../results
P=${P:-$(nproc)}; OUT=../results/scenario3_ns3.csv
python3 lena_auth_load.py --header --ues 1 --rb 25 --run 99 2>/dev/null | head -1 > $OUT
for m in template image; do for rb in 25 50 100; do for n in 1 2 4 8 16 32; do for r in 1 2 3 4 5; do
  echo "--mode $m --rb $rb --ues $n --run $r"; done; done; done; done |
  xargs -P $P -L 1 sh -c 'python3 lena_auth_load.py $0 "$@" 2>/dev/null | grep -v runStatic' >> $OUT
echo "$(($(wc -l < $OUT) - 1)) simulations -> $OUT"
