# -*- coding: utf-8 -*-
"""
Reconciliação entre o log de eventos (origem) e a tabela analítica (destino).

Ideia geral:
1. Lê os dois arquivos CSV.
2. Remove eventos repetidos e padroniza status, datas e valores.
3. Ordena os eventos de cada pedido por data e ordem da operação.
4. Reconstrói o estado atual respeitando as exclusões e novas criações.
5. Compara esse estado com o destino e grava as divergências.
"""

import os
from pathlib import Path


# Define a pasta do arquivo Python como diretório de execução.
arquivo_atual = Path(__file__).resolve().parent
print(arquivo_atual)
os.chdir(arquivo_atual)


import pandas as pd
import numpy as np


ARQUIVO_ORIGEM = "pedidos_origem.csv"
ARQUIVO_DESTINO = "pedidos_destino.csv"
ARQUIVO_RELATORIO = "relatorio_divergencias.csv"


# Usado apenas para desempatar eventos com o mesmo horário.
# A escolha foi: criação (I) primeiro, alteração (U) depois e exclusão (D) por último.
ORDEM_OPERACAO = {"I": 0, "U": 1, "D": 2}


# Tolerância para comparar valores monetários.
TOLERANCIA_VALOR = 0.005


def carregar_e_padronizar_origem(caminho):
    """Lê o log, remove duplicatas exatas e padroniza os campos."""
    df = pd.read_csv(caminho)

    # Remove linhas inteiramente iguais, consideradas eventos repetidos da fila.
    df = df.drop_duplicates()

    # Padroniza as datas, os status e os valores.
    df["atualizado_em"] = pd.to_datetime(df["atualizado_em"], utc=True)
    df["status"] = df["status"].astype(str).str.strip().str.upper()
    df["valor_total"] = pd.to_numeric(df["valor_total"], errors="coerce")

    # Cria uma coluna auxiliar para ordenar eventos com o mesmo horário.
    df["ordem_operacao"] = df["operacao"].map(ORDEM_OPERACAO)

    return df


def carregar_e_padronizar_destino(caminho):
    """Lê a tabela analítica e padroniza os campos."""
    df = pd.read_csv(caminho)

    df["atualizado_em"] = pd.to_datetime(df["atualizado_em"], utc=True)
    df["status"] = df["status"].astype(str).str.strip().str.upper()
    df["valor_total"] = pd.to_numeric(df["valor_total"], errors="coerce")

    return df


def reconstruir_estado_atual(log_eventos):
    """Reconstrói os pedidos em ordem cronológica. Um U não desfaz um D."""
    log_ordenado = log_eventos.sort_values(
        by=["id_pedido", "atualizado_em", "ordem_operacao"], kind="stable"
    )
    pedidos = {}
    pedidos_excluidos = set()

    for _, evento in log_ordenado.iterrows():
        id_pedido = evento["id_pedido"]
        operacao = evento["operacao"]

        if operacao == "D":
            pedidos.pop(id_pedido, None)
            pedidos_excluidos.add(id_pedido)
        elif operacao == "I":
            pedidos[id_pedido] = evento.to_dict()
            pedidos_excluidos.discard(id_pedido)
        elif operacao == "U" and id_pedido not in pedidos_excluidos:
            # Aceita U sem I anterior se não houver exclusão registrada.
            pedidos[id_pedido] = evento.to_dict()

    colunas = ["id_pedido", "id_cliente", "status", "valor_total", "atualizado_em"]
    return pd.DataFrame(list(pedidos.values()), columns=colunas).set_index("id_pedido")


def preparar_destino(destino):
    """
    Prepara a tabela de destino para comparação.

    Como o arquivo pode ter valores de id_pedido repetidos, mantém a linha
    com a data mais recente. Assim, a comparação usa apenas um registro
    por pedido.
    """
    destino_ordenado = destino.sort_values("atualizado_em")

    destino_sem_duplicidade = destino_ordenado.drop_duplicates(
        subset="id_pedido", keep="last"
    )

    return destino_sem_duplicidade.set_index("id_pedido")


def valores_diferentes(valor_origem, valor_destino):
    """Compara valores monetários usando a tolerância definida."""
    if pd.isna(valor_origem) and pd.isna(valor_destino):
        return False

    if pd.isna(valor_origem) or pd.isna(valor_destino):
        return True

    return abs(valor_origem - valor_destino) > TOLERANCIA_VALOR


def comparar_estados(estado_origem, estado_destino):
    """Gera uma tabela de divergências entre a origem e o destino."""
    divergencias = []

    ids_origem = set(estado_origem.index)
    ids_destino = set(estado_destino.index)

    # Identifica pedidos que existem na origem, mas não aparecem no destino.
    for id_pedido in sorted(ids_origem - ids_destino):
        pedido = estado_origem.loc[id_pedido]

        divergencias.append(
            {
                "id_pedido": id_pedido,
                "tipo_divergencia": "PEDIDO_AUSENTE_NO_DESTINO",
                "valor_origem": pedido["valor_total"],
                "valor_destino": np.nan,
                "status_origem": pedido["status"],
                "status_destino": np.nan,
                "id_cliente_origem": pedido["id_cliente"],
                "id_cliente_destino": np.nan,
            }
        )

    # Identifica pedidos que aparecem no destino, mas não no estado atual da origem.
    for id_pedido in sorted(ids_destino - ids_origem):
        pedido = estado_destino.loc[id_pedido]

        divergencias.append(
            {
                "id_pedido": id_pedido,
                "tipo_divergencia": "PEDIDO_INDEVIDO_NO_DESTINO",
                "valor_origem": np.nan,
                "valor_destino": pedido["valor_total"],
                "status_origem": np.nan,
                "status_destino": pedido["status"],
                "id_cliente_origem": np.nan,
                "id_cliente_destino": pedido["id_cliente"],
            }
        )

    # Para os pedidos presentes nos dois lados, compara campo por campo.
    pedidos_comuns = sorted(ids_origem & ids_destino)

    for id_pedido in pedidos_comuns:
        origem = estado_origem.loc[id_pedido]
        destino = estado_destino.loc[id_pedido]

        if origem["id_cliente"] != destino["id_cliente"]:
            divergencias.append(
                {
                    "id_pedido": id_pedido,
                    "tipo_divergencia": "CLIENTE_DIVERGENTE",
                    "valor_origem": np.nan,
                    "valor_destino": np.nan,
                    "status_origem": origem["status"],
                    "status_destino": destino["status"],
                    "id_cliente_origem": origem["id_cliente"],
                    "id_cliente_destino": destino["id_cliente"],
                }
            )

        if origem["status"] != destino["status"]:
            divergencias.append(
                {
                    "id_pedido": id_pedido,
                    "tipo_divergencia": "STATUS_DIVERGENTE",
                    "valor_origem": np.nan,
                    "valor_destino": np.nan,
                    "status_origem": origem["status"],
                    "status_destino": destino["status"],
                    "id_cliente_origem": origem["id_cliente"],
                    "id_cliente_destino": destino["id_cliente"],
                }
            )

        if valores_diferentes(origem["valor_total"], destino["valor_total"]):
            divergencias.append(
                {
                    "id_pedido": id_pedido,
                    "tipo_divergencia": "VALOR_DIVERGENTE",
                    "valor_origem": origem["valor_total"],
                    "valor_destino": destino["valor_total"],
                    "status_origem": origem["status"],
                    "status_destino": destino["status"],
                    "id_cliente_origem": origem["id_cliente"],
                    "id_cliente_destino": destino["id_cliente"],
                }
            )

    return pd.DataFrame(divergencias)


log_eventos = carregar_e_padronizar_origem(ARQUIVO_ORIGEM)
tabela_destino = carregar_e_padronizar_destino(ARQUIVO_DESTINO)


estado_real = reconstruir_estado_atual(log_eventos)
estado_destino = preparar_destino(tabela_destino)


# Identifica pedidos com valor ausente, zero ou negativo em pelo menos uma base.
valores_origem = estado_real["valor_total"]
valores_destino = estado_destino["valor_total"]

ids_a_checar_origem = valores_origem[valores_origem.isna() | valores_origem.le(0)].index
ids_a_checar_destino = valores_destino[valores_destino.isna() | valores_destino.le(0)].index
ids_a_checar = ids_a_checar_origem.union(ids_a_checar_destino).sort_values()

# Busca os valores das duas bases sem repetir pedidos.
pedidos_a_checar = pd.DataFrame(index=ids_a_checar)
pedidos_a_checar.index.name = "id_pedido"
pedidos_a_checar["valor_origem"] = valores_origem.reindex(ids_a_checar)
pedidos_a_checar["valor_destino"] = valores_destino.reindex(ids_a_checar)

# Distingue valor ausente de pedido que não existe na base.
pedidos_a_checar["presente_na_origem"] = ids_a_checar.isin(estado_real.index)
pedidos_a_checar["presente_no_destino"] = ids_a_checar.isin(estado_destino.index)
pedidos_a_checar.reset_index().to_csv("pedidos_a_checar.csv", index=False)
print(f"Pedidos com valor ausente, zero ou negativo para checar: {len(pedidos_a_checar)}")


divergencias = comparar_estados(estado_real, estado_destino)
divergencias.to_csv(ARQUIVO_RELATORIO, index=False)


faturamento_real = estado_real["valor_total"].fillna(0).sum()
faturamento_destino = estado_destino["valor_total"].fillna(0).sum()


print(f"Pedidos ativos na origem: {len(estado_real)}")
print(f"Pedidos no destino: {len(estado_destino)}")
print(f"Pedidos com alguma divergência: {divergencias['id_pedido'].nunique()}")
print(f"Faturamento real: R$ {faturamento_real:,.2f}")
print(f"Faturamento do relatório: R$ {faturamento_destino:,.2f}")
print(f"Diferença: R$ {faturamento_real - faturamento_destino:,.2f}")
print(f"Relatório gerado: {ARQUIVO_RELATORIO}")


divergencias_ordenada = divergencias.sort_values(
    by=["id_pedido", "tipo_divergencia"]
)


pare = 1