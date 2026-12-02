#!/bin/sh
# Name: Painel
# Author: Caio
#
# Scriptlet: copie para a pasta documents do Kindle e toque em "Painel" na biblioteca.
# Baixa o painel a cada 30 min, desenha o relógio a cada minuto e roda o pomodoro:
# 2 apertos rápidos no botão liga/desliga iniciam/param (foco e pausa em ciclo).
# Para sair: segure o botão liga/desliga e reinicie o Kindle.
URL="https://caionemesio.github.io/kindle-painel"
D=/mnt/us/painel

# card do pomodoro a mostrar. $1 = início (epoch) ou vazio se parado, $2 = agora (epoch)
pomo_estado() {
  [ -n "$1" ] || { echo p_idle; return; }
  m=$(( ($2 - $1) / 60 % (FOCO + PAUSA) ))
  if [ $m -lt $FOCO ]; then echo p_foco_$((FOCO - m)); else echo p_pausa_$((FOCO + PAUSA - m)); fi
}
# dois apertos com até 0,6 s entre eles ($1 e $2 em centésimos de segundo)
duplo() { [ $(( $2 - $1 )) -le 60 ]; }

if [ "$1" = teste ]; then  # sh Painel.sh teste  (roda no Mac também)
  FOCO=25 PAUSA=5
  [ "$(pomo_estado "" 100)" = p_idle ] || exit 1
  [ "$(pomo_estado 0 0)" = p_foco_25 ] || exit 1
  [ "$(pomo_estado 0 $((24 * 60 + 59)))" = p_foco_1 ] || exit 1
  [ "$(pomo_estado 0 $((25 * 60)))" = p_pausa_5 ] || exit 1
  [ "$(pomo_estado 0 $((29 * 60 + 59)))" = p_pausa_1 ] || exit 1
  [ "$(pomo_estado 0 $((30 * 60)))" = p_foco_25 ] || exit 1
  duplo 1000 1030 && ! duplo 1000 1100 && ! duplo -1000 20 || exit 1
  echo ok; exit 0
fi

# roda em segundo plano, desligado de quem abriu o script, para sobreviver ao fim da interface
[ "$1" = bg ] || { mkdir -p "$D"; nohup sh "$0" bg > "$D/log.txt" 2>&1 & exit 0; }
trap '' HUP TERM

lipc-set-prop com.lab126.powerd preventScreenSaver 1
stop lab126_gui 2>/dev/null   # desliga a interface do Kindle: o ghost touch deixa de fazer efeito
sleep 3
rm -f "$D/pomo"               # pomodoro sempre começa parado
command -v hexdump > /dev/null || echo "sem hexdump: o botão do pomodoro não vai funcionar"

# Leitor do botão liga/desliga (event0 = bd71828-pwrkey no Kindle 11). Com a interface parada
# o botão não põe o Kindle para dormir (testado com o Diagnostico.sh).
(
  exec 3< /dev/input/event0   # aberto o tempo todo: nenhum aperto se perde entre leituras
  ult=-1000
  while true; do
    # 1 evento = 16 bytes: tempo(8) tipo(2) código(2) valor(4); no hexdump -C: tipo=${10}, valor=${14}
    set -- $(dd bs=16 count=1 <&3 2>/dev/null | hexdump -C | head -1)
    [ "${10}" = 01 ] && [ "${14}" = 01 ] || continue   # só "tecla apertada"
    t=$(cut -d' ' -f1 /proc/uptime | tr -d .)
    if duplo "$ult" "$t"; then
      if [ -f "$D/pomo" ]; then rm -f "$D/pomo"; else date +%s > "$D/pomo"; fi
      ult=-1000
    else
      ult=$t
    fi
  done
) &

ultimo=0
anterior=""
fase_ant=""
while true; do
  agora=$(date +%s)
  if [ $((agora - ultimo)) -ge 1800 ]; then
    # painel.conf (gerado pelo gerar.py): posições do relógio e do pomodoro, tempos e lista de arquivos
    curl -sf -o "$D/painel.conf.tmp" "$URL/painel.conf" && mv "$D/painel.conf.tmp" "$D/painel.conf"
    [ -f "$D/painel.conf" ] && . "$D/painel.conf"
    for f in $ARQUIVOS; do
      curl -sf -o "$D/$f.tmp" "$URL/$f" && mv "$D/$f.tmp" "$D/$f"
    done
    eips -c
    eips -f -g "$D/kindle.png"   # -f = atualização completa, limpa o "fantasma" do e-ink
    ultimo=$agora
    anterior=""
  fi

  # ponytail: fuso fixo UTC-3 (Recife não tem horário de verão). Relógio errado? confira a hora do Kindle com `date`.
  hora=$(TZ=UTC+3 date +%H%M)
  pomo=$(pomo_estado "$(cat "$D/pomo" 2> /dev/null)" "$agora")
  if [ "$hora $pomo" != "$anterior" ]; then
    fase=${pomo%_*}
    case "$fase_ant>$fase" in
      "p_foco>p_pausa" | "p_pausa>p_foco")  # troca de fase: pisca a tela inteira para chamar atenção
        for i in 1 2 3; do eips -c; eips -f -g "$D/kindle.png"; done ;;
      *)  # a cada 5 min redesenha o fundo (sem piscar): se o Kindle limpar a tela, volta sozinho
        [ $((agora / 60 % 5)) -eq 0 ] && eips -g "$D/kindle.png" ;;
    esac
    set -- $REL
    eips -g "$D/d$(echo $hora | cut -c1).png" -x $1 -y $2
    eips -g "$D/d$(echo $hora | cut -c2).png" -x $3 -y $4
    eips -g "$D/dp.png"                       -x $5 -y $6
    eips -g "$D/d$(echo $hora | cut -c3).png" -x $7 -y $8
    eips -g "$D/d$(echo $hora | cut -c4).png" -x $9 -y ${10}
    eips -g "$D/$pomo.png" -x $POMO_X -y $POMO_Y
    anterior="$hora $pomo"
    fase_ant=$fase
  fi
  sleep 2
done
