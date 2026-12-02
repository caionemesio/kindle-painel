"""Gera o painel do Kindle 11 (1072x1448) + os dígitos do relógio.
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
W, H, M = 1072, 1448, 56
# O relógio é desenhado pelo Kindle (Painel.sh) em cima da faixa y=70..350, que fica em branco aqui.
DIG_W, DIG_H, DP_W = 170, 280, 80  # Painel.sh usa os mesmos tamanhos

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


def brl(v):
    return f"{float(v):.2f}".replace(".", ",")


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

    # extras: se a API cair, o painel sai assim mesmo
    try:
        # Frankfurter (BCE, 1x por dia útil): a AwesomeAPI recusa os IPs do GitHub Actions
        r = get("https://api.frankfurter.app/latest?from=USD&to=BRL,EUR")["rates"]
        dolar, euro = brl(r["BRL"]), brl(r["BRL"] / r["EUR"])
    except Exception:
        dolar = euro = "—"
    try:
        fer = get(f"https://brasilapi.com.br/api/feriados/v1/{hoje.year}") + \
              get(f"https://brasilapi.com.br/api/feriados/v1/{hoje.year + 1}")
        feriado = "Próximo feriado: " + proximo_feriado(fer, agora[:10])
    except Exception:
        feriado = ""

    img = Image.new("L", (W, H), 255)
    g = ImageDraw.Draw(img)

    def txt(xy, s, tam, peso="Inter-Regular", cor=INK, anchor="mm"):
        g.text(xy, s, font=fonte(tam, peso), fill=cor, anchor=anchor)

    def card(x0, y0, x1, y1):
        g.rounded_rectangle((x0, y0, x1, y1), radius=32, fill=CARD)

    txt((W - M, 34), f"atualizado {agora[11:16]}", 22, cor=CINZA, anchor="rm")
    txt((W // 2, 388), f"{DIAS[hoje.weekday()]}, {hoje.day} de {MESES[hoje.month - 1]}", 44, "Inter-Medium", CINZA)

    # clima agora
    card(M, 440, W - M, 740)
    ic, desc = tempo(cur["weather_code"])
    if not cur["is_day"]:
        ic = {"sol": "lua", "sol_nuvem": "lua_nuvem"}.get(ic, ic)
    img.paste(icone(ic, 210, CARD), (M + 30, 485))
    txt((M + 265, 590), f"{round(cur['temperature_2m'])}°", 190, "InterDisplay-Bold", anchor="lm")
    direita = W - M - 44
    txt((direita, 530), desc, 46, "Inter-SemiBold", anchor="rm")
    txt((direita, 592), f"sensação {round(cur['apparent_temperature'])}°", 36, cor=CINZA, anchor="rm")
    txt((direita, 648), f"↓ {round(d['temperature_2m_min'][0])}°    ↑ {round(d['temperature_2m_max'][0])}°",
        36, "Inter-Medium", anchor="rm")

    # chuva nas próximas horas, em barrinhas
    txt((M + 8, 788), "Chance de chuva", 30, "Inter-Medium", CINZA, anchor="lm")
    slots = chuva_proximas(m["hourly"]["time"], m["hourly"]["precipitation_probability"], agora)
    col = (W - 2 * M) / len(slots)
    for k, (hora, p) in enumerate(slots):
        x = M + col * (k + 0.5)
        txt((x, 840), f"{p}%", 30, "Inter-SemiBold", INK if p >= 50 else CINZA)
        g.rounded_rectangle((x - 22, 868, x + 22, 968), radius=12, fill=CLARO)
        h = round(100 * p / 100)
        if h >= 4:
            g.rounded_rectangle((x - 22, 968 - h, x + 22, 968), radius=min(12, h // 2), fill=INK)
        txt((x, 998), hora, 28, cor=CINZA)

    # próximos 3 dias
    larg = (W - 2 * M - 2 * 24) / 3
    for k in range(1, 4):
        x0 = M + (k - 1) * (larg + 24)
        x = x0 + larg / 2
        card(x0, 1040, x0 + larg, 1262)
        txt((x, 1080), CURTO[date.fromisoformat(d["time"][k]).weekday()], 36, "Inter-SemiBold")
        img.paste(icone(tempo(d["weather_code"][k])[0], 96, CARD), (int(x - 48), 1105))
        txt((x - 12, 1228), f"{round(d['temperature_2m_max'][k])}°", 38, "Inter-SemiBold", anchor="rm")
        txt((x + 12, 1228), f"{round(d['temperature_2m_min'][k])}°", 38, cor=CINZA, anchor="lm")

    # rodapé: sol e cotações
    card(M, 1290, W - M, 1392)
    col = (W - 2 * M) / 4
    itens = [("nascer", d["sunrise"][0][11:]), ("por", d["sunset"][0][11:]), ("US$", dolar), ("€", euro)]
    for k, (rot, valor) in enumerate(itens):
        if k:
            g.line((M + col * k, 1312, M + col * k, 1370), fill=CLARO, width=2)
        icon = rot in ("nascer", "por")
        larg_rot = 44 if icon else fonte(30, "Inter-Medium").getlength(rot)
        x = M + col * (k + 0.5) - (larg_rot + 12 + fonte(36, "Inter-SemiBold").getlength(valor)) / 2  # centraliza o par
        if icon:
            img.paste(icone(rot, 44, CARD), (int(x), 1319))
        else:
            txt((x, 1341), rot, 30, "Inter-Medium", CINZA, anchor="lm")
        txt((x + larg_rot + 12, 1341), valor, 36, "Inter-SemiBold", anchor="lm")
    txt((W // 2, 1422), feriado, 28, cor=CINZA)
    img.save(saida / "kindle.png")

    for ch, nome, w in [(str(n), f"d{n}", DIG_W) for n in range(10)] + [(":", "dp", DP_W)]:
        dig = Image.new("L", (w, DIG_H), 255)
        ImageDraw.Draw(dig).text((w // 2, DIG_H // 2), ch, font=fonte(250, "InterDisplay-SemiBold"),
                                 fill=INK, anchor="mm")
        dig.save(saida / f"{nome}.png")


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
    print("ok")


if __name__ == "__main__":
    teste() if sys.argv[1:] == ["teste"] else gerar(Path(sys.argv[1] if len(sys.argv) > 1 else "saida"))
