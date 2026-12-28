# Engenharia de Orçamento

Ferramenta aberta de auxílio à elaboração de orçamento de obras:
geração da planilha de insumos, Curva ABC de insumos, de mão de obra e
de horas-homem, para apoiar custos e planejamento. Criada a partir dos
notebooks que usei em orçamentos reais, com SINAPI e composições
próprias. Roda inteiramente no navegador; nenhum dado sai da máquina.
Núcleo em JavaScript puro, sem Pyodide.

Dimensionamento de perfis e estruturas metálicas mora no repositório
[Engenharia](https://github.com/rafaeldjsm/Engenharia), pasta
`estruturas_metalicas/`; aqui entra só a quantidade (massa linear ×
comprimento = kg na composição). Avaliação de imóveis (Ross-Heidecke,
RegLin) também fica fora daqui.

## Mapa do repositório

| Pasta / arquivo | Conteúdo |
|---|---|
| `index.html` + cores JS | Ferramenta web: CSV do usuário ou pacote oficial SINAPI da Caixa, ABC de serviços/insumos/mão de obra, HH, explosão, curva S, sensibilidade, encargos na importação |
| `python/` | Módulos Python melhorados e testados: curva ABC, curvas S, inflação de insumos entre competências |
| `historico/` | Notebooks e bases originais de orçamento (2020–2021), movidos do repositório Engenharia; registro, não fonte atual |
| `SINAPI.md` | Desenho, mapeamento verificado e limites da importação SINAPI |
| `exemplo.csv` | Exemplo sintético completo |

## Análises inventariadas no código original e o que entrou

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

## Base SINAPI oficial

Importação implementada em `sinapi_core.js`, sem biblioteca externa e
sem CDN: o usuário importa o ZIP mensal da Caixa
(`SINAPI-AAAA-MM-formato-xlsx.zip`) ou o `SINAPI_Referência_AAAA_MM.xlsx`
de dentro dele, escolhe UF e regime (sem desoneração, com desoneração
ou sem encargos), busca composições e insumos por código ou palavras,
monta o orçamento com quantidades e semanas, e calcula ABC, HH,
sensibilidade e curva S com competência, UF e regime declarados.
Encargos da ferramenta ficam em 0% para SINAPI, porque o custo já vem
no regime; os encargos horista/mensalista da base aparecem no resumo.
Insumo sem preço na UF escolhida bloqueia o cálculo com a lista dos
faltantes, em vez de entrar como zero. Mão de obra horista "com
encargos complementares" é reconhecida como categoria para o HH;
mensalista segue como composição, declarado na importação.

Layout verificado no arquivo real `SINAPI_Referência_2025_11.xlsx`
(competência 11/2025): abas ISD/ICD/ISE, CSD/CCD/CSE e Analítico,
cabeçalho na linha 10, 27 UF em colunas, código de composição em
fórmula HYPERLINK. Teste reproduzível:
`node teste_sinapi_node.js caminho/do/arquivo.xlsx` — no arquivo de
11/2025, SP sem desoneração, piso podotátil (104658) e alvenaria
9x19x19 (103328) recalculam a R$ 0,03 do custo publicado, ABC de
insumos fecha com o total e o HH reconhece pedreiro, servente e
operador de betoneira. Desenho e limites em `SINAPI.md`.

## Arquivos

- `index.html` — página no padrão visual do RegLin.
- `engenharia_orcamento_core.js` — núcleo puro (parser, explosão, ABC, HH, encargos,
  sensibilidade, curva S), roda no navegador e em Node.
- `exemplo.csv` — exemplo sintético (salários-base sem encargos; usar 80% no campo).
- `sinapi_core.js` — leitura do XLSX/ZIP oficial e mapeamento SINAPI.
- `teste_sinapi_node.js` — teste com o arquivo oficial real.
- `SINAPI.md` — desenho, mapeamento verificado e limites da importação.

## Limites e pendências

- Percentual de mão de obra e famílias/coeficientes: arquivos separados
  do ZIP mensal, ainda não importados (ver `SINAPI.md`).
- Exportação das tabelas em CSV/Excel para download: pendente.
- Bases em `historico/` são antigas; preço atual só do pacote oficial
  vigente da Caixa importado na ferramenta.
