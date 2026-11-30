"""Etapa 5 — exporta os dados agregados que alimentam o painel visual.

Cada arquivo sai em resultados/painel/<nome>.json no formato {rows, meta}:
  rows -> linhas já agregadas por ano e UF, para o painel filtrar por estado e período
  meta -> o código deste script e a entrada usada, para quem quiser conferir

Arquivos gerados:
  ano_uf      acidentes, mortos e feridos graves por ano e UF
  hora_uf     acidentes e mortos por hora do dia, ano e UF
  tipo_uf     acidentes e mortos por tipo de acidente (tipo_grupo), ano e UF
  pista_uf    acidentes, mortos e colisões frontais por tipo de pista, ano e UF
  usuario_uf  pessoas envolvidas e mortas por tipo de usuário da via, ano e UF
  causa_uf    acidentes e mortos por tema de causa (2021-2025), ano e UF
  idade_uf    vítimas fatais por faixa etária, sexo, ano e UF
  trechos     os 40 trechos de 10 km com mais mortes em cada UF, por ano
  mapa        acidentes com morte por quadrado de 0,25° (~28 km), ano e UF

Rode de dentro da pasta scripts, depois do ETL:  py 05_exportar_painel.py
"""
import json
import os

from config import RESULTS_DIR, get_db

db = get_db()
SAIDA = os.path.join(RESULTS_DIR, "painel")
os.makedirs(SAIDA, exist_ok=True)
with open(os.path.abspath(__file__), encoding="utf-8") as f:
    CODIGO = f.read()  # o próprio script vai junto em cada arquivo
META = [{"label": "05_exportar_painel.py", "value": CODIGO, "type": "code", "lang": "python"},
        {"label": "Entrada", "value": "Banco prf no MongoDB, carregado por 02_etl_carga.py a partir dos "
                                      "18 arquivos de dados abertos da PRF (2017 a 2025)"}]


def exportar(nome, pipeline, colunas):
    linhas = [{c: d["_id"].get(c, d.get(c)) if c in d["_id"] else d.get(c) for c in colunas}
              for d in db.acidentes.aggregate(pipeline, allowDiskUse=True)]
    linhas.sort(key=lambda r: tuple("" if r[c] is None else r[c] for c in colunas[:3]))
    with open(os.path.join(SAIDA, f"{nome}.json"), "w", encoding="utf-8") as f:
        json.dump({"rows": linhas, "meta": META}, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{nome:11s} {len(linhas):>6,} linhas  {os.path.getsize(os.path.join(SAIDA, nome + '.json')) / 1e3:>7.0f} KB")


def soma(campo):
    return {"$sum": campo}


MORTOS = soma("$totais.mortos")
ACIDENTES = soma(1)

exportar("ano_uf", [
    {"$group": {"_id": {"ano": "$ano", "uf": "$local.uf", "regiao": "$local.regiao"},
                "acidentes": ACIDENTES, "mortos": MORTOS, "feridos_graves": soma("$totais.feridos_graves")}},
], ["ano", "uf", "regiao", "acidentes", "mortos", "feridos_graves"])

exportar("hora_uf", [
    {"$group": {"_id": {"ano": "$ano", "uf": "$local.uf", "hora": {"$hour": "$data"}},
                "acidentes": ACIDENTES, "mortos": MORTOS}},
], ["ano", "uf", "hora", "acidentes", "mortos"])

exportar("tipo_uf", [
    {"$match": {"tipo_grupo": {"$ne": None}}},
    {"$group": {"_id": {"ano": "$ano", "uf": "$local.uf", "tipo": "$tipo_grupo"},
                "acidentes": ACIDENTES, "mortos": MORTOS}},
], ["ano", "uf", "tipo", "acidentes", "mortos"])

exportar("pista_uf", [
    {"$match": {"condicoes.tipo_pista": {"$ne": None}}},
    {"$group": {"_id": {"ano": "$ano", "uf": "$local.uf", "pista": "$condicoes.tipo_pista"},
                "acidentes": ACIDENTES, "mortos": MORTOS,
                "frontais": soma({"$cond": [{"$eq": ["$tipo_grupo", "Colisão frontal"]}, 1, 0]}),
                "mortos_frontais": soma({"$cond": [{"$eq": ["$tipo_grupo", "Colisão frontal"]},
                                                   "$totais.mortos", 0]})}},
], ["ano", "uf", "pista", "acidentes", "mortos", "frontais", "mortos_frontais"])

# Mesma classificação de pessoas da Q7 em 03_questoes.py
GRUPO = {"$switch": {"branches": [
    {"case": {"$in": ["$$v.tipo", ["Motocicleta", "Motoneta", "Ciclomotor", "Triciclo", "Quadriciclo"]]},
     "then": "Moto"},
    {"case": {"$in": ["$$v.tipo", ["Automóvel", "Caminhonete", "Camioneta", "Utilitário"]]},
     "then": "Carro, caminhonete ou utilitário"},
    {"case": {"$in": ["$$v.tipo", ["Caminhão", "Caminhão-trator", "Semireboque", "Reboque",
                                   "Chassi-plataforma"]]}, "then": "Caminhão"},
    {"case": {"$in": ["$$v.tipo", ["Ônibus", "Micro-ônibus"]]}, "then": "Ônibus"},
    {"case": {"$eq": ["$$v.tipo", "Bicicleta"]}, "then": "Bicicleta"}],
    "default": "Outros veículos"}}
PESSOAS = [
    {"$project": {"ano": 1, "local.uf": 1, "pessoas": {"$concatArrays": [
        {"$reduce": {"input": {"$map": {"input": "$veiculos", "as": "v", "in": {"$map": {
            "input": "$$v.ocupantes", "as": "o", "in": {
                "usuario": GRUPO, "estado": "$$o.estado", "idade": "$$o.idade", "sexo": "$$o.sexo"}}}}},
            "initialValue": [], "in": {"$concatArrays": ["$$value", "$$this"]}}},
        {"$map": {"input": {"$filter": {"input": "$sem_veiculo", "as": "s",
                                        "cond": {"$ne": ["$$s.papel", "Testemunha"]}}},
                  "as": "s", "in": {"usuario": {"$cond": [{"$eq": ["$$s.papel", "Pedestre"]}, "Pedestre",
                                                          "Cavaleiro"]},
                                    "estado": "$$s.estado", "idade": "$$s.idade", "sexo": "$$s.sexo"}}}]}}},
    {"$unwind": "$pessoas"},
]
OBITO = {"$eq": ["$pessoas.estado", "Óbito"]}

exportar("usuario_uf", PESSOAS + [
    {"$group": {"_id": {"ano": "$ano", "uf": "$local.uf", "usuario": "$pessoas.usuario"},
                "envolvidos": ACIDENTES, "mortos": soma({"$cond": [OBITO, 1, 0]})}},
], ["ano", "uf", "usuario", "envolvidos", "mortos"])

exportar("idade_uf", [{"$match": {"totais.mortos": {"$gt": 0}}}] + PESSOAS + [
    {"$match": {"pessoas.estado": "Óbito"}},
    {"$group": {"_id": {"ano": "$ano", "uf": "$local.uf",
                        "faixa": {"$switch": {"branches": [
                            {"case": {"$eq": ["$pessoas.idade", None]}, "then": "não informada"},
                            {"case": {"$lt": ["$pessoas.idade", 18]}, "then": "até 17"},
                            {"case": {"$lt": ["$pessoas.idade", 25]}, "then": "18 a 24"},
                            {"case": {"$lt": ["$pessoas.idade", 35]}, "then": "25 a 34"},
                            {"case": {"$lt": ["$pessoas.idade", 45]}, "then": "35 a 44"},
                            {"case": {"$lt": ["$pessoas.idade", 60]}, "then": "45 a 59"}],
                            "default": "60 ou mais"}},
                        "sexo": {"$ifNull": ["$pessoas.sexo", "não informado"]}},
                "mortos": ACIDENTES}},
], ["ano", "uf", "faixa", "sexo", "mortos"])

exportar("causa_uf", [
    # a PRF trocou a lista de causas em 2020: só 2021-2025 são comparáveis
    {"$match": {"ano": {"$gte": 2021}, "causa": {"$ne": None}}},
    {"$lookup": {"from": "causas", "localField": "causa", "foreignField": "_id", "as": "c"}},
    {"$unwind": "$c"},
    {"$group": {"_id": {"ano": "$ano", "uf": "$local.uf", "tema": "$c.tema", "categoria": "$c.categoria"},
                "acidentes": ACIDENTES, "mortos": MORTOS}},
], ["ano", "uf", "tema", "categoria", "acidentes", "mortos"])

# Trechos: escolhe os 40 trechos de 10 km com mais mortes em cada UF (2017-2025) e
# exporta cada um ano a ano, com o município onde o trecho tem mais acidentes.
TRECHO = {"$multiply": [{"$floor": {"$divide": ["$local.km", 10]}}, 10]}
escolhidos = list(db.acidentes.aggregate([
    {"$match": {"local.br": {"$ne": None}}},
    {"$group": {"_id": {"uf": "$local.uf", "br": "$local.br", "km_inicio": TRECHO, "municipio": "$local.municipio"},
                "acidentes": ACIDENTES, "mortos": MORTOS}},
    {"$sort": {"acidentes": -1}},
    {"$group": {"_id": {"uf": "$_id.uf", "br": "$_id.br", "km_inicio": "$_id.km_inicio"},
                "municipio": {"$first": "$_id.municipio"}, "mortos": soma("$mortos")}},
    {"$sort": {"mortos": -1}},
    {"$group": {"_id": "$_id.uf", "trechos": {"$push": {"br": "$_id.br", "km_inicio": "$_id.km_inicio",
                                                        "municipio": "$municipio"}}}},
    {"$project": {"trechos": {"$slice": ["$trechos", 40]}}},
]))
MUNICIPIO = {(e["_id"], t["br"], t["km_inicio"]): t["municipio"] for e in escolhidos for t in e["trechos"]}
exportar("trechos", [
    {"$match": {"local.br": {"$ne": None}}},
    {"$group": {"_id": {"uf": "$local.uf", "br": "$local.br", "km_inicio": TRECHO, "ano": "$ano"},
                "acidentes": ACIDENTES, "mortos": MORTOS}},
    {"$match": {"$or": [{"_id.uf": uf, "_id.br": br, "_id.km_inicio": km} for uf, br, km in MUNICIPIO]}},
], ["uf", "br", "km_inicio", "ano", "acidentes", "mortos"])
# acrescenta o município de cada trecho (calculado acima, no período todo)
caminho = os.path.join(SAIDA, "trechos.json")
with open(caminho, encoding="utf-8") as f:
    dados = json.load(f)
for r in dados["rows"]:
    r["km_inicio"] = int(r["km_inicio"])
    r["trecho"] = f"BR-{r['br']} km {r['km_inicio']} a {r['km_inicio'] + 10}"
    r["municipio"] = MUNICIPIO[(r["uf"], r["br"], r["km_inicio"])]
with open(caminho, "w", encoding="utf-8") as f:
    json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))

# Mapa: quadrados de 0,25° de lado com os acidentes que tiveram morte
QUADRADO = 0.25
exportar("mapa", [
    {"$match": {"totais.mortos": {"$gt": 0}, "local.localizacao": {"$ne": None}}},
    {"$project": {"ano": 1, "uf": "$local.uf", "mortos": "$totais.mortos",
                  "lon": {"$arrayElemAt": ["$local.localizacao.coordinates", 0]},
                  "lat": {"$arrayElemAt": ["$local.localizacao.coordinates", 1]}}},
    {"$group": {"_id": {"ano": "$ano", "uf": "$uf",
                        "lat": {"$multiply": [{"$floor": {"$divide": ["$lat", QUADRADO]}}, QUADRADO]},
                        "lon": {"$multiply": [{"$floor": {"$divide": ["$lon", QUADRADO]}}, QUADRADO]}},
                "acidentes_fatais": ACIDENTES, "mortos": soma("$mortos")}},
], ["ano", "uf", "lat", "lon", "acidentes_fatais", "mortos"])
