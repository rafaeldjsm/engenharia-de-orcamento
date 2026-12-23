# Módulos Python de orçamento

Versões melhoradas, documentadas e testadas dos notebooks históricos em
`../historico/` (movidos do repositório Engenharia em 22/12/2026).
Funções puras, docstrings e type hints em português, pandas/numpy
vetorizados onde eficiente. Reajustes sempre em média geométrica,
nunca aritmética.

| Arquivo | Origem | O que entrega |
|---|---|---|
| `curva_abc.py` | `graph_curvaABC.ipynb` | ABC por valor (80/95) ou por itens (20/50), marcas 20%/80%, extração de planilha `Peso`, gráfico Pareto |
| `curva_s_normal.py` | `curvasn.ipynb`/`curvasn.py` | Curva S normal paramétrica e distribuição de valor por período |
| `curvas_s.py` | `Curvas_S.ipynb` | Curvas S de custos: trapézio, normal, padrão de Lara e logística, normalizadas nos dois extremos |
| `inflacao_insumos_sinapi.py` | `compara_inflacao_insumos.ipynb`, `InsuSINAPI.ipynb` | Incluídos/desativados/comuns entre duas bases, reajuste por insumo, resumo geométrico/mediana/quantis, anualização |
| `teste_orcamento.py` | — | Teste sintético dos quatro módulos: `python3 teste_orcamento.py` |

Avaliação de imóveis (Ross-Heidecke, RegLin) não é orçamento e fica no
repositório Engenharia / reglin-avaliacao.
