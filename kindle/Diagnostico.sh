#!/bin/sh
# Name: Diagnostico toque
# Author: Caio
#
# Grava os eventos de toque e de botões por ~4 min para analisar o ghost touch.
# Resultado em /mnt/us/diag (pasta "diag" no Kindle pelo USB). Ao terminar, reinicie o Kindle.
D=/mnt/us/diag
[ "$1" = bg ] || { mkdir -p "$D"; nohup sh "$0" bg > "$D/log.txt" 2>&1 & exit 0; }
trap '' HUP TERM

cat /proc/bus/input/devices > "$D/devices.txt"
lipc-set-prop com.lab126.powerd preventScreenSaver 1
stop lab126_gui 2>/dev/null   # com a interface parada, nenhum toque faz nada: só gravamos
sleep 3
eips -c

PIDS=""
for e in /dev/input/event*; do
  cat "$e" > "$D/$(basename "$e").bin" &
  PIDS="$PIDS $!"
done

fase() { echo "$1 $(date +%s)" >> "$D/fases.txt"; }

# estado do powerd a cada segundo: mostra se o botão põe o Kindle para dormir
( while true; do echo "$(date +%s) $(lipc-get-prop com.lab126.powerd state 2>&1)" >> "$D/power.txt"; sleep 1; done ) &
PIDS="$PIDS $!"

fase repouso
eips 2 4 "DIAGNOSTICO 1/3: NAO TOQUE EM NADA (3 min)"
sleep 180

fase botao
eips 2 7 "2/3: aperte o botao liga/desliga 2x rapido."
eips 2 8 "    Espere 10 s e repita. (60 s)"
sleep 60

fase toque
eips 2 11 "3/3: toque 3 vezes no CENTRO da tela (30 s)"
sleep 30

fase fim
kill $PIDS 2>/dev/null
sync
eips 2 14 "FIM. Reinicie o Kindle e conecte no Mac."
