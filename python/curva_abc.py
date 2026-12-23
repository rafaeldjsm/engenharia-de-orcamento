"""Curva ABC (Pareto) a partir de valores ou da coluna "Peso" de planilha.

Origem: leitura de ``ORCAMENTO/graph_curvaABC.ipynb`` do repositório
Engenharia de Rafael (upload no Colab de planilha com coluna ``Peso``,
gráfico com marcas de 20% dos itens e de 80% do custo). O original não
foi executado.

Relação com o já feito: a ABC de serviços/insumos/mão de obra do
orçamento montado já vive em ``../../engenh-orca/`` (tabela + Pareto em
SVG, classes por valor acumulado 80/95). Este módulo cobre o uso
avulso em Python — planilha de pesos solta, sem orçamento — e preserva
o critério do gráfico original (classes por fração de *itens*:
A até 20%, B até 50%, C o resto) como opção explícita, ao lado do
critério por *valor* (80/95) da ferramenta web. Os dois critérios
respondem perguntas diferentes; o parâmetro ``criterio`` obriga a
escolher e declarar.

Correções declaradas em relação ao notebook (evidentes por leitura):

1. O notebook assumia os pesos já ordenados do maior para o menor e em
   percentual (soma 100). Peso fora de ordem ou em fração (soma 1)
   produzia curva errada em silêncio — inclusive ``np.interp(80, ...)``
   extrapolando. Aqui ordena-se sempre (desc) e a escala é detectada
   pela soma, com validação.
2. ``dropna`` derrubava a linha se *qualquer* coluna à direita de
   ``Peso`` tivesse vazio; aqui só a coluna de pesos é lida.
3. ``x[x > 20][0]`` quebra com poucos itens; as marcas de 20%/80% aqui
   são interpolações sobre a curva com origem (0, 0) incluída.
4. Sem upload do Colab: recebe valores ou um DataFrame já lido.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
import pandas as pd

__all__ = ["curva_abc", "resumo_abc", "extrair_pesos_planilha", "plotar_curva_abc"]

Criterio = Literal["valor", "itens"]


def curva_abc(
    valores: np.ndarray | pd.Series | list[float],
    rotulos: list[str] | pd.Series | None = None,
    *,
    criterio: Criterio = "valor",
    cortes: tuple[float, float] | None = None,
) -> pd.DataFrame:
    """Ordena itens do maior para o menor valor e classifica em A/B/C.

    ``criterio="valor"`` (default, cortes 80%/95% do valor acumulado): o
    item que cruza o corte fecha a classe. ``criterio="itens"`` (cortes
    20%/50% dos itens, como no gráfico original): classe pela posição
    na lista ordenada. Saída com ``posicao``, ``rotulo``, ``valor``,
    ``peso``, ``peso_acumulado``, ``fracao_itens`` e ``classe``.
    """
    v = np.asarray(valores, dtype=float).ravel()
    if v.size == 0 or np.any(~np.isfinite(v)) or np.any(v < 0) or v.sum() <= 0:
        raise ValueError("valores devem ser finitos, >= 0 e somar positivo.")
    if rotulos is None:
        rotulos_arr = np.array([f"item {i + 1}" for i in range(v.size)], dtype=object)
    else:
        rotulos_arr = np.asarray(list(rotulos), dtype=object)
        if rotulos_arr.size != v.size:
            raise ValueError("rotulos e valores com tamanhos diferentes.")
    if cortes is None:
        cortes = (0.80, 0.95) if criterio == "valor" else (0.20, 0.50)
    if not (0 < cortes[0] < cortes[1] < 1):
        raise ValueError(f"cortes devem satisfazer 0 < c1 < c2 < 1: {cortes}")

    ordem = np.argsort(-v, kind="stable")
    v, rotulos_arr = v[ordem], rotulos_arr[ordem]
    peso = v / v.sum()
    acumulado = np.cumsum(peso)
    fracao_itens = np.arange(1, v.size + 1) / v.size
    # Classe pelo acumulado *antes* do item: quem cruza o corte fecha a classe.
    # arange/n em vez de fracao_itens - 1/n: evita 0,199999... no corte exato.
    base = acumulado - peso if criterio == "valor" else np.arange(v.size) / v.size
    classe = np.where(base < cortes[0], "A", np.where(base < cortes[1], "B", "C"))
    return pd.DataFrame(
        {
            "posicao": np.arange(1, v.size + 1),
            "rotulo": rotulos_arr,
            "valor": v,
            "peso": peso,
            "peso_acumulado": acumulado,
            "fracao_itens": fracao_itens,
            "classe": classe,
        }
    )


def resumo_abc(tabela: pd.DataFrame) -> dict[str, float | int]:
    """Marcas clássicas do gráfico: valor dos 20% primeiros itens e
    fração de itens que concentra 80% do valor (interpoladas, com
    origem incluída), mais contagem e participação de cada classe."""
    x = np.concatenate([[0.0], tabela["fracao_itens"].to_numpy()])
    y = np.concatenate([[0.0], tabela["peso_acumulado"].to_numpy()])
    resumo: dict[str, float | int] = {
        "n_itens": len(tabela),
        "valor_acumulado_20pct_itens": float(np.interp(0.20, x, y)),
        "fracao_itens_para_80pct_valor": float(np.interp(0.80, y, x)),
    }
    for classe in "ABC":
        parte = tabela[tabela["classe"] == classe]
        resumo[f"n_classe_{classe}"] = len(parte)
        resumo[f"participacao_classe_{classe}"] = float(parte["peso"].sum())
    return resumo


def extrair_pesos_planilha(planilha: pd.DataFrame) -> pd.Series:
    """Extrai os pesos abaixo do primeiro cabeçalho ``Peso`` da planilha.

    ``planilha`` é o DataFrame como lido sem cabeçalho tratado (ex.:
    ``pd.read_excel(arquivo, header=None)``). Aceita ``"12,3%"``,
    ``"12.3"`` e número; devolve frações somando ~1 (detecta percentual
    pela soma). Linhas vazias abaixo do cabeçalho são ignoradas só
    nesta coluna.
    """
    posicoes = np.argwhere(planilha.to_numpy(dtype=object) == "Peso")
    if len(posicoes) == 0:
        raise ValueError('Cabeçalho "Peso" não encontrado na planilha.')
    linha, coluna = (int(p) for p in posicoes[0])
    bruto = planilha.iloc[linha + 1 :, coluna]
    texto = (
        bruto.astype("string")
        .str.replace("%", "", regex=False)
        .str.strip()
        .str.replace(",", ".", regex=False)
    )
    pesos = pd.to_numeric(texto, errors="coerce").dropna().astype(float)
    if pesos.empty or (pesos < 0).any() or pesos.sum() <= 0:
        raise ValueError("Coluna Peso sem valores válidos.")
    if pesos.sum() > 1.5:  # estava em percentual
        pesos = pesos / 100.0
    return (pesos / pesos.sum()).reset_index(drop=True).rename("peso")


def plotar_curva_abc(tabela: pd.DataFrame, *, titulo: str = "Curva ABC"):
    """Gráfico de Pareto (barras de peso + acumulado + marcas 20%/80%).

    Devolve ``(fig, ax)`` do matplotlib; quem chama decide salvar ou
    exibir. Eixos em percentual.
    """
    import matplotlib.pyplot as plt
    from matplotlib import ticker

    resumo = resumo_abc(tabela)
    x = tabela["fracao_itens"].to_numpy() * 100
    y = tabela["peso_acumulado"].to_numpy() * 100
    largura = 100 / len(tabela)
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.bar(x, tabela["peso"].to_numpy() * 100, width=largura,
           edgecolor="black", color="#c0392b", label="Peso %")
    ax.plot(x, y, label="Peso acumulado %")
    v20 = resumo["valor_acumulado_20pct_itens"] * 100
    i80 = resumo["fracao_itens_para_80pct_valor"] * 100
    ax.plot([20, 20, 0], [0, v20, v20], "--o",
            label=f"20% dos itens = {v20:.2f}% do valor")
    ax.plot([0, i80, i80], [80, 80, 0], "--o",
            label=f"{i80:.2f}% dos itens = 80% do valor")
    ax.xaxis.set_major_formatter(ticker.PercentFormatter())
    ax.yaxis.set_major_formatter(ticker.PercentFormatter())
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 105)
    ax.grid(True)
    ax.set_title(titulo)
    ax.legend()
    return fig, ax
