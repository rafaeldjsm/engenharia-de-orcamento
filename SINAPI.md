# Desenho da importação SINAPI — Engenharia de Orçamento

Decisões de Rafael em 22/12/2026: repositório **Engenharia de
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

**Não verificado ainda:** nomes internos de abas e colunas dos XLSX
atuais. Antes de codificar o parser, baixar um pacote mensal oficial,
inspecionar o layout real e registrar o mapeamento com a competência
testada. Layout de relatório muda; parser sem fixture real é chute.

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

### Fases sugeridas

1. Baixar um pacote XLSX oficial, inspecionar abas/colunas e fechar o
   mapeamento com fixture pequena e testes de conferência.
2. Script de pré-processamento competência → JSON compacto por
   UF/regime + importação desse JSON na página, busca e montagem do
   orçamento com ABC/HH.
3. Importação direta do XLSX no navegador, se o tamanho e o layout
   permitirem sem travar a página.
4. Taxonomia e links de caderno técnico oficiais; diff entre
   competências (o que mudou de preço/coeficiente).
