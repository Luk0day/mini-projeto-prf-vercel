"""Etapa 2 — ETL: lê os 18 arquivos da PRF (2017-2025), limpa, junta e carrega no MongoDB.

Para cada ano, o arquivo "por ocorrência" vira a base do documento e o arquivo
"por pessoa" é agrupado por acidente e por veículo e embutido nele.

Problemas de qualidade encontrados e tratados (contados no relatório de carga):
  L1 coordenada fora do Brasil (ex.: -1033382874) ... localizacao = null
  L2 rodovia "BR-0" (sem número de rodovia) ......... br = null e km = null
  C1 classificação ausente ........................ recalculada a partir de mortos e feridos
  C2 classificação incoerente com mortos/feridos .... recalculada (a contagem de vítimas prevalece)
  T1 tipo de acidente ausente ....................... tipo = null
  T2 tipo renomeado ao longo dos anos ............... original em `tipo`, comparável em `tipo_grupo`
  T3 traçado com vários valores ("Reta;Declive") .... vira lista em condicoes.tracado
  P1 idade fora de 1 a 100 (ex.: 2017, -1) .......... idade = null
  P3 idade 0 ........................................ idade = null (é o "não informado":
                                                       60 mil condutores aparecem com 0 anos)
  P2 sexo/estado físico "Não Informado"/"Ignorado" .. null
  V1 ano de fabricação 0 ou impossível .............. ano_fabricacao = null
  V2 marca "Não Informado/Não Informado" ............ marca = null
  V3 linha de veículo sem pessoa (pesid 0) .......... veículo com lista de ocupantes vazia
  V4 menos veículos listados do que o total informado .. só sinalizado (o arquivo por
                                                       pessoa não traz todos os veículos)
  I1 identificador em notação científica ("1e+05") .. convertido para inteiro (100000)
As correções que afetam o acidente ficam registradas em problemas_qualidade
(rastreabilidade); as demais aparecem só na contagem do relatório de carga.

Rode de dentro da pasta scripts:  py 02_etl_carga.py   (leva alguns minutos)
"""
import csv
import io
import json
import os
import zipfile
from collections import Counter, defaultdict
from datetime import datetime

from config import ANOS, DATA_DIR, REGIAO_DO_ESTADO, RESULTS_DIR, get_db
from taxonomia import CAUSAS, TIPO_GRUPO

db = get_db()
for c in ["acidentes", "causas"]:
    db[c].delete_many({})
log = Counter()

NULOS = {"", "NA", "Não Informado", "Ignorado", "Não Informado/Não Informado", "NA/NA"}


def ler_zip(nome):
    """Lê o único CSV de dentro do .zip. A PRF publica em latin-1 (ISO-8859-1),
    mas tentamos UTF-8 antes para o script não quebrar se isso mudar."""
    with zipfile.ZipFile(os.path.join(DATA_DIR, nome)) as z:
        bruto = z.read(z.namelist()[0])
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError:
        texto = bruto.decode("latin-1")
    return csv.DictReader(io.StringIO(texto), delimiter=";")


def texto(v):
    return None if v is None or v.strip() in NULOS else v.strip()


def numero(v):
    """A PRF usa vírgula como separador decimal: "34,9" -> 34.9"""
    v = texto(v)
    return None if v is None else float(v.replace(",", "."))


def inteiro(v):
    n = numero(v)
    return None if n is None else int(n)


def ident(v):
    """Identificadores redondos às vezes vêm em notação científica ("4e+05"),
    efeito de exportação do arquivo. Como são números exatos, a conversão é segura."""
    if "e" in v.lower():
        log["I1_id_em_notacao_cientifica"] += 1
        return int(float(v))
    return int(v)


def data_hora(d, h):
    fmt = "%Y-%m-%d" if "-" in d else "%d/%m/%Y"  # anos antigos usavam dd/mm/aaaa
    return datetime.strptime(f"{d} {h}", f"{fmt} %H:%M:%S")


def classificar(mortos, feridos):
    if mortos > 0:
        return "Com Vítimas Fatais"
    return "Com Vítimas Feridas" if feridos > 0 else "Sem Vítimas"


def montar_pessoa(r, problemas):
    idade = inteiro(r["idade"])
    if idade == 0:
        idade = None
        log["P3_idade_zero_tratada_como_ausente"] += 1
    if idade is not None and not 1 <= idade <= 100:
        idade = None
        problemas.add("idade_invalida")
        log["P1_idade_invalida"] += 1
    if texto(r["estado_fisico"]) is None:
        log["P2_estado_fisico_nao_informado"] += 1
    return {"id": ident(r["pesid"]), "papel": r["tipo_envolvido"],
            "estado": texto(r["estado_fisico"]), "idade": idade, "sexo": texto(r["sexo"])}


db.causas.insert_many([{"_id": c, "categoria": cat, "tema": tema} for c, (cat, tema) in CAUSAS.items()])

for ano in ANOS:
    # --- pessoas do ano, agrupadas por acidente -> veículo ----------------------
    veiculos = defaultdict(dict)       # id_acidente -> {id_veiculo: doc do veículo}
    sem_veiculo = defaultdict(list)    # id_acidente -> [pessoas fora de veículo]
    prob_pessoas = defaultdict(set)    # id_acidente -> problemas vindos das pessoas
    for r in ler_zip(f"acidentes_{ano}_pessoa.zip"):
        aid, vid = ident(r["id"]), ident(r["id_veiculo"])
        problemas = prob_pessoas[aid]
        if vid and vid not in veiculos[aid]:
            fab = inteiro(r["ano_fabricacao_veiculo"])
            if fab is not None and not 1900 <= fab <= ano + 1:
                fab = None
                problemas.add("ano_fabricacao_invalido")
                log["V1_ano_fabricacao_invalido"] += 1
            marca = texto(r["marca"])
            if marca is None:
                log["V2_marca_nao_informada"] += 1
            veiculos[aid][vid] = {"id": vid, "tipo": texto(r["tipo_veiculo"]), "marca": marca,
                                  "ano_fabricacao": fab, "ocupantes": []}
        if r["pesid"] in ("0", "") or texto(r["tipo_envolvido"]) is None:
            log["V3_linha_de_veiculo_sem_pessoa"] += 1  # o veículo já foi registrado acima
            continue
        pessoa = montar_pessoa(r, problemas)
        if vid:
            veiculos[aid][vid]["ocupantes"].append(pessoa)
        else:
            sem_veiculo[aid].append(pessoa)
        log["pessoas_carregadas"] += 1

    # --- acidentes do ano -------------------------------------------------------
    lote = []
    for r in ler_zip(f"acidentes_{ano}_ocorrencia.zip"):
        aid = ident(r["id"])
        problemas = set(prob_pessoas.get(aid, ()))

        lat, lon = numero(r["latitude"]), numero(r["longitude"])
        if lat is None or lon is None or not (-34 <= lat <= 5.5 and -74 <= lon <= -34):
            localizacao = None
            problemas.add("coordenada_invalida")
            log["L1_coordenada_invalida"] += 1
        else:
            localizacao = {"type": "Point", "coordinates": [lon, lat]}

        totais = {k: inteiro(r[k]) or 0 for k in
                  ["pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados",
                   "feridos", "veiculos"]}
        esperada = classificar(totais["mortos"], totais["feridos"])
        classificacao = texto(r["classificacao_acidente"])
        if classificacao is None:
            problemas.add("classificacao_ausente")
            log["C1_classificacao_ausente"] += 1
        elif classificacao != esperada:
            problemas.add("classificacao_incoerente")
            log["C2_classificacao_incoerente"] += 1

        tipo = texto(r["tipo_acidente"])
        if tipo is None:
            problemas.add("tipo_ausente")
            log["T1_tipo_ausente"] += 1
        if tipo in TIPO_GRUPO:
            log["T2_tipo_renomeado"] += 1
        tracado = [t.strip() for t in (texto(r["tracado_via"]) or "").split(";") if t.strip()]
        if len(tracado) > 1:
            log["T3_tracado_com_varios_valores"] += 1

        lista_veiculos = list(veiculos.get(aid, {}).values())
        if len(lista_veiculos) != totais["veiculos"]:
            problemas.add("total_de_veiculos_divergente")
            log["V4_total_de_veiculos_divergente"] += 1

        br, km = inteiro(r["br"]), numero(r["km"])
        if not br:
            br, km = None, None
            problemas.add("rodovia_nao_informada")
            log["L2_rodovia_nao_informada"] += 1

        uso_solo = texto(r["uso_solo"])
        lote.append({
            "_id": aid,
            "data": data_hora(r["data_inversa"], r["horario"]),
            "ano": ano,
            "dia_semana": r["dia_semana"].strip().lower(),
            "local": {"uf": r["uf"], "regiao": REGIAO_DO_ESTADO[r["uf"]], "br": br, "km": km, "municipio": texto(r["municipio"]),
                      "localizacao": localizacao},
            "causa": texto(r["causa_acidente"]),
            "tipo": tipo,
            "tipo_grupo": TIPO_GRUPO.get(tipo, tipo),
            "classificacao": esperada,  # C1/C2: a contagem de vítimas é a fonte da verdade
            "condicoes": {"fase_dia": texto(r["fase_dia"]),
                          "clima": texto(r["condicao_metereologica"]),
                          "tipo_pista": texto(r["tipo_pista"]),
                          "tracado": tracado,
                          # uso_solo: "Sim" = trecho urbano, "Não" = rural
                          "area_urbana": None if uso_solo is None else uso_solo == "Sim",
                          "sentido": texto(r["sentido_via"])},
            "totais": totais,
            "veiculos": lista_veiculos,
            "sem_veiculo": sem_veiculo.get(aid, []),
            "problemas_qualidade": sorted(problemas),
        })
        if len(lote) == 10_000:
            db.acidentes.insert_many(lote)
            lote = []
    if lote:
        db.acidentes.insert_many(lote)
    log[f"acidentes_{ano}"] = db.acidentes.count_documents({"ano": ano})
    print(f"{ano}: {log[f'acidentes_{ano}']:,} acidentes carregados")

# --- índices (criados depois da carga: inserir sem índice é mais rápido) ---------
db.acidentes.create_index([("local.localizacao", "2dsphere")])
db.acidentes.create_index("ano")
db.acidentes.create_index([("local.uf", 1), ("local.br", 1), ("local.km", 1)])

log["acidentes_carregados"] = db.acidentes.count_documents({})
log["acidentes_com_algum_problema"] = db.acidentes.count_documents({"problemas_qualidade.0": {"$exists": True}})
log["causas_classificadas"] = db.causas.count_documents({})

print("\nRelatório de carga:")
for k, v in sorted(log.items()):
    print(f"  {k:38s} {v:>10,}")
with open(os.path.join(RESULTS_DIR, "relatorio_carga.json"), "w", encoding="utf-8") as f:
    json.dump(dict(sorted(log.items())), f, indent=2, ensure_ascii=False)
