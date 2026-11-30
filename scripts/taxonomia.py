"""Classificação das causas de acidente em categorias e temas.

A PRF usa 91 descrições diferentes de causa entre 2017 e 2025, porque a lista
mudou em 2020 (ex.: "Falta de Atenção à Condução" deixou de existir e surgiram
"Reação tardia ou ineficiente do condutor" e "Ausência de reação do condutor").

Para comparar causas, cada descrição recebe:
  categoria -> quem ou o que originou o acidente (Condutor, Pedestre, Via, Veículo...)
  tema      -> um agrupamento mais fino, usado nas perguntas (Álcool e drogas, Velocidade...)

Esta classificação é uma decisão do projeto (não vem da PRF) e fica gravada na
coleção `causas`, ligada aos acidentes por $lookup.
"""

C, P, V, VE, A, AN, O = "Condutor", "Pedestre", "Via", "Veículo", "Ambiente", "Animais", "Outros"

CAUSAS = {
    # --- condutor ---
    "Acessar a via sem observar a presença dos outros veículos": (C, "Desatenção ou reação tardia"),
    "Ausência de reação do condutor": (C, "Desatenção ou reação tardia"),
    "Reação tardia ou ineficiente do condutor": (C, "Desatenção ou reação tardia"),
    "Falta de Atenção à Condução": (C, "Desatenção ou reação tardia"),
    "Condutor usando celular": (C, "Desatenção ou reação tardia"),
    "Condutor Dormindo": (C, "Sono"),
    "Ingestão de Álcool": (C, "Álcool ou drogas"),
    "Ingestão de álcool pelo condutor": (C, "Álcool ou drogas"),
    "Ingestão de Substâncias Psicoativas": (C, "Álcool ou drogas"),
    "Ingestão de substâncias psicoativas pelo condutor": (C, "Álcool ou drogas"),
    "Velocidade Incompatível": (C, "Velocidade"),
    "Participar de racha": (C, "Velocidade"),
    "Ultrapassagem Indevida": (C, "Ultrapassagem ou contramão"),
    "Transitar na contramão": (C, "Ultrapassagem ou contramão"),
    "Condutor deixou de manter distância do veículo da frente": (C, "Distância ou manobra"),
    "Não guardar distância de segurança": (C, "Distância ou manobra"),
    "Manobra de mudança de faixa": (C, "Distância ou manobra"),
    "Frear bruscamente": (C, "Distância ou manobra"),
    "Trafegar com motocicleta (ou similar) entre as faixas": (C, "Distância ou manobra"),
    "Conversão proibida": (C, "Desrespeito às regras"),
    "Retorno proibido": (C, "Desrespeito às regras"),
    "Desrespeitar a preferência no cruzamento": (C, "Desrespeito às regras"),
    "Condutor desrespeitou a iluminação vermelha do semáforo": (C, "Desrespeito às regras"),
    "Desobediência às normas de trânsito pelo condutor": (C, "Desrespeito às regras"),
    "Estacionar ou parar em local proibido": (C, "Desrespeito às regras"),
    "Transitar no Acostamento": (C, "Desrespeito às regras"),
    "Transitar no acostamento": (C, "Desrespeito às regras"),
    "Transitar na calçada": (C, "Desrespeito às regras"),
    "Deixar de acionar o farol da motocicleta (ou similar)": (C, "Desrespeito às regras"),
    "Mal Súbito": (C, "Mal súbito"),
    "Mal súbito do condutor": (C, "Mal súbito"),
    # --- pedestre ---
    "Desobediência às normas de trânsito pelo pedestre": (P, "Pedestre"),
    "Entrada inopinada do pedestre": (P, "Pedestre"),
    "Falta de Atenção do Pedestre": (P, "Pedestre"),
    "Ingestão de álcool e/ou substâncias psicoativas pelo pedestre": (P, "Pedestre"),
    "Ingestão de álcool ou de substâncias psicoativas pelo pedestre": (P, "Pedestre"),
    "Pedestre - Ingestão de álcool/ substâncias psicoativas": (P, "Pedestre"),
    "Pedestre andava na pista": (P, "Pedestre"),
    "Pedestre cruzava a pista fora da faixa": (P, "Pedestre"),
    # --- via ---
    "Acesso irregular": (V, "Via ou sinalização"),
    "Acostamento em desnível": (V, "Via ou sinalização"),
    "Acumulo de areia ou detritos sobre o pavimento": (V, "Via ou sinalização"),
    "Acumulo de água sobre o pavimento": (V, "Via ou sinalização"),
    "Acumulo de óleo sobre o pavimento": (V, "Via ou sinalização"),
    "Afundamento ou ondulação no pavimento": (V, "Via ou sinalização"),
    "Ausência de sinalização": (V, "Via ou sinalização"),
    "Curva acentuada": (V, "Via ou sinalização"),
    "Declive acentuado": (V, "Via ou sinalização"),
    "Defeito na Via": (V, "Via ou sinalização"),
    "Demais falhas na via": (V, "Via ou sinalização"),
    "Desvio temporário": (V, "Via ou sinalização"),
    "Faixas de trânsito com largura insuficiente": (V, "Via ou sinalização"),
    "Falta de acostamento": (V, "Via ou sinalização"),
    "Falta de elemento de contenção que evite a saída do leito carroçável": (V, "Via ou sinalização"),
    "Iluminação deficiente": (V, "Via ou sinalização"),
    "Objeto estático sobre o leito carroçável": (V, "Via ou sinalização"),
    "Obras na pista": (V, "Via ou sinalização"),
    "Obstrução na via": (V, "Via ou sinalização"),
    "Pista Escorregadia": (V, "Via ou sinalização"),
    "Pista em desnível": (V, "Via ou sinalização"),
    "Pista esburacada": (V, "Via ou sinalização"),
    "Redutor de velocidade em desacordo": (V, "Via ou sinalização"),
    "Restrição de Visibilidade": (V, "Via ou sinalização"),
    "Restrição de visibilidade em curvas horizontais": (V, "Via ou sinalização"),
    "Restrição de visibilidade em curvas verticais": (V, "Via ou sinalização"),
    "Semáforo com defeito": (V, "Via ou sinalização"),
    "Sinalização da via insuficiente ou inadequada": (V, "Via ou sinalização"),
    "Sinalização encoberta": (V, "Via ou sinalização"),
    "Sinalização mal posicionada": (V, "Via ou sinalização"),
    "Sistema de drenagem ineficiente": (V, "Via ou sinalização"),
    "Área urbana sem a presença de local apropriado para a travessia de pedestres": (V, "Via ou sinalização"),
    # --- veículo ---
    "Avarias e/ou desgaste excessivo no pneu": (VE, "Falha do veículo"),
    "Carga excessiva e/ou mal acondicionada": (VE, "Falha do veículo"),
    "Defeito Mecânico no Veículo": (VE, "Falha do veículo"),
    "Deficiência do Sistema de Iluminação/Sinalização": (VE, "Falha do veículo"),
    "Deficiência ou não Acionamento do Sistema de Iluminação/Sinalização do Veículo": (VE, "Falha do veículo"),
    "Demais falhas mecânicas ou elétricas": (VE, "Falha do veículo"),
    "Faróis desregulados": (VE, "Falha do veículo"),
    "Modificação proibida": (VE, "Falha do veículo"),
    "Problema com o freio": (VE, "Falha do veículo"),
    "Problema na suspensão": (VE, "Falha do veículo"),
    # --- ambiente, animais e outros ---
    "Chuva": (A, "Clima"),
    "Neblina": (A, "Clima"),
    "Fumaça": (A, "Clima"),
    "Fenômenos da Natureza": (A, "Clima"),
    "Demais Fenômenos da natureza": (A, "Clima"),
    "Animais na Pista": (AN, "Animais na pista"),
    "Agressão Externa": (O, "Outros"),
    "Obstrução Via tentativa Assalto": (O, "Outros"),
    "Suicídio (presumido)": (O, "Outros"),
    "Transtornos Mentais (exceto suicidio)": (O, "Outros"),
}

# Tipos de acidente que mudaram de nome: o valor original é mantido em `tipo`
# e o agrupamento comparável entre anos vai para `tipo_grupo`.
TIPO_GRUPO = {
    "Colisão lateral mesmo sentido": "Colisão lateral",
    "Colisão lateral sentido oposto": "Colisão lateral",
    "Colisão com objeto em movimento": "Colisão com objeto",
    "Colisão com objeto estático": "Colisão com objeto",
}
