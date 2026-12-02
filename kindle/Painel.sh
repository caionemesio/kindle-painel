#!/bin/sh
# Name: Painel
# Author: Caio
#
# Scriptlet: copie para a pasta documents do Kindle e toque em "Painel" na biblioteca.
# Baixa o fundo a cada 30 min e desenha o relógio a cada minuto.
# Para sair: segure o botão liga/desliga e reinicie o Kindle.
URL="https://caionemesio.github.io/kindle-painel"
D=/mnt/us/painel

# roda em segundo plano, desligado de quem abriu o script, para sobreviver ao fim da interface
[ "$1" = bg ] || { mkdir -p "$D"; nohup sh "$0" bg > "$D/log.txt" 2>&1 & exit 0; }
trap '' HUP TERM

lipc-set-prop com.lab126.powerd preventScreenSaver 1
stop lab126_gui 2>/dev/null   # desliga a interface do Kindle: o ghost touch deixa de fazer efeito
sleep 3

ultimo=0
anterior=""
while true; do
  if [ $(( $(date +%s) - ultimo )) -ge 1800 ]; then
    for f in kindle.png d0.png d1.png d2.png d3.png d4.png d5.png d6.png d7.png d8.png d9.png dp.png pos.txt; do
      curl -sf -o "$D/$f.tmp" "$URL/$f" && mv "$D/$f.tmp" "$D/$f"
    done
    eips -c
    eips -f -g "$D/kindle.png"   # -f = atualização completa, limpa o "fantasma" do e-ink
    ultimo=$(date +%s)
    anterior=""
  fi

  # ponytail: fuso fixo UTC-3 (Recife não tem horário de verão). Relógio errado? confira a hora do Kindle com `date`.
  hora=$(TZ=UTC+3 date +%H%M)
  if [ "$hora" != "$anterior" ]; then
    # a cada 5 min redesenha o fundo (sem piscar): se o Kindle limpar a tela (ex.: tirar o carregador), volta sozinho
    [ $(( $(date +%s) / 60 % 5 )) -eq 0 ] && eips -g "$D/kindle.png"
    # pos.txt (gerado pelo gerar.py) = "x y" dos 5 espaços H H : M M, já na tela girada
    set -- $(cat "$D/pos.txt")
    eips -g "$D/d$(echo $hora | cut -c1).png" -x $1 -y $2
    eips -g "$D/d$(echo $hora | cut -c2).png" -x $3 -y $4
    eips -g "$D/dp.png"                       -x $5 -y $6
    eips -g "$D/d$(echo $hora | cut -c3).png" -x $7 -y $8
    eips -g "$D/d$(echo $hora | cut -c4).png" -x $9 -y ${10}
    anterior=$hora
  fi
  sleep 10
done
