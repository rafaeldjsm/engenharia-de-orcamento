# Histórico de orçamento (originais vindos do repositório Engenharia)

Notebooks e dados originais de orçamento de Rafael (2020–2021), movidos
do repositório `Engenharia` na reorganização por tema de 22/12/2026.
São registro histórico e de estudo; o trabalho vivo é a ferramenta web
na raiz deste repositório e os módulos em `../python/`.

| Arquivo | O que é | Estado |
|---|---|---|
| `InsuSINAPI.ipynb` | Exploração inicial da base SINAPI DF out/2020 | Rascunho superado pela importação oficial atual |
| `SINAPI_Preco_Ref_Insumos_DF_102020_Desonerado.XLS` | Base oficial antiga DF out/2020 | Histórico; não usar como fonte atual |
| `_SINAPI_Relatório_Família_de_Insumos_2021_10.csv` | Famílias de insumos SINAPI out/2021 | Histórico; famílias vigentes ainda não importadas na ferramenta |
| `compara_inflacao_insumos.ipynb` | Comparação SINAPI PB mai/2020 × out/2021 | Não reproduzível como está (bases PB fora do repo); versão melhorada em `../python/inflacao_insumos_sinapi.py` |
| `curvasn.ipynb` / `curvasn.py` | Curva S normal de desembolso | Duplicação literal entre si; versão melhorada em `../python/curva_s_normal.py` |
| `graph_curvaABC.ipynb` | Gráfico de curva ABC de planilha de pesos | Versão melhorada em `../python/curva_abc.py` |
| `Curvas_S.ipynb` | Curvas S de agregação de custos (trapézio, normal, padrão) | Versão melhorada em `../python/curvas_s.py` |

Para orçamento atual, importar o pacote mensal vigente da Caixa na
ferramenta web; bases antigas aqui não são fonte de preço.
