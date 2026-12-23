"""Curva S de desembolso pela CDF normal (versão melhorada, 2026-12-22).

Origem: leitura de ``ORCAMENTO/curvasn.ipynb`` e ``ORCAMENTO/curvasn.py``
(duplicados entre si) do repositório Engenharia de Rafael. Os originais
não foram executados.

Relação com o já feito: a curva S de HH do cronograma já vive em
``../../engenh-orca/`` (distribuição uniforme por serviço). O que este
módulo preserva é a *forma* paramétrica do original — desembolso em S
de sino normal, sem cronograma detalhado — útil para estimativa
preliminar de fluxo quando só se sabe o prazo total.

Semântica preservada do original, agora declarada: a fração acumulada
ao fim do período ``t`` (1..n) é ``Phi((t/n - media)/desvio)``,
renormalizada para o acumulado final ser exatamente 1. Ou seja, as
caudas fora de [0, 1] são absorvidas proporcionalmente — com os
defaults (media=0.5, desvio=0.2), o primeiro período já carrega a cauda
esquerda (~0,6% antes de renormalizar), o que torna a distribuição
levemente assimétrica: o primeiro período carrega mais que o último.
Correções: validação de
``n >= 1`` e ``desvio > 0`` (o original dividia por zero com n=0),
parâmetros media/desvio expostos e cálculo vetorizado sem loop Python
(``scipy.special.ndtr`` é a CDF normal padrão).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.special import ndtr

__all__ = ["curva_s_normal", "distribuir_valor_curva_s"]


def curva_s_normal(
    n_periodos: int,
    *,
    media: float = 0.5,
    desvio: float = 0.2,
) -> pd.DataFrame:
    """Frações por período e acumuladas da curva S normal em ``n`` períodos.

    ``media`` e ``desvio`` são frações do prazo total (defaults do
    original: sino centrado, desvio de 20% do prazo). A soma das
    frações é 1 e o acumulado final é exatamente 1.
    """
    if int(n_periodos) != n_periodos or n_periodos < 1:
        raise ValueError(f"n_periodos deve ser inteiro >= 1: {n_periodos!r}")
    if not 0.0 <= media <= 1.0:
        raise ValueError(f"media deve estar em [0, 1] do prazo: {media}")
    if desvio <= 0:
        raise ValueError(f"desvio deve ser positivo: {desvio}")
    fim_periodo = np.arange(1, n_periodos + 1) / n_periodos
    acumulado_bruto = ndtr((fim_periodo - media) / desvio)
    fracao = np.diff(np.concatenate([[0.0], acumulado_bruto]))
    fracao = fracao / fracao.sum()  # renormaliza as caudas: total = 100%
    return pd.DataFrame(
        {
            "periodo": np.arange(1, n_periodos + 1),
            "fracao_periodo": fracao,
            "fracao_acumulada": np.cumsum(fracao),
        }
    )


def distribuir_valor_curva_s(
    valor_total: float,
    n_periodos: int,
    *,
    media: float = 0.5,
    desvio: float = 0.2,
) -> pd.DataFrame:
    """Como :func:`curva_s_normal`, com ``valor_periodo`` e
    ``valor_acumulado`` em R$ para um total dado (fecha no total)."""
    if valor_total < 0:
        raise ValueError("valor_total não pode ser negativo.")
    tabela = curva_s_normal(n_periodos, media=media, desvio=desvio)
    tabela["valor_periodo"] = tabela["fracao_periodo"] * valor_total
    tabela["valor_acumulado"] = tabela["fracao_acumulada"] * valor_total
    return tabela
