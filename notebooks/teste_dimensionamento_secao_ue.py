#!/usr/bin/env python3
"""Teste essencial do notebook dimensionamento_secao_ue_melhorado.ipynb.

Extrai e executa as células de código do notebook (sem Jupyter) e confere:
1. propriedades de um perfil contra integração numérica independente da
   linha média (trechos planos + arcos discretizados, cantos arredondados);
2. correções declaradas (espessura 6,3 mm; combinação M+V com cortante
   real; distorcional pendente sem M_dist; interpolação da Tabela 14);
3. que verificações e tabela de todos os perfis retornam valores finitos
   e coerentes.

Uso: python3 teste_dimensionamento_secao_ue.py
"""
from __future__ import annotations

import json
import math
import pathlib

import numpy as np

PASTA = pathlib.Path(__file__).resolve().parent
NOTEBOOK = PASTA / "dimensionamento_secao_ue_melhorado.ipynb"


def carregar_notebook() -> dict:
    """Executa as células de código do notebook e devolve o namespace."""
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    ns: dict = {}
    for celula in nb["cells"]:
        if celula["cell_type"] == "code":
            exec(compile("".join(celula["source"]), "<notebook>", "exec"), ns)
    return ns


def propriedades_numericas(bw: float, bf: float, D: float, t: float) -> dict:
    """Integração independente da linha média (ri = t, arcos discretizados).

    Coordenadas: x a partir da linha média da alma, y a partir da linha
    média da mesa inferior. Retorna A, xg (da face externa da alma),
    Ix, Iy, x0 (centroide -> centro de cisalhamento) e Cw setorial.
    """
    rm = t + 0.5 * t
    am, bm, cm = bw - t, bf - t, D - 0.5 * t
    pts: list[tuple[float, float]] = []

    def linha(p, q, n=400):
        for s in np.linspace(0, 1, n, endpoint=False):
            pts.append((p[0] + s * (q[0] - p[0]), p[1] + s * (q[1] - p[1])))

    def arco(centro, a0, a1, n=400):
        for a in np.linspace(a0, a1, n, endpoint=False):
            pts.append((centro[0] + rm * math.cos(a), centro[1] + rm * math.sin(a)))

    linha((bm, cm), (bm, rm))                 # lábio inferior
    arco((bm - rm, rm), 0, -math.pi / 2)      # dobra lábio-mesa
    linha((bm - rm, 0), (rm, 0))              # mesa inferior
    arco((rm, rm), -math.pi / 2, -math.pi)    # dobra mesa-alma
    linha((0, rm), (0, am - rm))              # alma
    arco((rm, am - rm), math.pi, math.pi / 2)
    linha((rm, am), (bm - rm, am))            # mesa superior
    arco((bm - rm, am - rm), math.pi / 2, 0)
    linha((bm, am - rm), (bm, am - cm))       # lábio superior
    P = np.array(pts + [pts[-1]])
    seg = np.diff(P, axis=0)
    ds = np.hypot(seg[:, 0], seg[:, 1])
    mid = (P[:-1] + P[1:]) / 2
    L = ds.sum()
    xg = (mid[:, 0] * ds).sum() / L           # da linha média da alma
    yg = (mid[:, 1] * ds).sum() / L
    Ix = t * ((mid[:, 1] - yg) ** 2 * ds).sum()
    Iy = t * ((mid[:, 0] - xg) ** 2 * ds).sum()
    # Setorial: polo sobre o eixo de simetria; xp do centro de cisalhamento
    # pela condição de integral omega*(y-yg) ds = 0.
    domega = mid[:, 0] * seg[:, 1] - (mid[:, 1] - yg) * seg[:, 0]
    omega = np.concatenate([[0], np.cumsum(domega)])[:-1] + domega / 2
    xp = (omega * (mid[:, 1] - yg) * ds).sum() / ((mid[:, 1] - yg) ** 2 * ds).sum()
    omega_p = omega - xp * (mid[:, 1] - yg)
    omega_p -= (omega_p * ds).sum() / L
    return {
        "A_mm2": t * L, "xg_mm": xg + 0.5 * t, "Ix_mm4": Ix, "Iy_mm4": Iy,
        "x0_mm": xg - xp, "Cw_mm6": t * (omega_p**2 * ds).sum(),
    }


def main() -> None:
    ns = carregar_notebook()
    PerfilUe, Material = ns["PerfilUe"], ns["Material"]
    propriedades, buscar = ns["propriedades"], ns["buscar_perfil"]
    mat = Material()

    # 1) Propriedades vs. integração independente (100 x 40 x 17 x 1,2)
    perfil = buscar("100 x 40 x 17 x 1,2")
    pr = propriedades(perfil)
    num = propriedades_numericas(100, 40, 17, 1.2)
    print("\nConferência independente — Ue 100 x 40 x 17 x 1,2")
    for campo, tol in [("A_mm2", 0.01), ("xg_mm", 0.01), ("Ix_mm4", 0.01),
                       ("Iy_mm4", 0.01), ("x0_mm", 0.01), ("Cw_mm6", 0.06)]:
        formula, numerico = getattr(pr, campo), num[campo]
        erro = abs(formula - numerico) / numerico
        print(f"  {campo:8s} fórmula={formula:12.2f}  numérico={numerico:12.2f}  "
              f"erro={erro * 100:.2f}% (tol {tol * 100:.0f}%)")
        assert erro <= tol, campo
    # Cw da fórmula é de cantos vivos: espera-se acima do numérico arredondado.
    assert pr.Cw_mm6 > num["Cw_mm6"]

    # 2) Correções declaradas
    assert len(ns["PERFIS"]) == 85
    for nome in ("200 x 75 x 30 x 6,3", "250 x 85 x 25 x 6,3", "300 x 85 x 25 x 6,3"):
        assert buscar(nome).t_mm == 6.3, nome
    print("Tabela: 85 perfis; três entradas ambíguas com t = 6,3 mm (rótulo do original).")

    # Tabela 14: ponto da grade exato e clamp sinalizado fora da grade.
    assert ns["d_bw_minimo"](0.4, 100.0) == (0.12, False)
    valor, fora = ns["d_bw_minimo"](0.3, 30.0)
    assert fora and valor == 0.25
    print("Tabela 14: (bf/bw=0,4; bw/t=100) -> 0,12 exato; fora da grade -> clamp + flag.")

    # Combinação M+V usa o cortante real (regressão do N_meio = 0).
    comb = ns["combinacao_momento_cortante"]
    sem_v = comb(0.55e6, 1.0e6, 0.0, 13.7e3).indice
    com_v = comb(0.55e6, 1.0e6, 1.1e3, 13.7e3).indice
    assert com_v > sem_v
    print(f"Combinação M+V: índice sem cortante={sem_v:.4f}, com V_Sd=1,1 kN={com_v:.4f}.")

    # Distorcional sem dispensa e sem M_dist: pendente, sem inventar valor.
    perfil_sem_dispensa = buscar("300 x 85 x 25 x 2")
    dist = ns["distorcional"](propriedades(perfil_sem_dispensa), mat)
    assert dist.status == "pendente_mdist" and dist.M_Rd_Nmm is None
    dist_ok = ns["distorcional"](propriedades(perfil_sem_dispensa), mat,
                                 M_dist_Nmm=8.0e6)
    assert dist_ok.status == "verificada" and math.isfinite(dist_ok.M_Rd_Nmm)
    print(f"Distorcional 300 x 85 x 25 x 2: sem M_dist -> {dist.status}; "
          f"com M_dist=8 kN·m declarado -> M_Rd={dist_ok.M_Rd_Nmm / 1e6:.3f} kN·m.")

    # 3) Exemplo do notebook: valores finitos e coerentes
    resumo = ns["resumo"]
    for v in (resumo.cisalhamento.V_Rd_N, resumo.mse.M_Rd_Nmm, resumo.flt.M_Rd_Nmm,
              resumo.M_Rd_governante_Nmm, resumo.combinacao.indice,
              resumo.flecha.flecha_mm):
        assert math.isfinite(v) and v > 0
    assert resumo.M_Rd_governante_Nmm == min(resumo.mse.M_Rd_Nmm, resumo.flt.M_Rd_Nmm)
    assert resumo.completo and resumo.distorcional.status == "dispensada"
    print(f"Exemplo: V_Rd={resumo.cisalhamento.V_Rd_N / 1e3:.3f} kN, "
          f"M_Rd MSE={resumo.mse.M_Rd_Nmm / 1e6:.3f} kN·m, "
          f"M_Rd FLT={resumo.flt.M_Rd_Nmm / 1e6:.3f} kN·m, "
          f"governante={resumo.governante}, índice M+V={resumo.combinacao.indice:.4f}, "
          f"flecha={resumo.flecha.flecha_mm:.1f} mm (limite {resumo.flecha.limite_mm:.1f} mm).")

    # Tabela de todos os perfis: completa e finita
    df = ns["df_todos"]
    assert len(df) == 85
    assert np.isfinite(df.select_dtypes("number").to_numpy()).all()
    assert (df["massa_kg_m"] > 0).all() and (df["Ix_cm4"] > 0).all()
    print(f"Tabela-resumo: {len(df)} perfis, todos os valores finitos; "
          f"dispensam distorcional: {int(df['dispensa_distorcional'].sum())}; "
          f"fora da grade Tab.14: {int(df['fora_da_grade_tab14'].sum())}.")

    print("\nTODOS OS TESTES PASSARAM")


if __name__ == "__main__":
    main()
