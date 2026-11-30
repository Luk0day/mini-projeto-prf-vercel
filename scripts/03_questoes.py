"""Perguntas de negócio respondidas com aggregation pipelines.

Tema: onde, quando e como se morre nas rodovias federais, com foco em Pernambuco.
Base: 632 mil acidentes registrados pela PRF de 2017 a 2025.

Q1. Como evoluíram acidentes e mortes de 2017 a 2025?
Q2. Em quais estados os acidentes são mais letais?
Q3. Quais trechos de rodovia mais matam em Pernambuco?
Q4. Em que horário os acidentes mais matam?
Q5. Quais tipos de acidente mais matam?
Q6. Quais causas estão por trás das mortes? (2021-2025, com $lookup em `causas`)
Q7. Quem morre: motociclistas, pedestres, ocupantes de carro?
Q8. Qual o perfil (idade e sexo) das vítimas fatais?
Q9. A pista simples mata mais que a duplicada?
Q10. Quão perigoso é o trecho da BR-101 perto de Palmares? (consulta geoespacial)

LETALIDADE = mortos por 100 acidentes. Mede a gravidade, não a quantidade:
um estado pode ter poucos acidentes e muitos mortos em cada um.

Rode de dentro da pasta scripts:  py 03_questoes.py
Cada resposta também é salva em resultados/qN.json.
"""
import json
import os

from config import RESULTS_DIR, get_db

db = get_db()


def titulo(texto):
    print("\n" + "=" * 78)
    print(texto)
    print("=" * 78)


def salvar(nome, dados):
    with open(os.path.join(RESULTS_DIR, f"{nome}.json"), "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=2, ensure_ascii=False, default=str)


def num(v, casas=0):
    """Formato brasileiro: 12345.6 -> 12.345,6"""
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def letalidade(mortos="$mortos", acidentes="$acidentes"):
    """Expressão: mortos por 100 acidentes."""
    return {"$multiply": [100, {"$divide": [mortos, acidentes]}]}


def pct(condicao):
    """Média de (100 se verdadeiro, 0 se falso) = percentual de documentos que atendem."""
    return {"$avg": {"$cond": [condicao, 100, 0]}}


# Estágio reaproveitado em Q7 e Q8: transforma cada acidente numa lista de pessoas
# (ocupantes de cada veículo + quem estava fora de veículo), já com o tipo de usuário.
# $reduce percorre os veículos e vai concatenando os ocupantes de cada um;
# $map reescreve cada pessoa; $switch é o "if/elif" do MongoDB.
GRUPO_DO_VEICULO = {"$switch": {"branches": [
    {"case": {"$in": ["$$this.tipo", ["Motocicleta", "Motoneta", "Ciclomotor", "Triciclo", "Quadriciclo"]]},
     "then": "Moto"},
    {"case": {"$in": ["$$this.tipo", ["Automóvel", "Caminhonete", "Camioneta", "Utilitário"]]},
     "then": "Carro, caminhonete ou utilitário"},
    {"case": {"$in": ["$$this.tipo", ["Caminhão", "Caminhão-trator", "Semireboque", "Reboque",
                                      "Chassi-plataforma"]]}, "then": "Caminhão"},
    {"case": {"$in": ["$$this.tipo", ["Ônibus", "Micro-ônibus"]]}, "then": "Ônibus"},
    {"case": {"$eq": ["$$this.tipo", "Bicicleta"]}, "then": "Bicicleta"}],
    "default": "Outros veículos"}}
PESSOAS = [
    {"$project": {"local": 1, "pessoas": {"$concatArrays": [
        {"$reduce": {"input": "$veiculos", "initialValue": [], "in": {"$concatArrays": [
            "$$value",
            {"$map": {"input": "$$this.ocupantes", "as": "o", "in": {
                "usuario": GRUPO_DO_VEICULO, "papel": "$$o.papel", "estado": "$$o.estado",
                "idade": "$$o.idade", "sexo": "$$o.sexo"}}}]}}},
        # fora de veículo: pedestres e cavaleiros (testemunhas não são vítimas e ficam de fora)
        {"$map": {"input": {"$filter": {"input": "$sem_veiculo", "as": "s",
                                        "cond": {"$ne": ["$$s.papel", "Testemunha"]}}},
                  "as": "s", "in": {"usuario": {"$cond": [{"$eq": ["$$s.papel", "Pedestre"]}, "Pedestre",
                                                          "Cavaleiro"]},
                                    "papel": "$$s.papel", "estado": "$$s.estado",
                                    "idade": "$$s.idade", "sexo": "$$s.sexo"}}}]}}},
    {"$unwind": "$pessoas"},
]

# ===========================================================================
# Q1 — Como evoluíram acidentes e mortes de 2017 a 2025?
# ===========================================================================
titulo("Q1. Como evoluíram acidentes e mortes de 2017 a 2025?")
q1 = list(db.acidentes.aggregate([
    {"$group": {"_id": "$ano", "acidentes": {"$sum": 1}, "mortos": {"$sum": "$totais.mortos"},
                "feridos_graves": {"$sum": "$totais.feridos_graves"}}},
    {"$addFields": {"letalidade": letalidade()}},
    {"$sort": {"_id": 1}},
]))
print(f"{'Ano':5s} {'Acidentes':>10s} {'Mortos':>8s} {'Feridos graves':>15s} {'Mortos/100 acid.':>17s}")
for d in q1:
    print(f"{d['_id']:<5d} {num(d['acidentes']):>10s} {num(d['mortos']):>8s} {num(d['feridos_graves']):>15s} "
          f"{num(d['letalidade'], 2):>17s}")
total_mortos = sum(d["mortos"] for d in q1)
print(f"\nTotal: {num(sum(d['acidentes'] for d in q1))} acidentes e {num(total_mortos)} mortos")
salvar("q1_evolucao_anual", q1)

# ===========================================================================
# Q2 — Em quais estados os acidentes são mais letais?
# ===========================================================================
titulo("Q2. Em quais estados os acidentes são mais letais?")
q2 = list(db.acidentes.aggregate([
    {"$group": {"_id": "$local.uf", "regiao": {"$first": "$local.regiao"},
                "acidentes": {"$sum": 1}, "mortos": {"$sum": "$totais.mortos"}}},
    {"$addFields": {"letalidade": letalidade()}},
    {"$sort": {"letalidade": -1, "_id": 1}},
]))
print(f"{'UF':3s} {'Região':13s} {'Acidentes':>10s} {'Mortos':>7s} {'Mortos/100 acid.':>17s}")
for d in q2:
    print(f"{d['_id']:3s} {d['regiao']:13s} {num(d['acidentes']):>10s} {num(d['mortos']):>7s} "
          f"{num(d['letalidade'], 1):>17s}")
q2r = list(db.acidentes.aggregate([
    {"$group": {"_id": "$local.regiao", "acidentes": {"$sum": 1}, "mortos": {"$sum": "$totais.mortos"}}},
    {"$addFields": {"letalidade": letalidade()}},
    {"$sort": {"letalidade": -1}},
]))
print("\nPor região:", "  ".join(f"{d['_id']} {num(d['letalidade'], 1)}" for d in q2r))
brasil = sum(d["mortos"] for d in q2) / sum(d["acidentes"] for d in q2) * 100
print(f"Brasil: {num(brasil, 1)} mortos por 100 acidentes")
salvar("q2_letalidade_por_estado", {"estados": q2, "regioes": q2r, "brasil": brasil})

# ===========================================================================
# Q3 — Quais trechos de rodovia mais matam em Pernambuco?
# ===========================================================================
titulo("Q3. Quais trechos de rodovia mais matam em Pernambuco? (trechos de 10 km, 2017-2025)")
q3 = list(db.acidentes.aggregate([
    {"$match": {"local.uf": "PE", "local.br": {"$ne": None}}},  # sem BR não há trecho
    # trecho = km arredondado para baixo de 10 em 10 (km 67,4 -> trecho 60 a 70)
    {"$addFields": {"trecho": {"$multiply": [{"$floor": {"$divide": ["$local.km", 10]}}, 10]}}},
    # 1º agrupamento: por trecho E município, para descobrir o município principal de cada trecho
    {"$group": {"_id": {"br": "$local.br", "trecho": "$trecho", "municipio": "$local.municipio"},
                "acidentes": {"$sum": 1}, "mortos": {"$sum": "$totais.mortos"}}},
    {"$sort": {"acidentes": -1}},
    # 2º agrupamento: por trecho; como está ordenado, $first pega o município com mais acidentes
    {"$group": {"_id": {"br": "$_id.br", "trecho": "$_id.trecho"},
                "municipio_principal": {"$first": "$_id.municipio"},
                "acidentes": {"$sum": "$acidentes"}, "mortos": {"$sum": "$mortos"}}},
    {"$addFields": {"letalidade": letalidade()}},
    {"$sort": {"mortos": -1, "acidentes": -1}},
    {"$limit": 10},
]))
print(f"{'Rodovia e trecho':22s} {'Município principal':24s} {'Acidentes':>10s} {'Mortos':>7s} {'Mortos/100':>11s}")
for d in q3:
    t = d["_id"]["trecho"]
    d["rotulo"] = f"BR-{d['_id']['br']} km {t:.0f}-{t + 10:.0f}"
    print(f"{d['rotulo']:22s} {d['municipio_principal'][:24]:24s} {num(d['acidentes']):>10s} "
          f"{num(d['mortos']):>7s} {num(d['letalidade'], 1):>11s}")
pe = db.acidentes.aggregate([{"$match": {"local.uf": "PE", "local.br": {"$ne": None}}}, {"$group": {
    "_id": "$local.br", "mortos": {"$sum": "$totais.mortos"}}}, {"$sort": {"mortos": -1}}])
pe = list(pe)
print("\nMortos por rodovia em PE:", "  ".join(f"BR-{d['_id']} {num(d['mortos'])}" for d in pe[:6]))
salvar("q3_trechos_pe", {"trechos": q3, "por_rodovia": pe})

# ===========================================================================
# Q4 — Em que horário os acidentes mais matam?
# ===========================================================================
titulo("Q4. Em que horário os acidentes mais matam?")
q4 = db.acidentes.aggregate([{"$facet": {
    # $hour extrai a hora (0 a 23) da data do acidente
    "por_hora": [
        {"$group": {"_id": {"$hour": "$data"}, "acidentes": {"$sum": 1},
                    "mortos": {"$sum": "$totais.mortos"}}},
        {"$addFields": {"letalidade": letalidade()}},
        {"$sort": {"_id": 1}}],
    "por_fase_do_dia": [
        {"$group": {"_id": "$condicoes.fase_dia", "acidentes": {"$sum": 1},
                    "mortos": {"$sum": "$totais.mortos"}}},
        {"$addFields": {"letalidade": letalidade()}},
        {"$sort": {"letalidade": -1}}],
    # $dayOfWeek: 1 = domingo ... 7 = sábado
    "fim_de_semana": [
        {"$group": {"_id": {"$in": [{"$dayOfWeek": "$data"}, [1, 7]]}, "acidentes": {"$sum": 1},
                    "mortos": {"$sum": "$totais.mortos"}}},
        {"$addFields": {"letalidade": letalidade()}},
        {"$sort": {"_id": 1}}],  # false (seg-sex) antes de true (sáb/dom)
}}]).next()
print(f"{'Hora':5s} {'Acidentes':>10s} {'Mortos':>7s} {'Mortos/100':>11s}")
for d in q4["por_hora"]:
    print(f"{d['_id']:02d}h  {num(d['acidentes']):>10s} {num(d['mortos']):>7s} {num(d['letalidade'], 1):>11s}")
print("\nFase do dia:", "  ".join(f"{d['_id']} {num(d['letalidade'], 1)}" for d in q4["por_fase_do_dia"]))
print("Fim de semana:", "  ".join(f"{'sáb/dom' if d['_id'] else 'seg-sex'} {num(d['letalidade'], 1)}"
                                  for d in q4["fim_de_semana"]))
salvar("q4_horario", q4)

# ===========================================================================
# Q5 — Quais tipos de acidente mais matam?
# ===========================================================================
titulo("Q5. Quais tipos de acidente mais matam?")
q5 = list(db.acidentes.aggregate([
    {"$match": {"tipo_grupo": {"$ne": None}}},
    {"$group": {"_id": "$tipo_grupo", "acidentes": {"$sum": 1}, "mortos": {"$sum": "$totais.mortos"}}},
    {"$addFields": {"letalidade": letalidade()}},
    {"$setWindowFields": {"output": {"total_mortos": {
        "$sum": "$mortos", "window": {"documents": ["unbounded", "unbounded"]}}}}},
    {"$addFields": {"pct_das_mortes": {"$multiply": [100, {"$divide": ["$mortos", "$total_mortos"]}]}}},
    {"$sort": {"mortos": -1}},
]))
print(f"{'Tipo':32s} {'Acidentes':>10s} {'Mortos':>7s} {'% das mortes':>13s} {'Mortos/100':>11s}")
for d in q5:
    print(f"{d['_id'][:32]:32s} {num(d['acidentes']):>10s} {num(d['mortos']):>7s} "
          f"{num(d['pct_das_mortes'], 1):>12s}% {num(d['letalidade'], 1):>11s}")
salvar("q5_tipos", q5)

# ===========================================================================
# Q6 — Quais causas estão por trás das mortes? (2021-2025)
# ===========================================================================
titulo("Q6. Quais causas estão por trás das mortes? (2021-2025, lista de causas atual da PRF)")
q6 = list(db.acidentes.aggregate([
    # a lista de causas da PRF mudou em 2020: comparamos só os anos com a lista atual
    {"$match": {"ano": {"$gte": 2021}, "causa": {"$ne": None}}},
    {"$group": {"_id": "$causa", "acidentes": {"$sum": 1}, "mortos": {"$sum": "$totais.mortos"}}},
    # $lookup: junta cada causa com sua classificação na coleção `causas` (como um JOIN)
    {"$lookup": {"from": "causas", "localField": "_id", "foreignField": "_id", "as": "c"}},
    {"$unwind": "$c"},
    {"$group": {"_id": "$c.tema", "categoria": {"$first": "$c.categoria"},
                "acidentes": {"$sum": "$acidentes"}, "mortos": {"$sum": "$mortos"}}},
    {"$addFields": {"letalidade": letalidade()}},
    {"$setWindowFields": {"output": {"total_mortos": {
        "$sum": "$mortos", "window": {"documents": ["unbounded", "unbounded"]}}}}},
    {"$addFields": {"pct_das_mortes": {"$multiply": [100, {"$divide": ["$mortos", "$total_mortos"]}]}}},
    {"$sort": {"mortos": -1}},
]))
print(f"{'Tema da causa':30s} {'Categoria':10s} {'Acidentes':>10s} {'Mortos':>7s} {'% mortes':>9s} {'Mortos/100':>11s}")
for d in q6:
    print(f"{d['_id'][:30]:30s} {d['categoria']:10s} {num(d['acidentes']):>10s} {num(d['mortos']):>7s} "
          f"{num(d['pct_das_mortes'], 1):>8s}% {num(d['letalidade'], 1):>11s}")
salvar("q6_causas", q6)

# ===========================================================================
# Q7 — Quem morre: motociclistas, pedestres, ocupantes de carro?
# ===========================================================================
titulo("Q7. Quem morre: motociclistas, pedestres, ocupantes de carro?")
q7 = list(db.acidentes.aggregate(PESSOAS + [
    {"$group": {"_id": "$pessoas.usuario", "pessoas": {"$sum": 1},
                "mortos": {"$sum": {"$cond": [{"$eq": ["$pessoas.estado", "Óbito"]}, 1, 0]}}}},
    {"$addFields": {"mortos_por_100_envolvidos": letalidade("$mortos", "$pessoas")}},
    {"$setWindowFields": {"output": {
        "total_pessoas": {"$sum": "$pessoas", "window": {"documents": ["unbounded", "unbounded"]}},
        "total_mortos": {"$sum": "$mortos", "window": {"documents": ["unbounded", "unbounded"]}}}}},
    {"$addFields": {"pct_dos_envolvidos": {"$multiply": [100, {"$divide": ["$pessoas", "$total_pessoas"]}]},
                    "pct_das_mortes": {"$multiply": [100, {"$divide": ["$mortos", "$total_mortos"]}]}}},
    {"$sort": {"mortos": -1}},
], allowDiskUse=True))
print(f"{'Usuário da via':32s} {'Envolvidos':>11s} {'% envolv.':>10s} {'Mortos':>7s} {'% mortes':>9s} {'Mortos/100 envolv.':>19s}")
for d in q7:
    print(f"{d['_id']:32s} {num(d['pessoas']):>11s} {num(d['pct_dos_envolvidos'], 1):>9s}% {num(d['mortos']):>7s} "
          f"{num(d['pct_das_mortes'], 1):>8s}% {num(d['mortos_por_100_envolvidos'], 1):>19s}")
salvar("q7_usuarios", q7)

# ===========================================================================
# Q8 — Qual o perfil (idade e sexo) das vítimas fatais?
# ===========================================================================
titulo("Q8. Qual o perfil (idade e sexo) das vítimas fatais?")
q8 = db.acidentes.aggregate([
    {"$match": {"totais.mortos": {"$gt": 0}}},  # só acidentes com morte: bem menos documentos
    *PESSOAS,
    {"$match": {"pessoas.estado": "Óbito"}},
    {"$facet": {
        "sexo": [{"$group": {"_id": "$pessoas.sexo", "mortos": {"$sum": 1}}}, {"$sort": {"mortos": -1}}],
        "papel": [{"$group": {"_id": "$pessoas.papel", "mortos": {"$sum": 1}}}, {"$sort": {"mortos": -1}}],
        "idade": [
            {"$match": {"pessoas.idade": {"$ne": None}}},
            {"$bucket": {"groupBy": "$pessoas.idade", "boundaries": [1, 18, 25, 35, 45, 60, 101],
                         "output": {"mortos": {"$sum": 1}}}}],
        "idade_mediana": [
            {"$match": {"pessoas.idade": {"$ne": None}}},
            {"$group": {"_id": None, "mediana": {"$median": {"input": "$pessoas.idade", "method": "approximate"}},
                        "com_idade": {"$sum": 1}}}],
    }},
]).next()
total_q8 = sum(d["mortos"] for d in q8["sexo"])
print("Sexo:", "  ".join(f"{d['_id'] or 'não informado'} {num(d['mortos'])} ({num(d['mortos'] / total_q8 * 100, 1)}%)"
                         for d in q8["sexo"]))
print("Papel:", "  ".join(f"{d['_id']} {num(d['mortos'])}" for d in q8["papel"]))
faixas = {1: "até 17", 18: "18 a 24", 25: "25 a 34", 35: "35 a 44", 45: "45 a 59", 60: "60 ou mais"}
com_idade = q8["idade_mediana"][0]["com_idade"]
print(f"Idade (mediana {q8['idade_mediana'][0]['mediana']:.0f} anos; {num(com_idade)} vítimas com idade informada):")
for d in q8["idade"]:
    d["faixa"] = faixas[d["_id"]]
    print(f"  {d['faixa']:11s} {num(d['mortos']):>7s}  {num(d['mortos'] / com_idade * 100, 1):>5s}%")
salvar("q8_perfil_vitimas", q8)

# ===========================================================================
# Q9 — A pista simples mata mais que a duplicada?
# ===========================================================================
titulo("Q9. A pista simples mata mais que a duplicada?")
q9 = list(db.acidentes.aggregate([
    {"$match": {"condicoes.tipo_pista": {"$ne": None}}},
    {"$group": {"_id": "$condicoes.tipo_pista", "acidentes": {"$sum": 1}, "mortos": {"$sum": "$totais.mortos"},
                "colisoes_frontais": {"$sum": {"$cond": [{"$eq": ["$tipo_grupo", "Colisão frontal"]}, 1, 0]}},
                "mortos_em_frontais": {"$sum": {"$cond": [{"$eq": ["$tipo_grupo", "Colisão frontal"]},
                                                         "$totais.mortos", 0]}}}},
    {"$addFields": {"letalidade": letalidade(),
                    "letalidade_frontal": letalidade("$mortos_em_frontais", "$colisoes_frontais")}},
    {"$setWindowFields": {"output": {"total_mortos": {
        "$sum": "$mortos", "window": {"documents": ["unbounded", "unbounded"]}}}}},
    {"$addFields": {"pct_das_mortes": {"$multiply": [100, {"$divide": ["$mortos", "$total_mortos"]}]},
                    "pct_mortes_frontais": {"$multiply": [100, {"$divide": ["$mortos_em_frontais", "$mortos"]}]}}},
    {"$sort": {"mortos": -1}},
]))
print(f"{'Pista':9s} {'Acidentes':>10s} {'Mortos':>7s} {'% mortes':>9s} {'Mortos/100':>11s} {'Frontais':>9s} {'% mortes em frontais':>21s}")
for d in q9:
    print(f"{d['_id']:9s} {num(d['acidentes']):>10s} {num(d['mortos']):>7s} {num(d['pct_das_mortes'], 1):>8s}% "
          f"{num(d['letalidade'], 1):>11s} {num(d['colisoes_frontais']):>9s} {num(d['pct_mortes_frontais'], 1):>20s}%")
salvar("q9_tipo_de_pista", q9)

# ===========================================================================
# Q10 — Quão perigoso é o trecho da BR-101 perto de Palmares? (geoespacial)
# ===========================================================================
titulo("Q10. Quão perigoso é o trecho da BR-101 perto de Palmares? (raio de 15 km)")
# Ponto de referência: mediana das coordenadas dos acidentes registrados em Palmares (BR-101)
PALMARES = [-35.6043, -8.6904]  # [longitude, latitude]
RAIO_KM = 15
area = {"local.localizacao": {"$geoWithin": {"$centerSphere": [PALMARES, RAIO_KM / 6378.1]}}}
q10 = db.acidentes.aggregate([
    {"$match": area},  # usa o índice 2dsphere criado no ETL
    {"$facet": {
        "resumo": [{"$group": {"_id": None, "acidentes": {"$sum": 1}, "mortos": {"$sum": "$totais.mortos"},
                               "feridos_graves": {"$sum": "$totais.feridos_graves"}}},
                   {"$addFields": {"letalidade": letalidade()}}],
        "municipios": [{"$group": {"_id": "$local.municipio", "acidentes": {"$sum": 1},
                                   "mortos": {"$sum": "$totais.mortos"}}}, {"$sort": {"acidentes": -1}}],
        "tipos": [{"$group": {"_id": "$tipo_grupo", "acidentes": {"$sum": 1}, "mortos": {"$sum": "$totais.mortos"}}},
                  {"$sort": {"mortos": -1, "acidentes": -1}}, {"$limit": 5}],
    }},
]).next()
r = q10["resumo"][0]
print(f"{num(r['acidentes'])} acidentes, {num(r['mortos'])} mortos e {num(r['feridos_graves'])} feridos graves "
      f"em 9 anos  ->  {num(r['letalidade'], 1)} mortos por 100 acidentes (Brasil: {num(brasil, 1)})")
print("Municípios:", "  ".join(f"{d['_id']} {d['acidentes']}" for d in q10["municipios"]))
print("Tipos que mais mataram:", "  ".join(f"{d['_id']} ({d['mortos']} mortos)" for d in q10["tipos"]))
salvar("q10_palmares", q10)
