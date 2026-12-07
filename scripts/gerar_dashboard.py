"""Gera assets/linguagens.svg com o ranking de linguagens dos repositórios públicos e privados."""
import json
import os
import urllib.error
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

# Só o que está nesta lista entra no ranking (marcação, estilo e build ficam de fora).
LINGUAGENS = {
    "Assembly", "C", "C#", "C++", "Clojure", "Dart", "Elixir", "Erlang", "F#", "Go",
    "Haskell", "Java", "JavaScript", "Julia", "Kotlin", "Lua", "Objective-C", "OCaml",
    "Perl", "PHP", "Python", "R", "Ruby", "Rust", "Scala",
    "Swift", "TypeScript", "Visual Basic .NET", "Zig",
}
CORES = {"C#": "#9b4f96", "C": "#5c6bc0", "Java": "#e76f00",
         "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Python": "#3572a5"}


def api(caminho):
    token = os.getenv("DASHBOARD_TOKEN")
    if not token:
        raise SystemExit("Defina o secret DASHBOARD_TOKEN (necessário para os repositórios privados).")
    req = urllib.request.Request("https://api.github.com" + caminho,
                                 headers={"User-Agent": "dashboard-linguagens",
                                          "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resposta:
            return json.load(resposta)
    except urllib.error.HTTPError as erro:
        # Sem a URL: o log é público e ela pode conter o nome de um repositório privado.
        raise SystemExit(f"A API do GitHub respondeu {erro.code}.") from None


def coletar():
    repos, pagina = [], 1
    while lote := api(f"/user/repos?affiliation=owner&per_page=100&page={pagina}"):
        repos += lote
        pagina += 1
    tamanhos, contagem, analisados = Counter(), Counter(), 0
    for repo in repos:
        if repo["fork"]:
            continue
        analisados += 1
        for lang, n in api(f"/repos/{repo['full_name']}/languages").items():
            if lang in LINGUAGENS:
                tamanhos[lang] += n
                contagem[lang] += 1
    return tamanhos, contagem, analisados


def desenhar(tamanhos, contagem, analisados):
    total = sum(tamanhos.values())
    ranking = tamanhos.most_common(6)
    altura = 132 + 48 * len(ranking)
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="{altura}" '
        f'viewBox="0 0 720 {altura}" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">',
        f'<rect x="0.5" y="0.5" width="719" height="{altura - 1}" rx="14" fill="#0d1117" stroke="#30363d"/>',
        '<text x="32" y="44" fill="#f0f6fc" font-size="18" font-weight="700">Linguagens mais usadas</text>',
        f'<text x="32" y="66" fill="#8b949e" font-size="12">{analisados} repositórios públicos e privados · por volume de código</text>',
        '<clipPath id="barra"><rect x="32" y="84" width="656" height="10" rx="5"/></clipPath>',
        '<g clip-path="url(#barra)"><rect x="32" y="84" width="656" height="10" fill="#21262d"/>',
    ]
    x = 32.0
    for lang, n in ranking:
        largura = 656 * n / total
        partes.append(f'<rect x="{x:.2f}" y="84" width="{largura:.2f}" height="10" fill="{CORES.get(lang, "#8b949e")}"/>')
        x += largura
    partes.append("</g>")
    for i, (lang, n) in enumerate(ranking):
        y = 132 + 48 * i
        cor, fatia = CORES.get(lang, "#8b949e"), n / total
        qtd = contagem[lang]
        pct = f"{100 * fatia:.1f}".replace(".", ",")
        partes += [
            f'<text x="32" y="{y}" fill="#8b949e" font-size="13">#{i + 1}</text>',
            f'<circle cx="76" cy="{y - 4}" r="5" fill="{cor}"/>',
            f'<text x="90" y="{y}" fill="#f0f6fc" font-size="14" font-weight="700">{escape(lang)}</text>',
            f'<rect x="220" y="{y - 9}" width="300" height="8" rx="4" fill="#21262d"/>',
            f'<rect x="220" y="{y - 9}" width="{max(8, 300 * fatia):.2f}" height="8" rx="4" fill="{cor}"/>',
            f'<text x="590" y="{y}" fill="#f0f6fc" font-size="14" text-anchor="end">{pct}%</text>',
            f'<text x="688" y="{y}" fill="#8b949e" font-size="12" text-anchor="end">{qtd} repo{"s" if qtd > 1 else ""}</text>',
        ]
    partes.append("</svg>")
    return "\n".join(partes)


if __name__ == "__main__":
    dados = coletar()
    if not dados[0]:
        raise SystemExit("Nenhuma linguagem encontrada; SVG não atualizado.")
    saida = Path(__file__).resolve().parent.parent / "assets" / "linguagens.svg"
    saida.parent.mkdir(exist_ok=True)
    saida.write_text(desenhar(*dados), encoding="utf-8")
    print(saida, dict(dados[0]))
