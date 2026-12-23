"use strict";
/* Engenharia de Orçamento — importação da base oficial SINAPI/Caixa.
   Lê o XLSX de referência (SINAPI_Referência_AAAA_MM.xlsx), sozinho ou
   dentro do ZIP mensal SINAPI-AAAA-MM-formato-xlsx.zip, inteiramente no
   navegador: nenhum dado sai da máquina e nenhuma biblioteca externa é
   carregada. XLSX é ZIP de XML; aqui só entram o descompactador do
   próprio navegador (DecompressionStream) e leitura de XML por
   expressões regulares sobre as partes necessárias.

   Layout verificado no arquivo real SINAPI_Referência_2025_11.xlsx
   (competência 11/2025, emissão 22/12/2025):
   - Abas ISD/ICD/ISE (insumos sem desoneração, com desoneração, sem
     encargos), CSD/CCD/CSE (composições, mesmos regimes), Analítico.
   - Insumos: cabeçalho na linha 10; classificação, código, descrição,
     unidade, origem de preço e uma coluna de preço por UF (27).
     Encargos sociais horista/mensalista por UF nas linhas 6 e 7.
   - Composições: cabeçalho na linha 10; grupo, código (fórmula
     HYPERLINK cujo último argumento é o código), descrição, unidade e
     pares Custo/%AS por UF.
   - Analítico: cabeçalho na linha 10; grupo, código da composição,
     tipo do item (vazio = linha-cabeça da composição, COMPOSICAO ou
     INSUMO), código do item, descrição, unidade, coeficiente, situação.

   Mão de obra: no SINAPI ela entra sobretudo como composição auxiliar
   "CATEGORIA COM ENCARGOS COMPLEMENTARES" em horas. Para o HH fechar,
   essas composições em H viram insumo-folha de natureza mao_de_obra,
   com preço igual ao custo publicado na UF/regime e categoria igual à
   profissão; os encargos complementares (alimentação, transporte,
   ferramentas) já estão nesse custo e não são explodidos como horas.
   As versões em MES seguem como composição comum, declaradas no
   relatório de importação, porque converter mês em HH exigiria uma
   jornada assumida. */
const UFS_SINAPI=["AC","AL","AM","AP","BA","CE","DF","ES","GO","MA","MG",
  "MS","MT","PA","PB","PE","PI","PR","RJ","RN","RO","RR","RS","SC","SE",
  "SP","TO"];
const REGIMES_SINAPI={
  sem_desoneracao:{rotulo:"Sem desoneração (onerado)",insumos:"ISD",composicoes:"CSD"},
  com_desoneracao:{rotulo:"Com desoneração",insumos:"ICD",composicoes:"CCD"},
  sem_encargos:{rotulo:"Sem encargos sociais",insumos:"ISE",composicoes:"CSE"}};
function decodificarXml(s){ return String(s??"")
  .replace(/&lt;/g,"<").replace(/&gt;/g,">").replace(/&quot;/g,'"')
  .replace(/&apos;/g,"'").replace(/&#(\d+);/g,(_,n)=>String.fromCodePoint(+n))
  .replace(/&amp;/g,"&"); }
async function inflarPadrao(bytes){
  if(typeof DecompressionStream==="undefined")
    throw new Error("Este navegador não tem DecompressionStream para ler o XLSX/ZIP.");
  const fluxo=new Blob([bytes]).stream()
    .pipeThrough(new DecompressionStream("deflate-raw"));
  return new Uint8Array(await new Response(fluxo).arrayBuffer());
}
/* Lista as entradas de um ZIP (diretório central) sem descompactar. */
function entradasZip(buf){
  const v=new DataView(buf.buffer,buf.byteOffset,buf.byteLength);
  let eocd=-1;
  for(let i=buf.length-22;i>=Math.max(0,buf.length-66000);i--)
    if(v.getUint32(i,true)===0x06054b50){ eocd=i; break; }
  if(eocd<0) throw new Error("Arquivo não é um ZIP/XLSX válido (fim de diretório não encontrado).");
  const total=v.getUint16(eocd+10,true); let pos=v.getUint32(eocd+16,true);
  const dec=new TextDecoder("utf-8"); const entradas=[];
  for(let n=0;n<total;n++){
    if(v.getUint32(pos,true)!==0x02014b50) break;
    const metodo=v.getUint16(pos+10,true), comp=v.getUint32(pos+20,true);
    const nomeLen=v.getUint16(pos+28,true), extraLen=v.getUint16(pos+30,true),
          comentLen=v.getUint16(pos+32,true), local=v.getUint32(pos+42,true);
    const nome=dec.decode(buf.subarray(pos+46,pos+46+nomeLen));
    entradas.push({nome,metodo,comp,local});
    pos+=46+nomeLen+extraLen+comentLen;
  } return entradas;
}
async function extrairZip(buf,entrada,inflar=inflarPadrao){
  const v=new DataView(buf.buffer,buf.byteOffset,buf.byteLength);
  const nomeLen=v.getUint16(entrada.local+26,true),
        extraLen=v.getUint16(entrada.local+28,true);
  const inicio=entrada.local+30+nomeLen+extraLen;
  const dados=buf.subarray(inicio,inicio+entrada.comp);
  if(entrada.metodo===0) return dados.slice();
  if(entrada.metodo===8) return inflar(dados);
  throw new Error(`Método de compressão ZIP não suportado (${entrada.metodo}) em ${entrada.nome}.`);
}
function colunaIndice(letras){ let n=0;
  for(const c of letras) n=n*26+(c.charCodeAt(0)-64); return n-1; }
function lerPlanilhaXml(xml,compartilhadas){
  const linhas=[];
  for(const m of xml.matchAll(/<row([^>]*)>([\s\S]*?)<\/row>/g)){
    const linha=[];
    /* Célula vazia autofechada (<c .../>) precisa casar primeiro,
       senão ela engole a célula seguinte até o próximo </c>. */
    for(const c of m[2].matchAll(/<c\s+([^>]*)\/>|<c\s+([^>]*)>([\s\S]*?)<\/c>/g)){
      const attrs=c[1]||c[2]||"", corpo=c[3]||"";
      const ref=(attrs.match(/\br="([A-Z]+)\d+"/)||[])[1]; if(!ref) continue;
      const tipo=(attrs.match(/\bt="([^"]+)"/)||[])[1]||"n";
      let valor=null;
      const f=(corpo.match(/<f[^>]*>([\s\S]*?)<\/f>/)||[])[1];
      const v=(corpo.match(/<v>([\s\S]*?)<\/v>/)||[])[1];
      if(tipo==="s"&&v!==undefined) valor=compartilhadas[+v]??null;
      else if(tipo==="inlineStr")
        valor=[...corpo.matchAll(/<t[^>]*>([\s\S]*?)<\/t>/g)]
          .map(t=>decodificarXml(t[1])).join("");
      else if(v!==undefined&&v!=="") valor=isNaN(+v)?decodificarXml(v):+v;
      /* Código de composição vem como HYPERLINK(...;104658): o valor em
         cache pode vir zerado, o código confiável é o da fórmula. */
      if(f){ const cod=decodificarXml(f).match(/HYPERLINK\([\s\S]*,\s*(\d+)\)\s*$/);
        if(cod) valor=+cod[1]; }
      linha[colunaIndice(ref)]=valor;
    }
    /* Preserva o número real da linha: linhas vazias omitidas no XML
       não deslocam cabeçalho nem dados. */
    const numLinha=+(m[1].match(/\br="(\d+)"/)||[])[1];
    if(numLinha) linhas[numLinha-1]=linha; else linhas.push(linha);
  }
  for(let i=0;i<linhas.length;i++) if(!linhas[i]) linhas[i]=[];
  return linhas;
}
/* Lê um XLSX (ArrayBuffer/Uint8Array) e devolve {nomeDaAba: linhas}. */
async function lerXlsx(entrada,inflar=inflarPadrao){
  const buf=entrada instanceof Uint8Array?entrada:new Uint8Array(entrada);
  const entradas=entradasZip(buf);
  const porNome=new Map(entradas.map(e=>[e.nome,e]));
  const texto=async nome=>{ const e=porNome.get(nome); if(!e) return null;
    return new TextDecoder("utf-8").decode(await extrairZip(buf,e,inflar)); };
  let compartilhadas=[];
  const ss=await texto("xl/sharedStrings.xml");
  if(ss) compartilhadas=[...ss.matchAll(/<si>([\s\S]*?)<\/si>/g)].map(m=>
    [...m[1].matchAll(/<t[^>]*>([\s\S]*?)<\/t>/g)]
      .map(t=>decodificarXml(t[1])).join(""));
  const workbook=await texto("xl/workbook.xml");
  const rels=await texto("xl/_rels/workbook.xml.rels");
  if(!workbook||!rels) throw new Error("XLSX sem workbook.xml: não parece a planilha de referência do SINAPI.");
  const alvo=new Map([...rels.matchAll(/<Relationship[^>]*Id="([^"]+)"[^>]*Target="([^"]+)"/g)]
    .map(m=>[m[1],m[2].replace(/^\//,"").replace(/^xl\//,"")]));
  const abas={};
  for(const m of workbook.matchAll(/<sheet[^>]*name="([^"]+)"[^>]*r:id="([^"]+)"/g)){
    const caminho="xl/"+(alvo.get(m[2])||"");
    const xml=await texto(caminho);
    if(xml) abas[decodificarXml(m[1])]=lerPlanilhaXml(xml,compartilhadas);
  }
  return abas;
}
/* Aceita o ZIP mensal da Caixa ou o XLSX de referência direto. */
async function lerPacoteSinapi(entrada,inflar=inflarPadrao){
  const buf=entrada instanceof Uint8Array?entrada:new Uint8Array(entrada);
  const entradas=entradasZip(buf);
  const referencia=entradas.find(e=>/Refer[êe]ncia.*\.xlsx$/i.test(e.nome))
    ||entradas.find(e=>/\.xlsx$/i.test(e.nome)&&!/familias|manuten|mao_de_obra/i.test(e.nome));
  if(referencia&&!porNomeXlsx(entradas))
    return {abas:await lerXlsx(await extrairZip(buf,referencia,inflar),inflar),
            arquivoInterno:referencia.nome};
  return {abas:await lerXlsx(buf,inflar),arquivoInterno:null};
}
function porNomeXlsx(entradas){ return entradas.some(e=>e.nome==="xl/workbook.xml"); }
const NATUREZA_SINAPI={"MATERIAL":"material","MAO DE OBRA":"mao_de_obra",
  "EQUIPAMENTO (AQUISIÇÃO)":"equipamento","EQUIPAMENTO (LOCAÇÃO)":"equipamento",
  "SERVIÇOS":"servicos_terceiros","ENCARGOS COMPLEMENTARES":"outros",
  "ESPECIAIS":"outros"};
function normalizarTexto(s){ return String(s??"").normalize("NFD")
  .replace(/[\u0300-\u036f]/g,"").toUpperCase(); }
/* Mapeia as abas para o modelo da ferramenta na UF e regime escolhidos. */
function mapearSinapi(abas,uf="DF",regime="sem_desoneracao"){
  const cfg=REGIMES_SINAPI[regime];
  if(!cfg) throw new Error(`Regime desconhecido: ${regime}`);
  const iUf=UFS_SINAPI.indexOf(uf);
  if(iUf<0) throw new Error(`UF desconhecida: ${uf}`);
  const abaIns=abas[cfg.insumos], abaComp=abas[cfg.composicoes],
        abaAna=abas["Analítico"]||abas["Analitico"];
  if(!abaIns||!abaComp||!abaAna)
    throw new Error(`Abas ${cfg.insumos}/${cfg.composicoes}/Analítico não encontradas: `+
      `o arquivo tem ${Object.keys(abas).join(", ")}. Esperado o SINAPI_Referência da Caixa.`);
  const competencia=String(abaIns[2]?.[1]??"").trim();
  const encargosHorista=abaIns[5]?.[5+iUf]??null;
  const encargosMensalista=abaIns[6]?.[5+iUf]??null;
  const insumos=new Map(), semPreco=[];
  for(const r of abaIns.slice(10)){
    if(r[1]===null||r[1]===undefined||r[1]==="") continue;
    const cod=String(r[1]), preco=r[5+iUf];
    const natureza=NATUREZA_SINAPI[normalizarTexto(r[0]).replace("Ã","A")]||
      NATUREZA_SINAPI[String(r[0]||"").toUpperCase()]||"outros";
    insumos.set(cod,{codigo:cod,descricao:String(r[2]||""),unidade:String(r[3]||""),
      natureza,categoria:natureza==="mao_de_obra"?String(r[2]||""):"",
      preco:(preco===null||preco===undefined||preco==="")?NaN:+preco,
      classificacaoSinapi:String(r[0]||""),origemPreco:String(r[4]||"")});
    if(!Number.isFinite(insumos.get(cod).preco)) semPreco.push(cod);
  }
  /* Custos publicados das composições na UF/regime (conferência). */
  const publicado=new Map();
  for(const r of abaComp.slice(10)){
    if(r[1]===null||r[1]===undefined||r[1]==="") continue;
    const custo=r[4+2*iUf];
    publicado.set(String(r[1]),{grupo:String(r[0]||""),
      custo:(custo===null||custo===undefined||custo==="")?NaN:+custo,
      percentualAS:r[5+2*iUf]??null});
  }
  const composicoes=new Map(), catalogo=[]; let atual=null, laborMes=0;
  for(const r of abaAna.slice(10)){
    if(r[1]===null||r[1]===undefined||r[1]==="") continue;
    const codComp=String(r[1]);
    if(!r[2]){ /* linha-cabeça da composição */
      atual={codigo:codComp,descricao:String(r[4]||""),unidade:String(r[5]||""),
        grupo:String(r[0]||""),situacao:String(r[7]||""),itens:[]};
      composicoes.set(codComp,atual);
      catalogo.push({tipo:"COMPOSICAO",codigo:codComp,descricao:atual.descricao,
        unidade:atual.unidade,grupo:atual.grupo,
        precoPublicado:publicado.get(codComp)?.custo??NaN});
    } else if(atual&&codComp===atual.codigo){
      atual.itens.push({codigo:String(r[3]),tipoItem:String(r[2]),
        coeficiente:+r[6],situacao:String(r[7]||"")});
    }
  }
  /* Mão de obra horista com encargos complementares vira insumo-folha. */
  const laborConvertidas=[];
  for(const [cod,comp] of [...composicoes]){
    if(comp.unidade==="H"&&/COM ENCARGOS COMPLEMENTARES/.test(comp.descricao)){
      const categoria=comp.descricao.replace(/\s*COM ENCARGOS COMPLEMENTARES.*$/,"").trim();
      insumos.set(cod,{codigo:cod,descricao:comp.descricao,unidade:"H",
        natureza:"mao_de_obra",categoria,
        preco:publicado.get(cod)?.custo??NaN,
        classificacaoSinapi:"COMPOSIÇÃO DE MÃO DE OBRA",origemPreco:""});
      if(!Number.isFinite(insumos.get(cod).preco)) semPreco.push(cod);
      composicoes.delete(cod); laborConvertidas.push(cod);
    } else if(comp.unidade==="MES"&&/COM ENCARGOS COMPLEMENTARES/.test(comp.descricao))
      laborMes++;
  }
  for(const ins of insumos.values())
    if(ins.classificacaoSinapi!=="COMPOSIÇÃO DE MÃO DE OBRA")
      catalogo.push({tipo:"INSUMO",codigo:ins.codigo,descricao:ins.descricao,
        unidade:ins.unidade,grupo:ins.classificacaoSinapi,precoPublicado:ins.preco});
  return {insumos,composicoes,orcamento:[],catalogo,publicado,
    meta:{competencia,uf,regime,regimeRotulo:cfg.rotulo,
      encargosHorista,encargosMensalista,
      totalInsumos:insumos.size,totalComposicoes:composicoes.size,
      laborConvertidas:laborConvertidas.length,laborMes,semPreco:semPreco.length}};
}
function buscarSinapi(base,termo,tipo="TODOS",limite=50){
  const palavras=normalizarTexto(termo).split(/\s+/).filter(Boolean);
  if(!palavras.length) return [];
  return base.catalogo.filter(item=>
    (tipo==="TODOS"||item.tipo===tipo)&&
    palavras.every(p=>normalizarTexto(item.codigo+" "+item.descricao).includes(p)))
    .slice(0,limite);
}
/* Bloqueia cálculo silencioso com preço faltante na UF escolhida. */
function validarPrecosSinapi(dados,explodirFn){
  const faltantes=new Map();
  for(const o of dados.orcamento)
    for(const cod of explodirFn(dados,o.codigo,o.quantidade).keys()){
      const ins=dados.insumos.get(cod);
      if(ins&&!Number.isFinite(ins.preco)) faltantes.set(cod,ins.descricao);
    }
  if(faltantes.size) throw new Error(
    `Sem preço na UF/regime escolhidos para ${faltantes.size} insumo(s) do orçamento: `+
    [...faltantes].slice(0,8).map(([c,d])=>`${c} ${d}`).join("; ")+
    (faltantes.size>8?"…":"")+". Troque a UF/regime ou retire o serviço.");
}
if(typeof module!=="undefined") module.exports={UFS_SINAPI,REGIMES_SINAPI,
  entradasZip,extrairZip,lerXlsx,lerPacoteSinapi,mapearSinapi,buscarSinapi,
  validarPrecosSinapi,normalizarTexto};
