"""Teste essencial do notebook estruturas_de_aco_3_melhorado.ipynb.

Executa as células de código e confere contra cálculos independentes:
retângulo/círculo analíticos, soma de retângulos, integração numérica da
cantoneira e do Ue, e os exemplos numéricos do original.
Rodar: python3 teste_estruturas_de_aco_3.py  (numpy, pandas)
"""
import json
import math
import pathlib

import numpy as np

AQUI = pathlib.Path(__file__).parent
nb = json.loads((AQUI / "estruturas_de_aco_3_melhorado.ipynb").read_text())
ns: dict = {}
for celula in nb["cells"]:
    if celula["cell_type"] == "code":
        exec("".join(celula["source"]), ns)

poligono = ns["propriedades_poligono"]
grade = ns["propriedades_grade"]
retangulo = ns["retangulo"]

# 1) Retângulo exato.
r = poligono(retangulo(0, 0, 100, 200))
assert math.isclose(r.area_mm2, 20_000) and math.isclose(r.ix_mm4, 100 * 200**3 / 12)
assert math.isclose(r.iy_mm4, 200 * 100**3 / 12) and abs(r.ixy_mm4) < 1e-6

# 2) Círculo: polígono de 720 lados e grade 800x800 contra analítico.
t = np.linspace(0, 2 * np.pi, 720, endpoint=False)
circ = poligono(np.c_[50 * np.cos(t), 50 * np.sin(t)])
assert abs(circ.area_mm2 / (np.pi * 2500) - 1) < 2e-5
assert abs(circ.ix_mm4 / (np.pi * 50**4 / 4) - 1) < 4e-5
g = grade(lambda x, y: x**2 + y**2 <= 2500.0, -50, 50, -50, 50, 800, 800)
assert abs(g.area_mm2 / (np.pi * 2500) - 1) < 0.001
assert abs(g.ix_mm4 / (np.pi * 50**4 / 4) - 1) < 0.001

# 3) Seção I: polígono contra soma independente de 3 retângulos.
compostas = ns["propriedades_compostas"]
i_poly = poligono(ns["poligono_secao_i"](300, 150, 7, 10))
i_ret = compostas([(retangulo(0, 0, 150, 10), 1),
                   (retangulo(71.5, 10, 7, 280), 1),
                   (retangulo(0, 290, 150, 10), 1)])
for campo in ("area_mm2", "ix_mm4", "iy_mm4"):
    assert math.isclose(getattr(i_poly, campo), getattr(i_ret, campo), rel_tol=1e-9), campo

# 4) Cantoneira e Ue contra integração numérica fina (grade 0,05 mm).
def dentro_ue(x, y):
    alma = (x <= 1.2) & (y <= 100)
    mesas = (y <= 1.2) | (y >= 98.8)
    enrij = (x >= 38.8) & ((y <= 17) | (y >= 83))
    return alma | (mesas & (x <= 40)) | enrij

ue = poligono(ns["poligono_ue"](100, 40, 17, 1.2))
ue_num = grade(dentro_ue, 0, 40, 0, 100, 800, 2000)
assert abs(ue.area_mm2 / ue_num.area_mm2 - 1) < 0.002
assert abs(ue.ix_mm4 / ue_num.ix_mm4 - 1) < 0.002
assert abs(ue.iy_mm4 / ue_num.iy_mm4 - 1) < 0.005

# 5) Exemplos do original.
barra = ns["barra_circular_tracionada"](25.4, 35_000.0, 3_500.0)
assert math.isclose(barra.tensao_mpa, 69.07, abs_tol=0.01)
assert math.isclose(barra.alongamento_mm, 1.2088, abs_tol=0.0005)
tirante = ns["area_necessaria_tracao"](210_000.0, ns["MR250"], rosca=True)
assert math.isclose(tirante["diametro_equivalente_mm"], 34.69, abs_tol=0.01)

# 6) Flexão/compressão/cisalhamento executam e são coerentes.
flex = ns["flexao_secao_i"](300, 150, 7, 10, 3_000, ns["MR250"], cb=1.14)
assert flex.m_rd_n_mm == min(flex.m_rd_fla_n_mm, flex.m_rd_flt_n_mm, flex.m_rd_flm_n_mm)
chi = ns["chi_compressao"](np.array([0.0, 1.5, 3.0]))
assert math.isclose(chi[0], 1.0) and chi[1] > chi[2] > 0

print("OK — Ue: A=%.2f mm² Ix=%.0f mm⁴ Iy=%.0f mm⁴ | grade A=%.2f Ix=%.0f"
      % (ue.area_mm2, ue.ix_mm4, ue.iy_mm4, ue_num.area_mm2, ue_num.ix_mm4))
print("OK — I 300x150: A=%.0f Ix=%.3e Iy=%.3e | M_Rd=%.1f kN·m"
      % (i_poly.area_mm2, i_poly.ix_mm4, i_poly.iy_mm4, flex.m_rd_n_mm / 1e6))
print("OK — círculo grade 800: erro A=%.4f%% erro Ix=%.4f%%"
      % (100 * (g.area_mm2 / (np.pi * 2500) - 1),
         100 * (g.ix_mm4 / (np.pi * 50**4 / 4) - 1)))
