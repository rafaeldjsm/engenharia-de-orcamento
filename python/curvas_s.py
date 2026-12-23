"""Curvas S de agregação de custos (reimplementação a partir de ``Curvas_S.ipynb``).

Origem técnica declarada: trapézio de custos (fases de 1/3, 1/2 e 1/6 do
prazo), curva normal acumulada e curva S padrão teórica
``1 - (1 - (n/N)**log10(I))**S`` citadas no notebook (Shtub et al.; Mattos,
2010; Lara, 1996, conforme as referências do próprio notebook). Acrescenta-se
a logística normalizada como alternativa padrão. Nenhum trecho do original é
copiado; as fórmulas são as definições matemáticas usuais desses modelos.

Correções em relação ao notebook (evidentes por leitura):
1. A integral do trapézio era calculada com atraso de um período (usava
   ``y[t-1]`` como extremo) e depois renormalizada; aqui usa-se a integral
   analítica exata, que já fecha em 100% sem renormalização.
2. A normal era normalizada só pelo valor final, começando acima de zero;
   aqui normaliza-se pelos dois extremos, de 0 a 1.
3. Os incrementos por período incluíam o termo espúrio ``acum[0]-acum[-1]``;
   aqui são ``numpy.diff`` da acumulada.
4. O prazo 18 estava fixo numa chamada; aqui ``n_periodos`` é parâmetro.
"""
from __future__ import annotations

import math
from typing import Dict, Union

import numpy as np

ArrayLike = Union[float, np.ndarray]


def _fracao(t: ArrayLike, n_periodos: float) -> np.ndarray:
    """Valida o prazo e devolve a fração decorrida ``u = t/N`` em [0, 1]."""
    if n_periodos <= 0:
        raise ValueError("n_periodos deve ser positivo")
    u = np.asarray(t, dtype=float) / float(n_periodos)
    if np.any((u < 0.0) | (u > 1.0)):
        raise ValueError("t deve estar entre 0 e n_periodos")
    return u


def trapezio_densidade(t: ArrayLike, n_periodos: float) -> np.ndarray:
    """Densidade de custo por unidade de tempo do trapézio de custos.

    Sobe linearmente no primeiro terço do prazo, fica no patamar
    ``4/(3N)`` até 5/6 do prazo e desce linearmente no sexto final.
    A integral no prazo inteiro é exatamente 1 (100% do custo).
    """
    u = _fracao(t, n_periodos)
    patamar = 4.0 / (3.0 * n_periodos)
    return np.piecewise(
        u,
        [u <= 1.0 / 3.0, (u > 1.0 / 3.0) & (u <= 5.0 / 6.0), u > 5.0 / 6.0],
        [lambda v: 3.0 * patamar * v,
         patamar,
         lambda v: 6.0 * patamar * (1.0 - v)],
    )


def trapezio_acumulada(t: ArrayLike, n_periodos: float) -> np.ndarray:
    """Curva S do trapézio: integral analítica exata da densidade.

    Com ``u = t/N``: ``2u^2`` na mobilização, ``4u/3 - 2/9`` no patamar e
    ``1 - 4(1-u)^2`` na desmobilização. Vale 2/9 em ``u=1/3`` e 8/9 em
    ``u=5/6``.
    """
    u = _fracao(t, n_periodos)
    return np.piecewise(
        u,
        [u <= 1.0 / 3.0, (u > 1.0 / 3.0) & (u <= 5.0 / 6.0), u > 5.0 / 6.0],
        [lambda v: 2.0 * v**2,
         lambda v: 4.0 * v / 3.0 - 2.0 / 9.0,
         lambda v: 1.0 - 4.0 * (1.0 - v) ** 2],
    )


def _phi(z: np.ndarray) -> np.ndarray:
    """CDF da normal padrão via ``math.erf`` vetorizado (sem scipy)."""
    erf = np.vectorize(math.erf)
    return 0.5 * (1.0 + erf(z / math.sqrt(2.0)))


def normal_acumulada(t: ArrayLike, n_periodos: float,
                     amplitude_z: float = 2.3) -> np.ndarray:
    """Curva S normal: CDF gaussiana mapeada no prazo e normalizada.

    ``z = amplitude_z * (2u - 1)``; o resultado é reescalado para valer
    exatamente 0 em ``t=0`` e 1 em ``t=N`` (o notebook só dividia pelo
    valor final). ``amplitude_z=2.3`` reproduz a escolha do notebook.
    """
    if amplitude_z <= 0:
        raise ValueError("amplitude_z deve ser positivo")
    u = _fracao(t, n_periodos)
    baixo, alto = _phi(np.array([-amplitude_z, amplitude_z]))
    return (_phi(amplitude_z * (2.0 * u - 1.0)) - baixo) / (alto - baixo)


def padrao_acumulada(t: ArrayLike, n_periodos: float,
                     inflexao_pct: float = 50.0, forma: float = 2.0) -> np.ndarray:
    """Curva S padrão teórica ``1 - (1 - u**log10(I))**S``.

    ``inflexao_pct`` (I) é dado em percentagem inteira (ex.: 60, não 0,6),
    como alerta o notebook; exige-se ``1 < I <= 100`` para o expoente ser
    positivo. ``forma`` (S) deve ser positiva; a faixa usual citada é
    I entre 40 e 60 e S entre 1,5 e 2,5. Fora de ``u`` em [0, 1] a fórmula
    geraria valores complexos para S não inteiro, por isso levanta erro.
    """
    if not 1.0 < inflexao_pct <= 100.0:
        raise ValueError("inflexao_pct deve estar em (1, 100], em percentagem")
    if forma <= 0:
        raise ValueError("forma (S) deve ser positiva")
    u = _fracao(t, n_periodos)
    return 1.0 - (1.0 - u ** math.log10(inflexao_pct)) ** forma


def logistica_acumulada(t: ArrayLike, n_periodos: float,
                        inclinacao: float = 8.0, centro: float = 0.5) -> np.ndarray:
    """Curva S logística normalizada para 0 em ``t=0`` e 1 em ``t=N``.

    ``centro`` é a fração do prazo do ponto de inflexão (0 a 1) e
    ``inclinacao`` controla a rapidez da transição.
    """
    if inclinacao <= 0 or not 0.0 <= centro <= 1.0:
        raise ValueError("inclinacao > 0 e centro em [0, 1] são exigidos")
    u = _fracao(t, n_periodos)

    def sig(v: np.ndarray) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-inclinacao * (v - centro)))

    baixo, alto = sig(np.array([0.0, 1.0]))
    return (sig(u) - baixo) / (alto - baixo)


def incrementos(acumulada: np.ndarray) -> np.ndarray:
    """Custo de cada período: diferenças da acumulada (soma = total)."""
    acum = np.asarray(acumulada, dtype=float)
    if acum.ndim != 1 or acum.size < 2:
        raise ValueError("acumulada deve ser um vetor com ao menos 2 pontos")
    if np.any(np.diff(acum) < -1e-12):
        raise ValueError("acumulada não é monótona crescente")
    return np.diff(acum)


def curva_periodos(n_periodos: int, metodo: str = "trapezio",
                   **parametros: float) -> Dict[str, np.ndarray]:
    """Monta período a período: ``periodos`` 0..N, ``acumulada`` e ``mensal``.

    ``metodo``: ``"trapezio"``, ``"normal"``, ``"padrao"`` ou
    ``"logistica"``; ``parametros`` são repassados à função do método.
    ``mensal[i]`` é o avanço do período ``i+1``; sua soma é 1.
    """
    if int(n_periodos) != n_periodos or n_periodos <= 0:
        raise ValueError("n_periodos deve ser inteiro positivo")
    funcoes = {
        "trapezio": trapezio_acumulada,
        "normal": normal_acumulada,
        "padrao": padrao_acumulada,
        "logistica": logistica_acumulada,
    }
    if metodo not in funcoes:
        raise ValueError(f"metodo desconhecido: {metodo!r}")
    periodos = np.arange(n_periodos + 1, dtype=float)
    acumulada = funcoes[metodo](periodos, float(n_periodos), **parametros)
    return {"periodos": periodos, "acumulada": acumulada,
            "mensal": incrementos(acumulada)}
