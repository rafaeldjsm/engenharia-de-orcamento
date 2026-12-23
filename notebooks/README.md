# Notebooks — Engenharia de Orçamento (preparação local, não publicado)

## Dimensionamento de seção U enrijecida (Ue)

- `dimensionamento_secao_ue_original.ipynb` — original de Rafael
  ("Dimensionamento secao Ue.ipynb", 20 células, modificado em 2021-07-09),
  recuperado do Drive conectado. **Não alterado.** Há material semelhante no
  GitHub dele (`rafaeldjsm/Engenharia`,
  `estruturas_metalicas/Dimensionamento_secao_Ue.ipynb`, provavelmente mesma
  linhagem, e `ESTRUTURAS_DE_ACO_3.ipynb`); nada foi baixado de lá.
- `dimensionamento_secao_ue_melhorado.ipynb` — versão reorganizada e
  corrigida, documentada em português, com exemplo executado e
  tabela-resumo dos 85 perfis. Unidades internas únicas: mm, MPa, N, N·mm.
  Sem `ipywidgets` obrigatório e sem baixar CSV externo.
- `teste_dimensionamento_secao_ue.py` — teste essencial: extrai e executa o
  código do notebook melhorado e confere as propriedades contra integração
  numérica independente da linha média. Rodar com
  `python3 teste_dimensionamento_secao_ue.py` (requer numpy, pandas, scipy).

### Ligação com a ferramenta web Engenharia de Orçamento

O notebook dimensiona/escolhe o perfil; a ferramenta de orçamento (pasta
acima) precifica a quantidade. A ponte é a **massa linear**: quantidade do
perfil na composição [kg] = `massa_kg_m` × comprimento total [m] (idem área
de pintura [m²] = `area_pintura_m2_m` × comprimento). A tabela-resumo do
notebook traz massa linear e área de pintura de todos os perfis para
alimentar o insumo/composição correspondente no orçamento.

### Correções em relação ao original

1. **Entradas de 5 elementos** `[200,75,30,6,3]`, `[250,85,25,6,3]`,
   `[300,85,25,6,3]`: o código lia t = 6 mm e ignorava o quinto elemento.
   Os rótulos do próprio original são `... x 6,3` — espessura de **6,3 mm**,
   com a vírgula decimal virando separador. Corrigido com essa justificativa
   declarada no notebook.
2. **Markdown × código** em `b`, `Ix` e `Cw`: valia o código nos três casos
   (mesa entre duas dobras; termo `0,25·c·(a−c)²` com o fator `c`; numerador
   completo de `Cw`). Conferido por integração numérica independente.
3. **`interp2d`** (removido do SciPy novo, cúbico e com extrapolação
   silenciosa) e a regressão linear paralela da Tabela 14 substituídos por
   `RegularGridInterpolator` linear; fora da grade, clamp à borda com flag
   `fora_da_grade` (o clamp pode ser não conservador para bw/t < 50 —
   dispensa fora da grade é indicativa, não conclusiva).
4. **Bug `Mr_dist == MRd_flt`** (comparação em vez de atribuição): sem
   `M_dist` declarado e sem dispensa pela Tabela 14, o resultado é
   explicitamente `pendente_mdist`. `M_dist` virou entrada opcional
   declarada; o CSV externo do GitHub não é mais baixado.
5. **Combinação M+V** usava `N_meio = 0` no lugar do cortante; agora usa o
   `V_Sd` real.
6. **Flecha**: `lambda_pd` misturava kN·m com kN·cm e faltava o `/lambda_pd`
   no fator de redução de `I_ef`; ambos corrigidos e declarados.
7. **Unidades**: fim da mistura mm/cm com fatores mágicos; conversões só na
   apresentação, com fator explícito. Área de pintura deixou de ser um
   comprimento em mm rotulado m²/m. `G = E/(2(1+nu)) = 76.923 MPa` no lugar
   dos 77.000 arredondados.
8. **Estrutura**: dataclasses e funções com docstrings/type hints retornando
   resultados; sem variáveis globais nem dependência de ordem de células;
   domínio do Caso b do MSE validado com erro claro; exportação Excel virou
   função opcional (não grava arquivo sozinha).

### Limites

Material de estudo/preparação local. **Não substitui projeto estrutural.**
A formulação segue a ABNT NBR 14762:**2010** citada no original — conferir
a norma vigente antes de qualquer uso real. Valores do original mantidos
como parâmetros explícitos: fy = 260 MPa, ri = t, kv = 5, γa1 = 1,1.
`Cw`/`x0` usam cantos vivos na linha média (≈3–5% acima da integração com
cantos arredondados). Não cobre compressão, flexão em y, flexo-compressão,
ligações, enrijecedores transversais, fadiga ou incêndio.

## Estruturas de aço 3

- `estruturas_de_aco_3_original.ipynb` — original de Rafael
  ("ESTRUTURAS DE ACO 3.ipynb", 202 células, criado em 2021-07-09,
  modificado em 2022-09-05), recuperado do Drive conectado pelo ID do link
  do Colab. **Não alterado.** É, segundo ele, um dos notebooks que mais usou
  na elaboração de projetos de engenharia.
- `estruturas_de_aco_3_melhorado.ipynb` — versão organizada (22 células):
  combinações de ações vetorizadas, barra tracionada, peças tracionadas,
  ligações parafusadas, contraventamento nodal, vento (NBR 6123), flexão de
  viga I (FLA/FLT/FLM), compressão e cisalhamento como funções puras
  documentadas, sem widgets/`input()`/estado global. Unidades únicas:
  mm, MPa, N, N·mm.
- **Inércia numérica de figura qualquer (novo):** polígono pela fórmula
  exata de Green/Shoelace generalizada (área, centroide, Ix, Iy, Ixy,
  principais; furos com sinal negativo) e grade de pixels com tabela de
  convergência, conferidos contra retângulo, círculo e o Ue 100×40×17×1,2
  (contorno de cantos vivos: A = 251,04 mm², Ix = 391.479 mm⁴ — difere dos
  247,3 mm² do notebook do Ue, que usa linha média; diferença declarada).
- `teste_estruturas_de_aco_3.py` — executa o notebook e confere contra
  analítico, soma de retângulos e integração numérica fina.

### Correções em relação ao original

1. **Ix da seção W dividido por 12 a mais** na célula de propriedades
   geométricas; propriedades agora vêm do polígono do contorno.
2. **Cisalhamento**: ramo intermediário inalcançável
   (`elif lamb < lamb_p_cort` repetido); corrigido para `lamb <= lambda_r`.
3. **`cpi = -3.0`** por -0,3 na cobertura (fator 10), não reproduzido.
4. Combinações só com permanentes desfavoráveis e descarte por sinal;
   agora as 8 combinações aparecem.
5. Mistura de unidades com fatores mágicos, `np.vectorize`, widgets e
   variáveis reaproveitadas entre exercícios eliminados.

Limites: formulações como no original (NBR 8800:2008; vento pela NBR 6123
citada nele) — conferir normas vigentes. Alma esbelta em flexão (anexo H),
Q de flambagem local e tabelas comerciais ficam fora; Ue tem notebook
próprio. Não substitui projeto estrutural. Ligação com o orçamento: área
do polígono × 7.850 kg/m³ = massa linear; × comprimento = kg na composição.
