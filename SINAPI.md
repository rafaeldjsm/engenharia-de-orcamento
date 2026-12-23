# Desenho da importação SINAPI — Engenharia de Orçamento

Decisões registradas em 22/12/2026: repositório **Engenharia de
orçamento** (slug proposto: `engenharia-de-orcamento`), encargos
sociais indicados na tela de importação e base de comparação no
orcamentor, com dados vindos da fonte oficial SINAPI/Caixa. Nada aqui
copia conteúdo, base ou textos de terceiros; o orcamentor é referência
de experiência de navegação, não fonte de dados.

Fontes consultadas em 22/12/2026:

- Oficial: <https://www.caixa.gov.br/poder-publico/modernizacao-gestao/sinapi/Paginas/default.aspx>
- Comparação: <https://orcamentor.com/sinapi/>

## O que o orcamentor oferece (observado)

- Entrada por navegação taxonômica: classes (Habitação, Fundações e
  Estruturas; Instalações; Saneamento e Infraestrutura), grupos com
  sigla e contagem de composições (ex.: PINT → Pintura Interna, 22
  composições) e caixa de pesquisa.
- Lista do grupo com código, descrição e unidade.
- Página da composição com código, unidade, custo unitário, mês de
  referência e regime (ex.: 10/2026, não desonerado), tabela analítica
  de itens com tipo (C = composição, I = insumo), código, nome, custo
  unitário, quantidade/coeficiente, unidade e custo total.
- Texto do caderno técnico na própria página (itens, equipamento,
  quantificação, aferição, execução, complementares).
- Ressalva declarada: custos exibidos são média nacional no regime
  indicado; valores por estado ficam no aplicativo deles.

Leitura para o nosso desenho: a força deles é **descoberta** (achar a
composição certa e entender o caderno). A força do Engenharia de
Orçamento é **análise do orçamento montado** (ABC, explosão, HH,
sensibilidade, curva S), local e sem servidor. Não precisamos clonar
a navegação deles; precisamos importar bem a base oficial e, no
máximo, oferecer busca por código/descrição e filtro por
classe/grupo quando a taxonomia estiver disponível na fonte oficial.

## O que a Caixa publica (oficial)

Segundo a página oficial, a partir de 2025 os relatórios mensais vêm
em dois ZIP:

- **XLSX**: Relatório de Famílias e Coeficientes; Relatório de
  Manutenções; Relatório de Percentual de Mão de Obra em Composições;
  Relatórios de Insumos e Composições (todas as UF).
- **PDF**: Relatório Analítico de Composições; Relatório de Custos de
  Composições; Relatório de Preços de Insumos.

Relatórios até 2024 seguem organização por estado. A página também
traz metodologias e encargos (livros Metodologias e Conceitos e
Cálculos e Parâmetros, histórico de encargos sociais), cadernos
técnicos, fichas de insumos, composições paramétricas e consulta de
preços e custos por UF, insumo/composição, com ou sem custo.

**Verificado em 22/12/2026** no arquivo real
`SINAPI_Referência_2025_11.xlsx` (competência 11/2025, emissão
22/12/2025, 13 MB, SHA-256
`7e0ab302efabc5e0eb253d3aed6d7f5c8bf82e128e75cc5fb822f208ddc22bd5`).
O download direto da Caixa respondeu 403 ao ambiente de teste, então o
arquivo foi obtido de espelho público do dataset SINAPI (Zenodo,
DOI 10.5281/zenodo.18344137) com MD5 conferido contra o publicado no
espelho (`7d70f730573b7733a430b5938c54688f`); a competência mais recente
na data era 11/2026, cujo layout não foi conferido. Abas reais: Menu,
Busca, ISD, ICD, ISE, CSD, CCD, CSE, Analítico e Analítico com Custo.
Cabeçalho na linha 10 nas abas de dados; insumos com classificação,
código, descrição, unidade, origem de preço e 27 colunas de UF;
composições com grupo, código em fórmula HYPERLINK, descrição, unidade
e pares Custo/%AS por UF; analítico com 63.633 linhas, 9.969
composições-cabeça e itens COMPOSICAO/INSUMO com coeficiente e
situação. Encargos horista/mensalista por UF nas linhas 6 e 7 das
abas de insumos e composições.

## Desenho da importação

### Princípios

1. **Fonte oficial, arquivo do usuário.** O usuário baixa o ZIP/XLSX
   da Caixa e importa na página; nada é raspado do orcamentor nem de
   qualquer terceiro, e nenhum dado sai do navegador.
2. **Competência, UF e regime são parte do dado.** Toda importação
   carrega mês/ano, UF, desonerado ou não desonerado, nome do arquivo
   e hash, e isso aparece declarado nas saídas. Misturar regimes ou
   competências no mesmo orçamento gera alerta, não silêncio.
3. **Encargos sem dupla contagem.** Custo SINAPI já vem no regime
   escolhido, e composições de mão de obra "com encargos
   complementares" já embutem parcelas próprias. Ao importar SINAPI,
   o campo de encargos da tela fica em 0% por padrão, com aviso;
   percentual diferente só como ajuste deliberado e declarado. O
   campo continua valendo para CSV próprio com salário-base.
4. **Proveniência por linha.** Código SINAPI preservado como código;
   origem (insumo/composição), família e origem de preço quando o
   relatório trouxer, guardados para auditoria.

### Mapeamento para o modelo atual

| SINAPI (XLSX oficial) | Modelo da ferramenta |
|---|---|
| Insumo: código, descrição, unidade, preço por UF/regime | `INSUMO`, com natureza classificada (material, mão de obra, equipamento, serviços) por regra auditável + revisão manual nos ambíguos |
| Composição: código, descrição, unidade, custo publicado | `COMPOSICAO`, guardando também o custo publicado para conferência |
| Item analítico: tipo C/I, código, coeficiente | `ITEM` pai/filho; explosão recursiva já existente resolve composições auxiliares |
| Famílias e coeficientes | metadado do insumo; não altera preço sem regra explícita |
| Manutenções | sinalizar incluído/alterado/excluído na competência |
| Percentual de mão de obra | conferência cruzada do HH/custo de mão de obra calculado |

Pontos de atenção do mapeamento:

- **HH a partir de composição de mão de obra:** no SINAPI, pedreiro e
  servente costumam entrar como composição auxiliar "com encargos
  complementares" em horas, não como insumo folha. Para o HH fechar,
  é preciso uma tabela de reconhecimento dessas composições por
  categoria profissional (código/descrição), contando o coeficiente
  em horas sem explodir os encargos complementares como se fossem
  horas. Essa tabela é decisão de domínio e deve ser revisável.
- **Itens sem preço/custo:** a consulta oficial inclui referências
  com e sem custo. Importação deve listar os sem preço e bloquear o
  cálculo silencioso com zero.
- **Arredondamento:** soma dos itens analíticos pode diferir do custo
  publicado em centavos. Declarar a diferença por composição; não
  inventar ajuste `k` sem o usuário ver.
- **Ciclos e referências quebradas:** reusar as travas atuais da
  explosão e reportar código citado e não encontrado.

### O que dá para fazer no navegador

- Ler CSV próprio (já funciona) e, com parser XLSX embutido, ler o
  XLSX oficial importado pelo usuário: XLSX é ZIP de XML, viável com
  `DecompressionStream` + `DOMParser` ou biblioteca leve vendorizada
  com licença compatível. Sem CDN, para a página continuar abrindo
  offline e sem vazar dado.
- Filtrar UF/regime/competência, buscar por código e descrição
  (normalizando acento), montar orçamento, rodar ABC/HH/sensibilidade
  e exportar tabelas — tudo local.
- Guardar a base importada em IndexedDB no navegador do usuário, com
  competência e hash, para não reimportar a cada visita. Isso é dado
  do usuário na máquina dele, não redistribuição nossa.

### O que pede pré-processamento

- **Converter o pacote mensal oficial em formato compacto**
  (JSON/CSV por UF e regime) com script documentado em Python
  (openpyxl), validando totais contra o custo publicado. Motivo: o
  XLSX de todas as UF é grande para parse repetido no navegador e o
  layout precisa de mapeamento versionado por competência.
- **Taxonomia classe/grupo/caderno e textos de caderno técnico:**
  se não vierem estruturados no XLSX, entram como tabela de
  referência montada da documentação oficial, com link para a fonte,
  sem copiar texto de terceiro. Texto integral de caderno é melhor
  linkado à Caixa do que republicado.
- **Publicar base pré-processada no repositório:** só depois de
  conferir termos de uso/redistribuição da Caixa e tamanho. O
  desenho padrão evita isso: cada usuário importa o arquivo oficial
  que baixou.

### Implementado em 22/12/2026

Importação direta no navegador (`sinapi_core.js`), sem biblioteca
externa nem CDN: ZIP mensal ou XLSX de referência, filtro UF/regime,
busca por código/palavras, montagem do orçamento, ABC/HH/sensibilidade
com encargos em 0% declarado, competência/UF/regime nas saídas,
conferência recalculado × custo publicado e bloqueio com lista quando
falta preço na UF. Mão de obra horista "com encargos complementares"
(96 categorias em 11/2025) vira insumo-folha para o HH; mensalista
(92) segue como composição. Teste em Node com o arquivo real:
`teste_sinapi_node.js`.

Limites declarados: percentual de mão de obra, famílias/coeficientes e
manutenções são arquivos separados do ZIP e ainda não são importados;
taxonomia de caderno técnico não é republicada; base não é guardada
entre visitas (sem IndexedDB por enquanto); layout de competências
futuras pode mudar e o parser declara as abas encontradas quando não
reconhece o arquivo.
