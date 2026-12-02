"""Gera o painel do Kindle 11 deitado (1448x1072, girado para a tela 1072x1448) + os dígitos do relógio.
Uso: python gerar.py [pasta_saida]   |   python gerar.py teste
"""
import json
import sys
import urllib.request
from datetime import date, datetime
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LAT, LON = -7.776, -34.892  # Itapissuma-PE
PORTA_USB = "direita"  # lado da entrada USB com o Kindle deitado: "direita" ou "esquerda"
W, H, M = 1448, 1072, 48  # painel deitado
# Relógio: o Kindle (Painel.sh) cola os dígitos nas posições de pos.txt; aqui a faixa fica em branco.
DIG_W, DIG_H, DP_W, REL_X, REL_Y = 140, 250, 64, 62, 40
# Pomodoro: o Kindle cola o card p_<estado>.png neste retângulo do painel deitado (x, y, largura, altura).
POMO = (748, 690, 652, 130)
FOCO, PAUSA = 25, 5  # minutos; vão para o painel.conf, o Painel.sh usa os mesmos

INK, CINZA, CLARO, CARD = 25, 115, 215, 240  # tons de cinza (o e-ink tem 16)
DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
CURTO = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]
FONTES = Path(__file__).parent / "fonts"


def fonte(tam, peso="Inter-Regular"):
    return ImageFont.truetype(str(FONTES / f"{peso}.ttf"), tam)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "kindle-painel"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def tempo(code):  # códigos WMO do Open-Meteo -> (ícone, texto)
    if code == 0: return "sol", "Céu limpo"
    if code <= 2: return "sol_nuvem", "Poucas nuvens"
    if code == 3: return "nuvem", "Nublado"
    if code <= 48: return "neblina", "Neblina"
    if code <= 57: return "garoa", "Garoa"
    if code <= 82: return "chuva", "Chuva"
    return "trovoada", "Trovoada"


def chuva_proximas(horas, probs, agora, n=6, passo=2):
    """n janelas a partir da hora atual: [('14h', 40), ('16h', 10), ...]"""
    i = horas.index(agora[:13] + ":00")
    return [(f"{int(horas[j][11:13])}h", probs[j] or 0) for j in range(i, i + n * passo, passo)]


def proximo_feriado(feriados, hoje):
    f = min((f for f in feriados if f["date"] > hoje), key=lambda f: f["date"])
    dias = (date.fromisoformat(f["date"]) - date.fromisoformat(hoje)).days
    quando = "amanhã" if dias == 1 else f"em {dias} dias"
    return f"{f['name']} · {f['date'][8:]}/{f['date'][5:7]} · {quando}"


def girar(im):
    """Painel deitado -> tela em pé do Kindle."""
    return im.transpose(Image.ROTATE_270 if PORTA_USB == "direita" else Image.ROTATE_90)


def pos_na_tela(x, y, w, h):
    """Canto de um retângulo do painel deitado, depois de girado para a tela em pé."""
    return (H - y - h, x) if PORTA_USB == "direita" else (y, W - x - w)


def relogio():
    """[(x, largura)] dos 5 espaços do relógio HH:MM no painel deitado."""
    return [(REL_X, DIG_W), (REL_X + DIG_W, DIG_W), (REL_X + 2 * DIG_W, DP_W),
            (REL_X + 2 * DIG_W + DP_W, DIG_W), (REL_X + 3 * DIG_W + DP_W, DIG_W)]


def icone(tipo, tam, fundo=255):
    """Ícone de linha desenhado em 4x e reduzido (bordas suaves). Coordenadas de 0 a 1."""
    S = tam * 4
    im = Image.new("L", (S, S), fundo)
    g = ImageDraw.Draw(im)
    u = lambda v: v * S
    st = S * 0.05

    def circ(x, y, r, cor):
        g.ellipse((u(x) - r, u(y) - r, u(x) + r, u(y) + r), fill=cor)

    def traco(x1, y1, x2, y2, w=st):  # linha com pontas redondas
        g.line((u(x1), u(y1), u(x2), u(y2)), fill=INK, width=int(w))
        circ(x1, y1, w / 2, INK)
        circ(x2, y2, w / 2, INK)

    def sol(x, y, r):
        for k in range(8):
            a = k * pi / 4
            traco(x + cos(a) * r * 1.5, y + sin(a) * r * 1.5, x + cos(a) * r * 2.0, y + sin(a) * r * 2.0)
        circ(x, y, u(r), INK)

    def lua(x, y, r):
        circ(x, y, u(r), INK)
        circ(x + r * 0.45, y - r * 0.35, u(r * 0.85), fundo)

    def nuvem(dx=0.0, dy=0.0):
        bolas = [(0.38, 0.54, 0.15), (0.56, 0.46, 0.21), (0.72, 0.57, 0.12)]  # dentro da base: contorno liso
        for cresce, cor in ((st, INK), (0, fundo)):  # contorno preto, miolo da cor do fundo
            for x, y, r in bolas:
                circ(x + dx, y + dy, u(r) + cresce, cor)
            g.rounded_rectangle((u(0.22 + dx) - cresce, u(0.57 + dy) - cresce,
                                 u(0.88 + dx) + cresce, u(0.73 + dy) + cresce), radius=u(0.08) + cresce, fill=cor)

    if tipo == "sol": sol(0.5, 0.5, 0.17)
    elif tipo == "lua": lua(0.48, 0.52, 0.28)
    elif tipo in ("sol_nuvem", "lua_nuvem"):
        sol(0.36, 0.36, 0.13) if tipo == "sol_nuvem" else lua(0.38, 0.36, 0.2)
        nuvem(0.04, 0.1)
    elif tipo == "nuvem": nuvem(0, 0.02)
    elif tipo == "neblina":
        for y, x1, x2 in ((0.36, 0.2, 0.8), (0.52, 0.12, 0.72), (0.68, 0.28, 0.88)):
            traco(x1, y, x2, y)
    elif tipo in ("chuva", "garoa", "trovoada"):
        nuvem(0, -0.1)
        if tipo == "chuva":
            for k in range(3):
                traco(0.38 + 0.15 * k, 0.76, 0.33 + 0.15 * k, 0.9)
        elif tipo == "garoa":
            for k, y in ((0, 0.78), (1, 0.86), (2, 0.78)):
                circ(0.37 + 0.15 * k, y, st * 0.8, INK)
        else:
            g.polygon([(u(0.56), u(0.66)), (u(0.42), u(0.84)), (u(0.52), u(0.84)),
                       (u(0.46), u(0.98)), (u(0.64), u(0.78)), (u(0.54), u(0.78)), (u(0.6), u(0.66))], fill=INK)
    elif tipo == "timer":
        for cresce, cor in ((st, INK), (0, fundo)):  # aro do cronômetro
            circ(0.5, 0.56, u(0.34) + cresce, cor)
        g.rounded_rectangle((u(0.42), u(0.04), u(0.58), u(0.14)), radius=u(0.03), fill=INK)  # botão de cima
        traco(0.5, 0.14, 0.5, 0.22)
        traco(0.5, 0.56, 0.5, 0.36)  # ponteiro
        traco(0.5, 0.56, 0.63, 0.66)
    elif tipo in ("nascer", "por"):
        traco(0.1, 0.72, 0.9, 0.72)
        g.pieslice((u(0.28), u(0.5), u(0.72), u(0.94)), 180, 360, fill=INK)
        seta = [(0.5, 0.08), (0.38, 0.24), (0.62, 0.24)] if tipo == "nascer" else [(0.5, 0.36), (0.38, 0.2), (0.62, 0.2)]
        g.polygon([(u(x), u(y)) for x, y in seta], fill=INK)
    return im.resize((tam, tam), Image.LANCZOS)


def gerar(saida):
    saida.mkdir(parents=True, exist_ok=True)
    m = get("https://api.open-meteo.com/v1/forecast"
            f"?latitude={LAT}&longitude={LON}&timezone=America%2FRecife&forecast_days=4"
            "&current=temperature_2m,apparent_temperature,weather_code,is_day"
            "&hourly=precipitation_probability"
            "&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset")
    cur, d = m["current"], m["daily"]
    agora = cur["time"]  # hora local de Recife, ex. 2026-12-02T14:15
    hoje = datetime.fromisoformat(agora)

    try:  # se a API de feriados cair, o painel sai assim mesmo
        fer = get(f"https://brasilapi.com.br/api/feriados/v1/{hoje.year}") + \
              get(f"https://brasilapi.com.br/api/feriados/v1/{hoje.year + 1}")
        feriado = proximo_feriado(fer, agora[:10])
    except Exception:
        feriado = "—"

    img = Image.new("L", (W, H), 255)
    g = ImageDraw.Draw(img)

    def txt(xy, s, tam, peso="Inter-Regular", cor=INK, anchor="mm"):
        g.text(xy, s, font=fonte(tam, peso), fill=cor, anchor=anchor)

    def card(x0, y0, x1, y1):
        g.rounded_rectangle((x0, y0, x1, y1), radius=32, fill=CARD)

    def par(x, y, rot, valor, tam=36):  # [ícone ou rótulo] + valor, centralizados em x
        icon = rot in ("nascer", "por")
        larg = 44 if icon else fonte(30, "Inter-Medium").getlength(rot)
        x0 = x - (larg + 12 + fonte(tam, "Inter-SemiBold").getlength(valor)) / 2
        if icon:
            img.paste(icone(rot, 44, CARD), (int(x0), int(y - 22)))
        else:
            txt((x0, y), rot, 30, "Inter-Medium", CINZA, anchor="lm")
        txt((x0 + larg + 12, y), valor, tam, "Inter-SemiBold", anchor="lm")

    # ---- coluna esquerda: relógio, data, clima agora ----
    E0, E1 = M, 700
    ec = (E0 + E1) // 2
    txt((ec, 330), f"{DIAS[hoje.weekday()]}, {hoje.day} de {MESES[hoje.month - 1]}", 40, "Inter-Medium", CINZA)

    card(E0, 385, E1, H - M)
    ic, desc = tempo(cur["weather_code"])
    if not cur["is_day"]:
        ic = {"sol": "lua", "sol_nuvem": "lua_nuvem"}.get(ic, ic)
    img.paste(icone(ic, 190, CARD), (E0 + 40, 425))
    txt((E0 + 260, 520), f"{round(cur['temperature_2m'])}°", 180, "InterDisplay-Bold", anchor="lm")
    txt((ec, 685), desc, 46, "Inter-SemiBold")
    txt((ec, 742), f"sensação {round(cur['apparent_temperature'])}°", 36, cor=CINZA)
    txt((ec, 796), f"↓ {round(d['temperature_2m_min'][0])}°    ↑ {round(d['temperature_2m_max'][0])}°",
        36, "Inter-Medium")
    g.line((E0 + 40, 860, E1 - 40, 860), fill=CLARO, width=2)
    g.line((ec, 890, ec, 990), fill=CLARO, width=2)
    par((E0 + ec) / 2, 940, "nascer", d["sunrise"][0][11:])
    par((ec + E1) / 2, 940, "por", d["sunset"][0][11:])

    # ---- coluna direita: chuva, próximos dias, pomodoro (colado pelo Kindle), feriado ----
    D0, D1 = 748, W - M
    txt((D1, 30), f"atualizado {agora[11:16]}", 22, cor=CINZA, anchor="rm")
    txt((D0 + 8, 80), "Chance de chuva", 30, "Inter-Medium", CINZA, anchor="lm")
    slots = chuva_proximas(m["hourly"]["time"], m["hourly"]["precipitation_probability"], agora)
    col = (D1 - D0) / len(slots)
    for k, (hora, p) in enumerate(slots):
        x = D0 + col * (k + 0.5)
        txt((x, 135), f"{p}%", 30, "Inter-SemiBold", INK if p >= 50 else CINZA)
        g.rounded_rectangle((x - 22, 165, x + 22, 295), radius=12, fill=CLARO)
        h = round(130 * p / 100)
        if h >= 4:
            g.rounded_rectangle((x - 22, 295 - h, x + 22, 295), radius=min(12, h // 2), fill=INK)
        txt((x, 325), hora, 28, cor=CINZA)

    larg = (D1 - D0 - 2 * 20) / 3
    for k in range(1, 4):
        x0 = D0 + (k - 1) * (larg + 20)
        x = x0 + larg / 2
        card(x0, 385, x0 + larg, 660)
        txt((x, 430), CURTO[date.fromisoformat(d["time"][k]).weekday()], 38, "Inter-SemiBold")
        img.paste(icone(tempo(d["weather_code"][k])[0], 110, CARD), (int(x - 55), 465))
        txt((x - 12, 615), f"{round(d['temperature_2m_max'][k])}°", 40, "Inter-SemiBold", anchor="rm")
        txt((x + 12, 615), f"{round(d['temperature_2m_min'][k])}°", 40, cor=CINZA, anchor="lm")

    dc = (D0 + D1) / 2
    card(D0, 850, D1, H - M)
    txt((dc, 905), "Próximo feriado", 30, "Inter-Medium", CINZA)
    txt((dc, 965), feriado, 36, "Inter-SemiBold")

    girar(img).save(saida / "kindle.png")

    # dígitos girados + posições na tela para o Painel.sh
    fonte_rel = fonte(225, "InterDisplay-SemiBold")
    for ch, nome, w in [(str(n), f"d{n}", DIG_W) for n in range(10)] + [(":", "dp", DP_W)]:
        dig = Image.new("L", (w, DIG_H), 255)
        ImageDraw.Draw(dig).text((w // 2, DIG_H // 2), ch, font=fonte_rel, fill=INK, anchor="mm")
        girar(dig).save(saida / f"{nome}.png")

    for nome, card_img in cards_pomodoro():
        girar(card_img).save(saida / f"{nome}.png")

    # painel.conf: lido pelo Painel.sh (". painel.conf"). Mudar aqui não exige mexer no Kindle.
    rel = " ".join(f"{px} {py}" for px, py in (pos_na_tela(x, REL_Y, w, DIG_H) for x, w in relogio()))
    px, py = pos_na_tela(*POMO)
    arquivos = " ".join(sorted(p.name for p in saida.glob("*.png")))
    (saida / "painel.conf").write_text(
        f'REL="{rel}"\nPOMO_X={px}\nPOMO_Y={py}\nFOCO={FOCO}\nPAUSA={PAUSA}\nARQUIVOS="{arquivos}"\n')


def cards_pomodoro():
    """[(nome, imagem)] do card do pomodoro: parado, foco N min e pausa N min (painel deitado)."""
    _, _, w, h = POMO
    estados = [("p_idle", None, 0, 0)] + [(f"p_foco_{n}", "Foco", n, FOCO) for n in range(1, FOCO + 1)] + \
              [(f"p_pausa_{n}", "Pausa", n, PAUSA) for n in range(1, PAUSA + 1)]
    for nome, rotulo, falta, total in estados:
        im = Image.new("L", (w, h), 255)
        g = ImageDraw.Draw(im)
        g.rounded_rectangle((0, 0, w - 1, h - 1), radius=32, fill=CARD)
        im.paste(icone("timer", 70, CARD), (28, (h - 70) // 2))
        if rotulo is None:
            g.text((122, 48), "Pomodoro", font=fonte(36, "Inter-SemiBold"), fill=INK, anchor="lm")
            g.text((122, 90), "aperte 2× o botão liga/desliga", font=fonte(26), fill=CINZA, anchor="lm")
        else:
            num = fonte(64, "InterDisplay-Bold")
            g.text((122, h // 2), str(falta), font=num, fill=INK, anchor="lm")
            g.text((122 + num.getlength(str(falta)) + 8, h // 2 + 12), "min", font=fonte(28, "Inter-Medium"),
                   fill=CINZA, anchor="ls")
            g.text((290, 46), rotulo, font=fonte(32, "Inter-SemiBold"), fill=INK, anchor="lm")
            g.text((w - 32, 46), "2× para parar", font=fonte(22), fill=CINZA, anchor="rm")
            x0, x1, y0, y1 = 290, w - 32, 78, 100  # barra: quanto do tempo já passou
            g.rounded_rectangle((x0, y0, x1, y1), radius=11, fill=CLARO)
            feito = round((x1 - x0) * (total - falta) / total)
            if feito >= 22:
                g.rounded_rectangle((x0, y0, x0 + feito, y1), radius=11, fill=INK if rotulo == "Foco" else CINZA)
        yield nome, im


def teste():
    horas = [f"2026-12-02T{h:02d}:00" for h in range(24)] + [f"2026-12-03T{h:02d}:00" for h in range(24)]
    probs = list(range(48))
    probs[16] = None
    assert chuva_proximas(horas, probs, "2026-12-02T14:15") == \
        [("14h", 14), ("16h", 0), ("18h", 18), ("20h", 20), ("22h", 22), ("0h", 24)]
    assert chuva_proximas(horas, probs, "2026-12-02T22:59")[1] == ("0h", 24)
    fer = [{"date": "2026-11-20", "name": "Consciência Negra"}, {"date": "2027-01-01", "name": "Ano novo"},
           {"date": "2026-12-25", "name": "Natal"}]
    assert proximo_feriado(fer, "2026-12-02") == "Natal · 25/12 · em 23 dias"
    assert proximo_feriado(fer, "2026-12-31") == "Ano novo · 01/01 · amanhã"
    assert tempo(0)[0] == "sol" and tempo(63)[0] == "chuva" and tempo(95)[0] == "trovoada"
    nomes = [n for n, _ in cards_pomodoro()]  # o Painel.sh pede p_foco_1..FOCO e p_pausa_1..PAUSA
    assert nomes[0] == "p_idle" and f"p_foco_{FOCO}" in nomes and f"p_pausa_{PAUSA}" in nomes
    assert len(nomes) == 1 + FOCO + PAUSA
    # um retângulo marcado no painel deitado tem de cair onde pos_na_tela diz, depois de girado
    global PORTA_USB
    original = PORTA_USB
    for lado in ("direita", "esquerda"):
        PORTA_USB = lado
        im = Image.new("L", (W, H), 0)
        im.paste(255, (300, 40, 300 + DIG_W, 40 + DIG_H))
        assert girar(im).getbbox()[:2] == pos_na_tela(300, 40, DIG_W, DIG_H), lado
    PORTA_USB = original
    print("ok")


if __name__ == "__main__":
    teste() if sys.argv[1:] == ["teste"] else gerar(Path(sys.argv[1] if len(sys.argv) > 1 else "saida"))
