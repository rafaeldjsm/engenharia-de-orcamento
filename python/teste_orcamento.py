"""Teste dos módulos Python de orçamento (dados sintéticos)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from curva_abc import curva_abc, extrair_pesos_planilha, plotar_curva_abc, resumo_abc
from curva_s_normal import curva_s_normal, distribuir_valor_curva_s
from inflacao_insumos_sinapi import comparar_bases_insumos, converter_preco_br


def testar_inflacao_insumos() -> None:
    antiga = pd.DataFrame(
        {
            "CODIGO  ": [1, 2, 3, 4, "TOTAL DE INSUMOS : 4"],
            "DESCRICAO DO INSUMO": ["CIMENTO", "AREIA", "ACO", "TINTA", None],
            "UNIDADE": ["KG", "M3", "KG", "L", None],
            "  PRECO MEDIANO R$": ["1,00", "100,00", "10,00", "50,00", None],
        }
    )
    nova = pd.DataFrame(
        {
            "CODIGO": [1, 2, 3, 5, "TOTAL DE INSUMOS : 4"],
            "DESCRICAO DO INSUMO": ["CIMENTO", "AREIA LAVADA", "ACO", "CAL", None],
            "UNIDADE": ["KG", "M3", "KG", "KG", None],
            "PRECO MEDIANO R$": [1.50, 100.0, np.nan, 2.0, None],  # já numérico
        }
    )
    resultado = comparar_bases_insumos(antiga, nova, meses_entre=12)
    assert resultado.resumo["incluidos"] == 1  # código 5
    assert resultado.resumo["desativados"] == 1  # código 4
    assert resultado.resumo["linhas_descartadas_antiga"] == 1  # linha TOTAL
    assert resultado.resumo["comuns_sem_preco_valido"] == 1  # código 3 sem preço
    assert resultado.resumo["comuns_com_reajuste"] == 2
    assert resultado.resumo["comuns_descricao_alterada"] == 1  # AREIA -> AREIA LAVADA
    # Fatores 1,5 e 1,0: geométrica = sqrt(1,5)-1; mediana dos reajustes = 25%.
    assert abs(resultado.resumo["reajuste_medio_geometrico"] - (np.sqrt(1.5) - 1)) < 1e-12
    assert abs(resultado.resumo["reajuste_mediano"] - 0.25) < 1e-12
    assert abs(
        resultado.resumo["reajuste_medio_geometrico_anualizado"]
        - resultado.resumo["reajuste_medio_geometrico"]
    ) < 1e-12  # 12 meses: anualizado = período
    precos = converter_preco_br(pd.Series(["1.234,56", "0,50", "lixo"]))
    assert precos.iloc[0] == 1234.56 and precos.iloc[1] == 0.5 and np.isnan(precos.iloc[2])
    duplicada = pd.concat([antiga.iloc[:2], antiga.iloc[:1]], ignore_index=True)
    try:
        comparar_bases_insumos(duplicada, nova)
    except ValueError:
        pass
    else:
        raise AssertionError("código duplicado deveria ser erro")
    print(
        "Inflação de insumos OK: geométrica {:.2%}, mediana {:.2%}, "
        "incluídos/desativados {}/{}".format(
            resultado.resumo["reajuste_medio_geometrico"],
            resultado.resumo["reajuste_mediano"],
            resultado.resumo["incluidos"],
            resultado.resumo["desativados"],
        )
    )


def testar_curva_abc() -> None:
    # Fora de ordem de propósito: 50, 30, 10, 10 (soma 100).
    tabela = curva_abc([10, 50, 10, 30], ["c", "a", "d", "b"])
    assert list(tabela["rotulo"]) == ["a", "b", "c", "d"]
    # Critério valor 80/95: A fecha em 80% exatos; os dois itens de 10% são B.
    assert list(tabela["classe"]) == ["A", "A", "B", "B"]
    resumo = resumo_abc(tabela)
    assert abs(resumo["valor_acumulado_20pct_itens"] - 0.40) < 1e-12  # interpola 0->50%
    assert abs(resumo["fracao_itens_para_80pct_valor"] - 0.50) < 1e-12
    por_itens = curva_abc(np.arange(100, 0, -1), criterio="itens")
    assert (por_itens["classe"] == "A").sum() == 20
    assert (por_itens["classe"] == "B").sum() == 30
    planilha = pd.DataFrame(
        [["Curva ABC", None], ["Item", "Peso"], ["x", "50,0%"], ["y", "30%"], ["z", None]]
    )
    pesos = extrair_pesos_planilha(planilha)
    assert np.allclose(pesos, [0.625, 0.375])  # renormaliza 50/80 e 30/80
    fig, _ = plotar_curva_abc(tabela)
    fig.savefig("/tmp/curva_abc_teste.png", dpi=60)
    print(
        "Curva ABC OK: 20% dos itens = {:.0%} do valor; "
        "80% do valor em {:.0%} dos itens".format(
            resumo["valor_acumulado_20pct_itens"],
            resumo["fracao_itens_para_80pct_valor"],
        )
    )


def testar_curva_s() -> None:
    tabela = curva_s_normal(12)
    assert abs(tabela["fracao_periodo"].sum() - 1.0) < 1e-12
    assert abs(tabela["fracao_acumulada"].iloc[-1] - 1.0) < 1e-12
    assert tabela["fracao_acumulada"].is_monotonic_increasing
    # Sino centrado, pico no meio; assimetria leve e declarada: a cauda
    # esquerda cai no 1º período, então ele carrega mais que o último.
    fracoes = tabela["fracao_periodo"].to_numpy()
    assert fracoes[0] > fracoes[-1]
    assert np.allclose(fracoes, fracoes[::-1], atol=0.01)
    assert fracoes.argmax() in (5, 6)
    valores = distribuir_valor_curva_s(1_200_000.0, 12)
    assert abs(valores["valor_acumulado"].iloc[-1] - 1_200_000.0) < 1e-6
    assert curva_s_normal(1)["fracao_periodo"].iloc[0] == 1.0
    try:
        curva_s_normal(0)
    except ValueError:
        pass
    else:
        raise AssertionError("n=0 deveria ser erro")
    print(
        "Curva S normal OK: 12 períodos, pico {:.2%} no período {}, "
        "acumulado final {:.0%}".format(fracoes.max(), int(fracoes.argmax()) + 1, 1.0)
    )

def testar_curvas_s():
    import math
    import curvas_s
    def perto(a,b,tol=1e-9):
        assert abs(a-b)<=tol, f'{a} != {b}'
    # --- Curvas S -------------------------------------------------------------
    n = 18
    perto(float(curvas_s.trapezio_acumulada(0, n)), 0.0)
    perto(float(curvas_s.trapezio_acumulada(6, n)), 2 / 9)    # fim da mobilização
    perto(float(curvas_s.trapezio_acumulada(15, n)), 8 / 9)   # fim do patamar
    perto(float(curvas_s.trapezio_acumulada(18, n)), 1.0)
    perto(float(curvas_s.trapezio_densidade(9, n)), 4 / (3 * 18))
    # integral numérica fina da densidade = 1
    t = np.linspace(0, n, 180001)
    perto(np.trapz(curvas_s.trapezio_densidade(t, n), t), 1.0, 1e-6)
    perto(float(curvas_s.normal_acumulada(0, n)), 0.0)
    perto(float(curvas_s.normal_acumulada(9, n)), 0.5)
    perto(float(curvas_s.normal_acumulada(18, n)), 1.0)
    perto(float(curvas_s.padrao_acumulada(0, n, 45, 2.15)), 0.0)
    perto(float(curvas_s.padrao_acumulada(18, n, 45, 2.15)), 1.0)
    # valor conferido à mão: 1-(1-0,5**log10(50))**2
    perto(float(curvas_s.padrao_acumulada(9, n, 50, 2.0)),
          1 - (1 - 0.5 ** math.log10(50)) ** 2, 1e-12)
    perto(float(curvas_s.logistica_acumulada(9, n)), 0.5)
    for metodo in ("trapezio", "normal", "padrao", "logistica"):
        curva = curvas_s.curva_periodos(n, metodo)
        perto(curva["mensal"].sum(), 1.0)
        assert np.all(curva["mensal"] >= 0)
    print("curvas_s: trapézio 2/9 e 8/9, normal/logística 0,5 no meio, "
          "mensais somam 1 nos 4 métodos; padrão(I=45,S=2.15) no mês 9 =",
          round(float(curvas_s.padrao_acumulada(9, n, 45, 2.15)), 4))


if __name__ == "__main__":
    testar_inflacao_insumos()
    testar_curva_abc()
    testar_curva_s()
    testar_curvas_s()
    print("Todos os testes de orçamento passaram.")

