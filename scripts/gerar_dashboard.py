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


def listar(afiliacao):
    repos, pagina = [], 1
    while lote := api(f"/user/repos?affiliation={afiliacao}&per_page=100&page={pagina}"):
        repos += lote
        pagina += 1
    return repos


def das_organizacoes():
    """Repositórios das organizações em que o dono do token tem ao menos um commit."""
    # Os nomes vêm de um secret: o código é público e a participação nas organizações pode não ser.
    orgs = {o.strip().lower() for o in os.getenv("DASHBOARD_ORG", "").split(",") if o.strip()}
    if not orgs:
        raise SystemExit("Defina o secret DASHBOARD_ORG (logins das organizações, separados por vírgula).")
    repos = [r for r in listar("organization_member") if r["owner"]["login"].lower() in orgs]
    # Só a contagem: o log é público e o nome da organização não pode aparecer nele.
    if faltando := len(orgs - {r["owner"]["login"].lower() for r in repos}):
        raise SystemExit(f"O token não enxerga nenhum repositório de {faltando} organização(ões) do DASHBOARD_ORG.")
    usuario = api("/user")["login"]
    # size 0 = repositório vazio, para o qual a API de commits responde erro.
    return [r for r in repos
            if r["size"] and api(f"/repos/{r['full_name']}/commits?author={usuario}&per_page=1")]


def coletar():
    repos = listar("owner") + das_organizacoes()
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
    altura = 76 + 32 * len(ranking)
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="520" height="{altura}" '
        f'viewBox="0 0 520 {altura}" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">',
        f'<rect x="0.5" y="0.5" width="519" height="{altura - 1}" rx="14" fill="#2b313a" stroke="#4b5361"/>',
        '<text x="260" y="32" text-anchor="middle" fill="#f0f6fc" font-size="16" font-weight="700">Linguagens mais usadas</text>',
        f'<text x="260" y="52" text-anchor="middle" fill="#b1bac4" font-size="11">{analisados} repositórios públicos e privados · por volume de código</text>',
    ]
    for i, (lang, n) in enumerate(ranking):
        y = 86 + 32 * i
        cor, fatia = CORES.get(lang, "#8b949e"), n / total
        qtd = contagem[lang]
        pct = f"{100 * fatia:.1f}".replace(".", ",")
        partes += [
            f'<text x="24" y="{y}" fill="#b1bac4" font-size="13">#{i + 1}</text>',
            f'<circle cx="62" cy="{y - 4}" r="5" fill="{cor}"/>',
            f'<text x="74" y="{y}" fill="#f0f6fc" font-size="13" font-weight="700">{escape(lang)}</text>',
            f'<rect x="216" y="{y - 9}" width="150" height="8" rx="4" fill="#434b57"/>',
            f'<rect x="216" y="{y - 9}" width="{max(8, 150 * fatia):.2f}" height="8" rx="4" fill="{cor}"/>',
            f'<text x="430" y="{y}" fill="#f0f6fc" font-size="13" text-anchor="end">{pct}%</text>',
            f'<text x="496" y="{y}" fill="#b1bac4" font-size="12" text-anchor="end">{qtd} repo{"s" if qtd > 1 else ""}</text>',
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
