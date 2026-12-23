# Engenharia de Orçamento — protótipo local (não publicado)

Nome do repositório decidido por Rafael em 22/12/2026: **Engenharia de
orçamento**. Slug GitHub proposto: `engenharia-de-orcamento`
(minúsculas, sem acento, hífens; válido e legível na URL). A pasta
local segue `engenh-orca/` até a publicação.

Ferramenta web no padrão do RegLin a partir dos notebooks **orchard** de
Rafael (orçamento sem COMPOR 90/OrçaFascio: SINAPI + composições
próprias). Roda inteiramente no navegador; nenhum dado sai da máquina.
Diferença para o RegLin: o núcleo é JavaScript puro
(`engenharia_orcamento_core.js`, testável em Node), sem Pyodide — o cálculo é
aritmética e recursão, não precisa de numpy/scipy, e a página abre
instantânea. Se Rafael preferir Python por simetria com o RegLin, a
troca é mecânica.

## Análises inventariadas no código dele e o que entrou

Dos quatro notebooks originais (cnb, home, home2, colab) e do
`orchard_melhorado`:

| Análise | Onde estava | Na ferramenta |
|---|---|---|
| Preço sintético recalculado dos filhos | todos | sim |
| Curva ABC de serviços | todos (`ABCSV.xlsx`) | sim, tabela + Pareto |
| Explosão de composições até insumos | todos (`expORC`) | sim, recursiva com trava de ciclo |
| Curva ABC de insumos | todos (`ABCINSU.xlsx`) | sim, tabela + Pareto |
| Gráfico ABC do Colab (Pareto, marca vermelha dos 20% de itens com anotação) | home, home2, colab | sim, replicado em SVG nos três Paretos |
| Ajuste de arredondamento `k` | todos | não: preço recalculado dos filhos fecha por construção; `k` só faz sentido com preço pronto arredondado da base |
| Família de insumos / mão de obra | home em diante | sim, como coluna `natureza`/`categoria` |
| Horas-homem por serviço (fator 220 no original) | home em diante (`HH_cronograma.xlsx`) | sim, HH total, por unidade e por categoria |
| ABC por natureza + resumo por natureza | melhorado §10 | resumo sim; ABC dentro de cada natureza, não (a ABC de mão de obra cobre o pedido) |
| Sensibilidade +10% dos classe A | melhorado §11 | sim — análise que ele podia ter esquecido |
| HH por categoria + histograma | melhorado §12 | sim |
| Curva S de HH com cronograma | melhorado §12 | sim, distribuição uniforme por serviço |
| Pesquisa de composição (`PesquisaCCU`) | todos | não: faz sentido com base SINAPI carregada, não com CSV do usuário |
| Atualizar orçamento existente escrevendo na planilha | colab | não: depende do layout do arquivo; fora do escopo web |
| Encargos sociais sobre mão de obra | melhorado §12 | sim: percentual indicado na tela de importação, aplicado só à mão de obra e declarado nas saídas |

## Formato de entrada (um CSV só)

Separador `;`, decimal com vírgula. Colunas:
`tipo;codigo;descricao;unidade;natureza;categoria;preco_unitario;quantidade;pai;coeficiente;inicio_semana;duracao_semanas`

- `INSUMO`: natureza em `material`, `mao_de_obra`, `equipamento`,
  `servicos_terceiros`, `outros`; categoria profissional para mão de
  obra; preço unitário. Mão de obra cadastrada em horas: a quantidade
  explodida é o HH.
- `COMPOSICAO`: serviço ou composição auxiliar.
- `ITEM`: filho (`codigo`) dentro do `pai`, com `coeficiente` por
  unidade do pai. Filho pode ser outra composição.
- `ORCAMENTO`: serviço e quantidade; `inicio_semana` e
  `duracao_semanas` opcionais para a curva S.

Exemplo sintético completo em `exemplo.csv` (argamassa auxiliar dentro
da alvenaria, forma e armadura), com salários-base **sem encargos**:
sem encargos, total R$ 17.263,20; com encargos sociais de 80% indicados
na importação, mão de obra-base de R$ 5.366,40, encargos de
R$ 4.293,12 e total de R$ 21.556,32. HH 242,8 h nos dois casos; ABC de
insumos fechando com o total.

## Encargos sociais na importação

Campo percentual na tela de importação, aplicado somente aos insumos
de natureza `mao_de_obra`, sobre o preço-base do CSV. O percentual,
a mão de obra-base, o valor dos encargos e o total sem encargos
aparecem declarados no resumo; a ABC de mão de obra mostra preço-base
e preço com encargos por hora. Deixar em 0% quando o preço já incluir
encargos — em especial ao usar custos SINAPI no regime desonerado ou
não desonerado — para não contar duas vezes.

## Base SINAPI

Desenho completo em `SINAPI.md`: o que o orcamentor oferece como
referência de navegação (classes, grupos, cadernos, página analítica),
o que a Caixa publica oficialmente (ZIP mensal com XLSX de insumos e
composições de todas as UF a partir de 2025), mapeamento para o modelo
CSV, o que roda no navegador e o que pede pré-processamento. Sem
copiar conteúdo ou base de terceiros.

## Arquivos

- `index.html` — página no padrão visual do RegLin.
- `engenharia_orcamento_core.js` — núcleo puro (parser, explosão, ABC, HH, encargos,
  sensibilidade, curva S), roda no navegador e em Node.
- `exemplo.csv` — exemplo sintético (salários-base sem encargos; usar 80% no campo).
- `SINAPI.md` — desenho da importação da base oficial SINAPI/Caixa.

## Decisões pendentes para Rafael

1. Publicar como repositório público `engenharia-de-orcamento`, como o
   `reglin-avaliacao`, com card no site.
2. Núcleo em JavaScript (atual) ou Python/Pyodide por simetria.
3. Importação SINAPI: baixar um pacote XLSX oficial e fechar o
   mapeamento de abas/colunas antes de codificar o parser (ver
   `SINAPI.md`).
4. Exportação das tabelas em CSV/Excel para download.
