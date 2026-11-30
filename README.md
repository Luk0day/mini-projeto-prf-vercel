# BRX — acidentes da PRF com MongoDB

Mini-projeto de Tópicos Avançados de Banco de Dados (IFPE Palmares).

O projeto usa os **632.713 acidentes registrados pela Polícia Rodoviária Federal de 2017 a 2025**, com 1,5 milhão de pessoas envolvidas e 50.825 mortes, guardados no MongoDB. Os dados são [abertos](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-acidentes). A pergunta central: **onde, quando e como se morre nas rodovias federais, e o que isso diz sobre Pernambuco?**

## Estrutura

```
mini-projeto-prf/
├── data/                       18 arquivos .zip da PRF (baixados pelo script 00)
├── resultados/                 relatório de carga + uma resposta JSON por pergunta
├── painel-web/                 o painel como site estático (HTML + d3 + dados/), publicado na Render
├── render.yaml                 configuração do Static Site na Render
└── scripts/
    ├── config.py               conexão, caminhos, anos e mapa estado -> região
    ├── taxonomia.py            classificação das 91 causas da PRF em categorias e temas
    ├── 00_baixar_dados.py      baixa os arquivos oficiais (2017-2025, por ocorrência e por pessoa)
    ├── 01_criar_colecoes.py    coleções com validação $jsonSchema
    ├── 02_etl_carga.py         ETL: limpa, junta pessoas e veículos no acidente, carrega + índices
    ├── 03_questoes.py          as 10 perguntas (aggregation pipelines)
    ├── 04_indices.py           experimento: 3 planos de execução com explain()
    ├── 05_exportar_painel.py   gera os dados agregados do painel visual (resultados/painel/)
    └── 06_preparar_site.py     copia esses dados, só com as linhas, para painel-web/dados/
```

## Como rodar (Windows)

Pré-requisitos: **MongoDB 7.0 ou mais recente** em `localhost:27017` (o `$median` exige 7.0+), Python 3.10+ e cerca de 1,5 GB livres para o banco.

```powershell
cd mini-projeto-prf
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

cd scripts
py 00_baixar_dados.py      # só na primeira vez (~110 MB)
py 01_criar_colecoes.py
py 02_etl_carga.py         # ~1 a 3 minutos
py 03_questoes.py
py 04_indices.py
py 05_exportar_painel.py   # só se quiser regerar os dados do painel
py 06_preparar_site.py     # leva os dados novos para o site (não precisa do MongoDB)
```

O banco usado é `prf`, separado do `cinema` do exemplo do professor. Para usar outro, defina `MONGO_URI` e `MONGO_DB`.

## Modelo de documentos

| Coleção | Documentos | Conteúdo |
|---|---|---|
| `acidentes` | 632.713 | acidente com local (GeoJSON), condições, totais, **veículos com seus ocupantes** e pessoas fora de veículo embutidos |
| `causas` | 91 | classificação de cada causa da PRF em categoria e tema, ligada por `$lookup` |

## Recursos do MongoDB usados

`$jsonSchema` · documentos aninhados em dois níveis (acidente → veículos → ocupantes) · `$reduce`/`$map`/`$filter`/`$switch` · `$unwind` · `$group` em duas etapas · `$bucket` · `$facet` · `$lookup` · `$setWindowFields` · `$median` · `$hour`/`$dayOfWeek` · índice `2dsphere` com `$geoWithin` · índice composto (regra ESR), `hint()` e `explain()`.

## Painel na web (Render)

A pasta `painel-web/` é o painel como site estático: `index.html`, o código dos gráficos em `js/` (com d3) e os dados agregados em `dados/`. O site não acessa o MongoDB. Os números vêm dos arquivos gerados pelos scripts 05 e 06, por isso pode ficar num Static Site gratuito.

**Ver no próprio PC** (abrir o `index.html` direto do disco não carrega os dados):

```powershell
cd painel-web
py -m http.server 8000      # e abra http://localhost:8000
```

**Publicar na Render**

1. Suba a pasta `mini-projeto-prf` para um repositório no GitHub. Os `.zip` de `data/` ficam de fora pelo `.gitignore`.
   ```powershell
   git init
   git add .
   git commit -m "Mini-projeto PRF com painel"
   gh repo create mini-projeto-prf --public --source . --push
   ```
2. Na Render, clique em **New > Blueprint**, escolha o repositório e confirme. O `render.yaml` já diz que é um Static Site publicado a partir de `painel-web/`.
   Sem o Blueprint, use **New > Static Site**, com Build Command `echo ok` e Publish Directory `painel-web`.
3. A Render dá um endereço como `https://painel-acidentes-prf.onrender.com`. Cada push na branch principal publica de novo.

**Atualizar os dados:** `py 05_exportar_painel.py`, depois `py 06_preparar_site.py`, depois commit e push.

**Link já filtrado:** o filtro fica no endereço. Por exemplo, `.../#uf=PE&de=2021&ate=2025` abre o painel em Pernambuco, de 2021 a 2025.
