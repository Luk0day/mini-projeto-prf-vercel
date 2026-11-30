"""Etapa 6 — prepara os dados do site do painel (pasta painel-web/).

Lê os arquivos que o 05_exportar_painel.py gerou em resultados/painel/ e grava
em painel-web/dados/ só as linhas, sem o bloco meta, para o site ficar mais leve.
Não precisa do MongoDB rodando.

Rode de dentro da pasta scripts:  py 06_preparar_site.py
Depois, para ver o site localmente:
    cd ..\\painel-web
    py -m http.server 8000      e abra http://localhost:8000
"""
import glob
import json
import os

from config import BASE_DIR, RESULTS_DIR

ORIGEM = os.path.join(RESULTS_DIR, "painel")
DESTINO = os.path.join(BASE_DIR, "painel-web", "dados")
os.makedirs(DESTINO, exist_ok=True)

arquivos = sorted(glob.glob(os.path.join(ORIGEM, "*.json")))
if not arquivos:
    raise SystemExit(f"Nenhum arquivo em {ORIGEM}. Rode antes: py 05_exportar_painel.py")

total = 0
for caminho in arquivos:
    nome = os.path.basename(caminho)
    with open(caminho, encoding="utf-8") as f:
        linhas = json.load(f)["rows"]
    saida = os.path.join(DESTINO, nome)
    with open(saida, "w", encoding="utf-8") as f:
        json.dump(linhas, f, ensure_ascii=False, separators=(",", ":"))
    tamanho = os.path.getsize(saida)
    total += tamanho
    print(f"{nome:<16} {len(linhas):>6} linhas  {tamanho / 1024:>7.0f} KB")

print(f"\n{len(arquivos)} arquivos em painel-web/dados ({total / 1024 / 1024:.1f} MB)")
