"""Comparação de preços de insumos SINAPI entre duas competências.

Origem: leitura de ``ORCAMENTO/compara_inflacao_insumos.ipynb`` (PB,
mai/2020 × out/2021) e ``ORCAMENTO/InsuSINAPI.ipynb`` (DF, out/2020) do
repositório Engenharia de Rafael. Os originais não foram executados.

A importação SINAPI moderna já vive em ``../../engenh-orca/``
(``sinapi_core.js``, ZIP/XLSX oficial da Caixa); o que faltava — e é o
que este módulo entrega — é a *comparação entre duas bases*: insumos
incluídos, desativados e comuns, com o reajuste de preço de cada comum.
Recebe DataFrames já lidos (de qualquer fonte) e não lê arquivo, para
continuar função pura e testável com dados sintéticos.

Correções declaradas em relação aos notebooks (evidentes por leitura):

1. A linha ``TOTAL DE INSUMOS : N`` entrava nas listas de incluídos e
   desativados (visível nos outputs salvos); aqui linhas sem código
   numérico são descartadas e contadas no resumo.
2. As colunas da base antiga eram forçadas a partir da nova
   (``dfi_052020.columns = dfi_102021.columns``), assumindo layout
   idêntico; aqui cada base é normalizada por nome de coluna próprio.
3. A conversão de preço assumia string e quebrava com preço já numérico;
   aqui aceita os dois, vetorizada.
4. ``merge`` + ``dropna`` silencioso: código duplicado multiplicaria
   linhas e preço faltante sumia sem registro. Aqui duplicado é erro
   explícito e comum sem preço válido é excluído do reajuste, mas
   contado (``comuns_sem_preco_valido``).
5. A "média de inflação" era média aritmética dos reajustes, dominada
   pelos extremos. Aqui o resumo traz mediana, quantis e média
   *geométrica* do fator de reajuste (regra do Rafael: retorno sempre
   geométrico/CAGR, nunca aritmético), com anualização geométrica
   opcional. Atenção: é distribuição entre insumos, sem ponderação por
   peso no orçamento — não é um índice de inflação da obra.
6. Mesmo código com descrição/unidade alterada entre competências
   (visível nos outputs: insumos renomeados) agora é sinalizado em
   ``descricao_alterada``/``unidade_alterada``, porque reajuste de item
   redefinido não é inflação pura.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

import numpy as np
import pandas as pd

__all__ = [
    "ResultadoComparacaoInsumos",
    "converter_preco_br",
    "normalizar_base_insumos",
    "comparar_bases_insumos",
]

# Nomes aceitos (normalizados: maiúsculas, sem acento, espaços únicos).
_ALIASES: dict[str, tuple[str, ...]] = {
    "codigo": ("CODIGO", "COD", "COD INSUMO", "CODIGO DO INSUMO"),
    "descricao": ("DESCRICAO DO INSUMO", "DESCRICAO", "INSUMO"),
    "unidade": ("UNIDADE", "UNID", "UN"),
    "preco": ("PRECO MEDIANO R$", "PRECO MEDIANO", "PRECO", "PRECO R$"),
    "origem_preco": ("ORIGEM DO PRECO", "ORIGEM"),
}


def _normalizar_nome(nome: object) -> str:
    texto = unicodedata.normalize("NFKD", str(nome))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.upper().split())


def converter_preco_br(valores: pd.Series) -> pd.Series:
    """Converte preços em formato brasileiro (``"1.234,56"``) para float.

    Vetorizado; valores já numéricos passam intactos e texto inválido
    vira ``NaN`` (nunca zero silencioso).
    """
    if pd.api.types.is_numeric_dtype(valores):
        return valores.astype(float)
    texto = (
        valores.astype("string")
        .str.replace("R$", "", regex=False)
        .str.strip()
        .str.replace(".", "", regex=False)  # separador de milhar
        .str.replace(",", ".", regex=False)  # decimal
    )
    return pd.to_numeric(texto, errors="coerce").astype(float)


def normalizar_base_insumos(base: pd.DataFrame) -> pd.DataFrame:
    """Padroniza uma base de insumos já lida para o esquema de comparação.

    Saída: ``codigo`` (int), ``descricao``, ``unidade``, ``preco`` (float)
    e ``origem_preco`` quando presente. Linhas sem código numérico (ex.:
    ``TOTAL DE INSUMOS``) são descartadas; o atributo
    ``df.attrs["linhas_descartadas"]`` registra quantas.
    """
    mapa: dict[str, str] = {}
    for coluna in base.columns:
        nome = _normalizar_nome(coluna)
        for destino, aliases in _ALIASES.items():
            if nome in aliases and destino not in mapa:
                mapa[destino] = coluna
    faltantes = {"codigo", "preco"} - mapa.keys()
    if faltantes:
        raise ValueError(
            f"Colunas não reconhecidas {sorted(faltantes)}; "
            f"colunas recebidas: {list(base.columns)}"
        )

    codigo = pd.to_numeric(
        base[mapa["codigo"]].astype("string").str.strip(), errors="coerce"
    )
    valida = codigo.notna()
    saida = pd.DataFrame(
        {
            "codigo": codigo[valida].astype(int).to_numpy(),
            "descricao": (
                base.loc[valida, mapa["descricao"]].astype("string").to_numpy()
                if "descricao" in mapa
                else np.array([pd.NA] * valida.sum(), dtype=object)
            ),
            "unidade": (
                base.loc[valida, mapa["unidade"]].astype("string").str.strip().to_numpy()
                if "unidade" in mapa
                else np.array([pd.NA] * valida.sum(), dtype=object)
            ),
            "preco": converter_preco_br(base.loc[valida, mapa["preco"]]).to_numpy(),
        }
    )
    if "origem_preco" in mapa:
        saida["origem_preco"] = (
            base.loc[valida, mapa["origem_preco"]].astype("string").str.strip().to_numpy()
        )
    duplicados = saida.loc[saida["codigo"].duplicated(keep=False), "codigo"].unique()
    if len(duplicados):
        raise ValueError(
            f"Códigos duplicados na base (merge multiplicaria linhas): "
            f"{sorted(duplicados.tolist())[:20]}"
        )
    saida.attrs["linhas_descartadas"] = int((~valida).sum())
    return saida.reset_index(drop=True)


@dataclass(frozen=True)
class ResultadoComparacaoInsumos:
    """Saída de :func:`comparar_bases_insumos`."""

    comuns: pd.DataFrame  # com fator/reajuste, ordenado por reajuste desc
    incluidos: pd.DataFrame  # só na base nova
    desativados: pd.DataFrame  # só na base antiga
    resumo: dict[str, float | int | None]


def comparar_bases_insumos(
    base_antiga: pd.DataFrame,
    base_nova: pd.DataFrame,
    *,
    meses_entre: float | None = None,
) -> ResultadoComparacaoInsumos:
    """Compara duas bases de insumos (DataFrames já lidos, layout SINAPI).

    ``meses_entre`` (ex.: 17 para mai/2020 → out/2021) habilita a
    anualização geométrica no resumo. Reajuste é ``preco_novo /
    preco_antigo - 1`` apenas para comuns com os dois preços válidos
    e positivos.
    """
    antiga = normalizar_base_insumos(base_antiga)
    nova = normalizar_base_insumos(base_nova)

    cod_antiga, cod_nova = set(antiga["codigo"]), set(nova["codigo"])
    incluidos = nova[nova["codigo"].isin(cod_nova - cod_antiga)].reset_index(drop=True)
    desativados = antiga[antiga["codigo"].isin(cod_antiga - cod_nova)].reset_index(
        drop=True
    )

    comuns = antiga.merge(nova, on="codigo", suffixes=("_antiga", "_nova"))
    preco_ok = (
        comuns["preco_antiga"].gt(0) & comuns["preco_nova"].gt(0)
    )  # NaN > 0 é False: faltante fica fora, mas contado abaixo
    sem_preco = int((~preco_ok).sum())
    comuns = comuns[preco_ok].copy()
    comuns["fator"] = comuns["preco_nova"] / comuns["preco_antiga"]
    comuns["reajuste"] = comuns["fator"] - 1.0
    comuns["descricao_alterada"] = (
        comuns["descricao_antiga"].fillna("") != comuns["descricao_nova"].fillna("")
    )
    comuns["unidade_alterada"] = (
        comuns["unidade_antiga"].fillna("") != comuns["unidade_nova"].fillna("")
    )
    comuns = comuns.sort_values("reajuste", ascending=False).reset_index(drop=True)

    reajuste = comuns["reajuste"].to_numpy()
    fator = comuns["fator"].to_numpy()
    # Média geométrica do fator: exp(média dos log) — nunca aritmética.
    media_geometrica = float(np.exp(np.mean(np.log(fator))) - 1.0) if len(fator) else None
    resumo: dict[str, float | int | None] = {
        "insumos_base_antiga": len(antiga),
        "insumos_base_nova": len(nova),
        "incluidos": len(incluidos),
        "desativados": len(desativados),
        "comuns_com_reajuste": len(comuns),
        "comuns_sem_preco_valido": sem_preco,
        "linhas_descartadas_antiga": antiga.attrs["linhas_descartadas"],
        "linhas_descartadas_nova": nova.attrs["linhas_descartadas"],
        "reajuste_mediano": float(np.median(reajuste)) if len(reajuste) else None,
        "reajuste_medio_geometrico": media_geometrica,
        "reajuste_q10": float(np.quantile(reajuste, 0.10)) if len(reajuste) else None,
        "reajuste_q90": float(np.quantile(reajuste, 0.90)) if len(reajuste) else None,
        "reajuste_q99": float(np.quantile(reajuste, 0.99)) if len(reajuste) else None,
        "participacao_com_alta": float(np.mean(reajuste > 0)) if len(reajuste) else None,
        "comuns_descricao_alterada": int(comuns["descricao_alterada"].sum()),
        "comuns_unidade_alterada": int(comuns["unidade_alterada"].sum()),
        "reajuste_medio_geometrico_anualizado": None,
    }
    if meses_entre is not None:
        if meses_entre <= 0:
            raise ValueError("meses_entre deve ser positivo.")
        if media_geometrica is not None:
            resumo["reajuste_medio_geometrico_anualizado"] = float(
                (1.0 + media_geometrica) ** (12.0 / meses_entre) - 1.0
            )
    return ResultadoComparacaoInsumos(
        comuns=comuns, incluidos=incluidos, desativados=desativados, resumo=resumo
    )
