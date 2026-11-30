"""Etapa 4 — experimento de índice: a mesma consulta com três planos de execução.

Consulta típica de um painel da PRF: "acidentes na BR-232 em Pernambuco de 2023 a 2025,
do mais antigo ao mais recente".

  1. Sem índice ($natural) ........................... lê a coleção inteira (COLLSCAN)
  2. Índice {uf, br, km}, criado no ETL ................ acha a rodovia, mas precisa ler todos os
                                                          anos e ordenar em memória (SORT)
  3. Índice {uf, br, data}, seguindo a regra ESR ....... igualdade (uf, br) e depois a data, que
                                                          serve ao intervalo e à ordenação

O explain("executionStats") mostra docsExamined (documentos lidos), keysExamined
(entradas de índice lidas) e se houve etapa de SORT em memória.

Rode de dentro da pasta scripts:  py 04_indices.py
"""
from datetime import datetime

from config import get_db

db = get_db()
filtro = {"local.uf": "PE", "local.br": 232,
          "data": {"$gte": datetime(2023, 1, 1), "$lt": datetime(2026, 1, 1)}}
ESR = "uf_br_data"


def estagios(plano):
    """Lista os estágios do plano vencedor, do mais externo ao mais interno."""
    lista, e = [], plano["queryPlanner"]["winningPlan"]
    e = e.get("queryPlan", e)  # o MongoDB 7+ às vezes embrulha o plano em queryPlan
    while e:
        lista.append(e["stage"])
        e = e.get("inputStage")
    return " > ".join(lista)


def medir(rotulo, hint):
    plano = db.acidentes.find(filtro).sort("data", 1).hint(hint).explain()
    s = plano["executionStats"]
    print(f"{rotulo:30s} {estagios(plano):28s} docs={s['totalDocsExamined']:>7,} "
          f"chaves={s['totalKeysExamined']:>7,} devolvidos={s['nReturned']:>5,} tempo={s['executionTimeMillis']:>4} ms")


if ESR in db.acidentes.index_information():
    db.acidentes.drop_index(ESR)
db.acidentes.create_index([("local.uf", 1), ("local.br", 1), ("data", 1)], name=ESR)

medir("1. Sem índice", [("$natural", 1)])
medir("2. Índice {uf, br, km}", [("local.uf", 1), ("local.br", 1), ("local.km", 1)])
medir("3. Índice {uf, br, data} (ESR)", ESR)
