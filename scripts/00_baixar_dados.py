"""Etapa 0 — baixa os dados abertos de acidentes da PRF (2017 a 2025).

Fonte oficial: https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-acidentes
A PRF hospeda os arquivos no Google Drive; os IDs abaixo foram copiados dessa página.

Dois arquivos por ano:
  ocorrencia -> 1 linha por acidente (local, data, causa, tipo, mortos, feridos...)
  pessoa     -> 1 linha por pessoa envolvida (veículo, idade, sexo, estado físico...)

Arquivos que já existem em data/ não são baixados de novo.
Rode de dentro da pasta scripts:  py 00_baixar_dados.py
"""
import os
import urllib.request

from config import DATA_DIR

IDS = {
    (2025, "ocorrencia"): "1-G3MdmHBt6CprDwcW99xxC4BZ2DU5ryR",
    (2025, "pessoa"): "1-Gp9S-ALO0D1nT8S_OKoC8xlW7BY8F82",
    (2024, "ocorrencia"): "14lB0vqMFkaZj8HZ44b0njYgxs9nAN8KO",
    (2024, "pessoa"): "14lVfqdoE2gxDliaKZu7K9Mx6847maPtl",
    (2023, "ocorrencia"): "1-WO3SfNrwwZ5_l7fRTiwBKRw7mi1-HUq",
    (2023, "pessoa"): "1-Yk6TV00CH3PixTkKmkoUJQsNiUc5xLm",
    (2022, "ocorrencia"): "1PRQjuV5gOn_nn6UNvaJyVURDIfbSAK4-",
    (2022, "pessoa"): "1sd8YIqIHapYaxQeaa-6yeWMdVLTl6hgD",
    (2021, "ocorrencia"): "12xH8LX9aN2gObR766YN3cMcuycwyCJDz",
    (2021, "pessoa"): "15W_l07-6taOh8Ycn8uk2Er9PnSj0vq3f",
    (2020, "ocorrencia"): "1esu6IiH5TVTxFoedv6DBGDd01Gvi8785",
    (2020, "pessoa"): "1iQvs2D9a2XO9vIukrjEIIhtjzkNkgD7Z",
    (2019, "ocorrencia"): "1pN3fn2wY34GH6cY-gKfbxRJJBFE0lb_l",
    (2019, "pessoa"): "14r_9zudjjndgcnjRddzD5lvn9MX5VvZZ",
    (2018, "ocorrencia"): "1cM4IgGMIiR-u4gBIH5IEe3DcvBvUzedi",
    (2018, "pessoa"): "1Ja1dN8R_-Dw7sjQVo63UQHicO3jfyzIS",
    (2017, "ocorrencia"): "1HPLWt5f_l4RIX3tKjI4tUXyZOev52W0N",
    (2017, "pessoa"): "1mw2CerP_ZEZwREy4WYM_Kxd4rjUHQjbk",
}
URL = "https://drive.usercontent.google.com/download?id={}&export=download&confirm=t"

for (ano, tipo), fid in sorted(IDS.items()):
    destino = os.path.join(DATA_DIR, f"acidentes_{ano}_{tipo}.zip")
    if os.path.exists(destino):
        print(f"já existe  {os.path.basename(destino)}")
        continue
    print(f"baixando   {os.path.basename(destino)} ...", end=" ", flush=True)
    req = urllib.request.Request(URL.format(fid), headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        dados = resp.read()
    # um .zip começa com "PK"; se vier HTML, o Drive devolveu uma página de aviso
    if not dados.startswith(b"PK"):
        raise SystemExit(f"\nresposta inesperada para {ano}/{tipo} (início: {dados[:60]!r})")
    with open(destino, "wb") as f:
        f.write(dados)
    print(f"{len(dados) / 1e6:.1f} MB")
