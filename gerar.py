"""Gera o painel do Kindle 11 (1072x1448) + os dígitos do relógio.
Uso: python gerar.py [pasta_saida]   |   python gerar.py teste
"""
import json
import sys
import urllib.request
from datetime import date, datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

LAT, LON = -7.776, -34.892  # Itapissuma-PE
W, H = 1072, 1448
# O relógio é desenhado pelo Kindle (painel.sh) em cima da faixa y=70..350, que fica em branco aqui.
DIG_W, DIG_H, DP_W = 170, 280, 80  # painel.sh usa os mesmos tamanhos

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]
FONTES = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",       # GitHub Actions
          "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]           # Mac, para testar


def fonte(tam):
    for f in FONTES:
        if Path(f).exists():
            return ImageFont.truetype(f, tam)
    return ImageFont.load_default(tam)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "kindle-painel"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def tempo(code):  # códigos WMO do Open-Meteo
    if code == 0: return "sol"
    if code <= 2: return "poucas nuvens"
    if code == 3: return "nublado"
    if code <= 48: return "neblina"
    if code <= 57: return "garoa"
    if code <= 82: return "chuva"
    return "trovoada"


def chuva_proximas(horas, probs, agora):
    """4 janelas de 3 em 3 horas a partir da hora atual: [('15h', 40), ...]"""
    i = horas.index(agora[:13] + ":00")
    return [(f"{int(horas[j][11:13])}h", probs[j] or 0) for j in range(i, i + 12, 3)]


def proximo_feriado(feriados, hoje):
    f = min((f for f in feriados if f["date"] > hoje), key=lambda f: f["date"])
    dias = (date.fromisoformat(f["date"]) - date.fromisoformat(hoje)).days
    return f"{f['name']}, {f['date'][8:]}/{f['date'][5:7]} ({dias} dias)"


def brl(v):
    return f"R$ {float(v):.2f}".replace(".", ",")


def gerar(saida):
    saida.mkdir(parents=True, exist_ok=True)
    m = get("https://api.open-meteo.com/v1/forecast"
            f"?latitude={LAT}&longitude={LON}&timezone=America%2FRecife&forecast_days=4"
            "&current=temperature_2m,apparent_temperature,weather_code"
            "&hourly=precipitation_probability"
            "&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset")
    cur, d = m["current"], m["daily"]
    agora = cur["time"]  # hora local de Recife, ex. 2026-12-02T14:15
    hoje = datetime.fromisoformat(agora)

    # extras: se a API cair, o painel sai assim mesmo
    try:
        # Frankfurter (BCE, 1x por dia útil): a AwesomeAPI recusa os IPs do GitHub Actions
        r = get("https://api.frankfurter.app/latest?from=USD&to=BRL,EUR")["rates"]
        moedas = f"Dólar {brl(r['BRL'])}   ·   Euro {brl(r['BRL'] / r['EUR'])}"
    except Exception:
        moedas = "Cotações indisponíveis"
    try:
        fer = get(f"https://brasilapi.com.br/api/feriados/v1/{hoje.year}") + \
              get(f"https://brasilapi.com.br/api/feriados/v1/{hoje.year + 1}")
        feriado = "Próximo feriado: " + proximo_feriado(fer, agora[:10])
    except Exception:
        feriado = ""

    img = Image.new("L", (W, H), 255)
    g = ImageDraw.Draw(img)
    linha = lambda y: g.line((60, y, W - 60, y), fill=0, width=3)
    meio = W // 2

    g.text((meio, 400), f"{DIAS[hoje.weekday()]}, {hoje.day} de {MESES[hoje.month - 1]}",
           font=fonte(56), anchor="mm")
    linha(470)

    g.text((80, 600), f"{round(cur['temperature_2m'])}°", font=fonte(170), anchor="lm")
    g.text((480, 545), tempo(cur["weather_code"]), font=fonte(52), anchor="lm")
    g.text((480, 615), f"sensação {round(cur['apparent_temperature'])}°", font=fonte(44), anchor="lm")
    g.text((480, 675), f"mín {round(d['temperature_2m_min'][0])}°  ·  máx {round(d['temperature_2m_max'][0])}°",
           font=fonte(44), anchor="lm")
    chuva = "  ".join(f"{h} {p}%" for h, p in chuva_proximas(m["hourly"]["time"],
                                                           m["hourly"]["precipitation_probability"], agora))
    g.text((meio, 775), f"chuva:  {chuva}", font=fonte(36), anchor="mm")
    linha(840)

    for k in range(1, 4):  # próximos 3 dias
        x = W * (2 * k - 1) // 6
        dia = DIAS[date.fromisoformat(d["time"][k]).weekday()][:3]
        g.text((x, 900), dia, font=fonte(50), anchor="mm")
        g.text((x, 965), tempo(d["weather_code"][k]), font=fonte(38), anchor="mm")
        g.text((x, 1030), f"{round(d['temperature_2m_max'][k])}° / {round(d['temperature_2m_min'][k])}°",
               font=fonte(44), anchor="mm")
    linha(1100)

    g.text((meio, 1170), moedas, font=fonte(44), anchor="mm")
    g.text((meio, 1240), f"Sol nasce {d['sunrise'][0][11:]}  ·  se põe {d['sunset'][0][11:]}",
           font=fonte(44), anchor="mm")
    g.text((meio, 1310), feriado, font=fonte(40), anchor="mm")
    g.text((W - 60, 1410), f"atualizado às {agora[11:16]}", font=fonte(26), anchor="rm", fill=90)
    img.save(saida / "kindle.png")

    for ch, nome, w in [(str(n), f"d{n}", DIG_W) for n in range(10)] + [(":", "dp", DP_W)]:
        dig = Image.new("L", (w, DIG_H), 255)
        ImageDraw.Draw(dig).text((w // 2, DIG_H // 2), ch, font=fonte(250), anchor="mm")
        dig.save(saida / f"{nome}.png")


def teste():
    horas = [f"2026-12-02T{h:02d}:00" for h in range(24)] + [f"2026-12-03T{h:02d}:00" for h in range(24)]
    probs = list(range(48))
    probs[17] = None
    assert chuva_proximas(horas, probs, "2026-12-02T14:15") == [("14h", 14), ("17h", 0), ("20h", 20), ("23h", 23)]
    assert chuva_proximas(horas, probs, "2026-12-02T22:59")[1] == ("1h", 25)
    fer = [{"date": "2026-11-20", "name": "Consciência Negra"}, {"date": "2027-01-01", "name": "Ano novo"},
           {"date": "2026-12-25", "name": "Natal"}]
    assert proximo_feriado(fer, "2026-12-02") == "Natal, 25/12 (23 dias)"
    assert proximo_feriado(fer, "2026-12-25") == "Ano novo, 01/01 (7 dias)"
    assert tempo(0) == "sol" and tempo(63) == "chuva" and tempo(95) == "trovoada"
    print("ok")


if __name__ == "__main__":
    teste() if sys.argv[1:] == ["teste"] else gerar(Path(sys.argv[1] if len(sys.argv) > 1 else "saida"))
