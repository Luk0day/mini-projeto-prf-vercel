"""Etapa 1 — cria as coleções com validação ($jsonSchema).

MODELO DE DOCUMENTOS
  acidentes { _id, data, ano, dia_semana,
              local{uf, regiao, br, km, municipio, localizacao (GeoJSON)},
              causa, tipo, tipo_grupo, classificacao,
              condicoes{fase_dia, clima, tipo_pista, tracado[ ], area_urbana, sentido},
              totais{pessoas, mortos, feridos_leves, feridos_graves, ilesos, veiculos},
              veiculos[ {id, tipo, marca, ano_fabricacao, ocupantes[ {id, papel, estado, idade, sexo} ]} ],
              sem_veiculo[ {id, papel, estado, idade, sexo} ],     (pedestres, testemunhas, cavaleiros)
              problemas_qualidade[ ] }
  causas    { _id (descrição da PRF), categoria, tema }

Por que um documento por acidente com veículos e pessoas EMBUTIDOS?
  - O boletim da PRF é um registro único: o acidente, os veículos e as pessoas só
    existem juntos e são sempre lidos juntos.
  - Os dois CSVs da PRF (por ocorrência e por pessoa) repetem os dados do local em
    cada pessoa. Embutir elimina essa repetição.
  - Um acidente tem poucos veículos (no máximo algumas dezenas num engavetamento),
    então o documento não cresce sem limite.
Por que `causas` é uma coleção separada?
  - É uma tabela de classificação criada pelo projeto, compartilhada por 600 mil
    acidentes e que pode mudar sem mexer neles. É ligada por $lookup quando preciso.
"""
from config import ANOS, REGIAO_DO_ESTADO, REGIOES, get_db

db = get_db()
for nome in ["acidentes", "causas"]:
    db.drop_collection(nome)

ponto_geo = {  # GeoJSON: {"type": "Point", "coordinates": [longitude, latitude]}
    "bsonType": ["object", "null"],
    "required": ["type", "coordinates"],
    "properties": {
        "type": {"enum": ["Point"]},
        "coordinates": {"bsonType": "array", "minItems": 2, "maxItems": 2,
                        "items": {"bsonType": "double"}}}}

pessoa = {
    "bsonType": "object",
    "required": ["papel"],
    "properties": {
        "papel": {"enum": ["Condutor", "Passageiro", "Pedestre", "Testemunha", "Cavaleiro"]},
        "estado": {"enum": ["Ileso", "Lesões Leves", "Lesões Graves", "Óbito", None]},
        "idade": {"bsonType": ["int", "null"], "minimum": 1, "maximum": 100},
        "sexo": {"enum": ["Masculino", "Feminino", None]}}}

inteiro_nao_negativo = {"bsonType": "int", "minimum": 0}

db.create_collection("acidentes", validator={"$jsonSchema": {
    "bsonType": "object",
    "required": ["data", "ano", "local", "classificacao", "totais", "veiculos", "sem_veiculo",
                 "problemas_qualidade"],
    "properties": {
        "data": {"bsonType": "date"},
        "ano": {"bsonType": "int", "minimum": min(ANOS), "maximum": max(ANOS)},
        "local": {
            "bsonType": "object",
            "required": ["uf", "regiao", "br"],
            "properties": {
                "uf": {"enum": sorted(REGIAO_DO_ESTADO)},
                "regiao": {"enum": list(REGIOES)},
                "br": {"bsonType": ["int", "null"], "minimum": 1},
                "km": {"bsonType": ["double", "null"], "minimum": 0},
                "localizacao": ponto_geo}},
        "classificacao": {"enum": ["Sem Vítimas", "Com Vítimas Feridas", "Com Vítimas Fatais"]},
        "condicoes": {
            "bsonType": "object",
            "properties": {"tracado": {"bsonType": "array", "items": {"bsonType": "string"}},
                           "area_urbana": {"bsonType": ["bool", "null"]}}},
        "totais": {
            "bsonType": "object",
            "required": ["pessoas", "mortos", "feridos_leves", "feridos_graves", "veiculos"],
            "properties": {k: inteiro_nao_negativo for k in
                           ["pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "veiculos"]}},
        "veiculos": {
            "bsonType": "array",
            "items": {"bsonType": "object",
                      "required": ["ocupantes"],
                      "properties": {"ano_fabricacao": {"bsonType": ["int", "null"], "minimum": 1900},
                                     "ocupantes": {"bsonType": "array", "items": pessoa}}}},
        "sem_veiculo": {"bsonType": "array", "items": pessoa},
        "problemas_qualidade": {"bsonType": "array", "items": {"bsonType": "string"}},
    }}}, validationAction="error")

db.create_collection("causas", validator={"$jsonSchema": {
    "bsonType": "object",
    "required": ["categoria", "tema"],
    "properties": {"categoria": {"enum": ["Condutor", "Pedestre", "Via", "Veículo", "Ambiente",
                                          "Animais", "Outros"]},
                   "tema": {"bsonType": "string"}}}})

print("Coleções criadas:", sorted(db.list_collection_names()))

# Prova de que a validação funciona: UF inexistente e idade 2017 são rejeitadas
try:
    db.acidentes.insert_one({"data": None, "ano": 2017, "local": {"uf": "XX", "regiao": "Sul", "br": 101},
                             "classificacao": "Sem Vítimas", "totais": {}, "veiculos": [],
                             "sem_veiculo": [{"papel": "Pedestre", "idade": 2017}],
                             "problemas_qualidade": []})
except Exception as e:
    print("Documento inválido rejeitado:", type(e).__name__)
