"use strict";
/* Engenharia de Orçamento — núcleo de cálculo (navegador e Node).
   Origem: notebooks orchard de Rafael (SINAPI + composições próprias).
   Entrada: um CSV único; ver README.md para o formato.
   Encargos sociais: percentual informado na importação, aplicado
   somente sobre insumos de natureza mao_de_obra. Use 0 quando o preço
   da mão de obra já incluir encargos (por exemplo, base SINAPI no
   regime escolhido), para não contar duas vezes. */
function numero(v){ if(v===undefined||v===null||v==="") return NaN;
  return Number(String(v).trim().replace(/\./g,"").replace(",",".")); }
function analisarCsv(texto){
  const linhas=texto.replace(/^\uFEFF/,"").split(/\r?\n/).filter(l=>l.trim());
  if(linhas.length<2) throw new Error("CSV vazio ou só com cabeçalho.");
  const sep=(linhas[0].match(/;/g)||[]).length>=(linhas[0].match(/,/g)||[]).length?";":",";
  const cab=linhas[0].split(sep).map(s=>s.trim().toLowerCase());
  const reg=linhas.slice(1).map((l,i)=>{const p=l.split(sep);const o={_linha:i+2};
    cab.forEach((c,j)=>o[c]=(p[j]??"").trim());return o;});
  const insumos=new Map(), composicoes=new Map(), orcamento=[];
  for(const r of reg){ const tipo=(r.tipo||"").toUpperCase(), cod=r.codigo;
    if(!cod) throw new Error(`Linha ${r._linha}: código vazio.`);
    if(tipo==="INSUMO") insumos.set(cod,{codigo:cod,descricao:r.descricao,unidade:r.unidade,
      natureza:(r.natureza||"outros").toLowerCase(),categoria:r.categoria||"",
      preco:numero(r.preco_unitario)});
    else if(tipo==="COMPOSICAO") composicoes.set(cod,{codigo:cod,descricao:r.descricao,
      unidade:r.unidade,itens:[]});
    else if(tipo==="ITEM"){ /* pai pode ser declarado depois: guarda provisório */
      (composicoes._pendentes??=[]).push(r); }
    else if(tipo==="ORCAMENTO") orcamento.push({codigo:cod,quantidade:numero(r.quantidade),
      inicio:numero(r.inicio_semana)||1,duracao:numero(r.duracao_semanas)||1});
    else throw new Error(`Linha ${r._linha}: tipo desconhecido "${r.tipo}" (use INSUMO, COMPOSICAO, ITEM ou ORCAMENTO).`);
  }
  for(const r of (composicoes._pendentes||[])){ const pai=composicoes.get(r.pai);
    if(!pai) throw new Error(`Linha ${r._linha}: composição pai "${r.pai}" não declarada.`);
    pai.itens.push({codigo:r.codigo,coeficiente:numero(r.coeficiente)}); }
  delete composicoes._pendentes;
  if(!orcamento.length) throw new Error("Nenhuma linha ORCAMENTO no CSV.");
  return {insumos,composicoes,orcamento};
}
function explodir(dados,codigo,quantidade,pilha=[]){
  /* Retorna Map codigoInsumo -> quantidade total. Detecta ciclo. */
  if(dados.insumos.has(codigo)) return new Map([[codigo,quantidade]]);
  const comp=dados.composicoes.get(codigo);
  if(!comp) throw new Error(`Código "${codigo}" não é insumo nem composição declarada.`);
  if(pilha.includes(codigo)) throw new Error(`Ciclo entre composições: ${[...pilha,codigo].join(" -> ")}`);
  const total=new Map();
  for(const item of comp.itens){
    if(!(item.coeficiente>0)) throw new Error(`Coeficiente inválido em ${codigo} -> ${item.codigo}.`);
    for(const [k,v] of explodir(dados,item.codigo,quantidade*item.coeficiente,[...pilha,codigo]))
      total.set(k,(total.get(k)||0)+v);
  } return total;
}
function precoEfetivoInsumo(ins,encargosPercentual=0){
  /* Preço-base da mão de obra recebe encargos; demais naturezas, não. */
  return ins.natureza==="mao_de_obra"
    ? ins.preco*(1+encargosPercentual/100) : ins.preco;
}
function precoUnitario(dados,codigo,pilha=[],encargosPercentual=0){
  const ins=dados.insumos.get(codigo);
  if(ins) return precoEfetivoInsumo(ins,encargosPercentual);
  const comp=dados.composicoes.get(codigo);
  if(!comp) throw new Error(`Código "${codigo}" fora da base.`);
  if(pilha.includes(codigo)) throw new Error(`Ciclo entre composições: ${[...pilha,codigo].join(" -> ")}`);
  return comp.itens.reduce((s,i)=>s+i.coeficiente*
    precoUnitario(dados,i.codigo,[...pilha,codigo],encargosPercentual),0);
}
function classificar(linhas,corteA=0.80,corteB=0.95){
  /* linhas ordenadas desc por valor; o item que cruza o corte fecha a classe. */
  const total=linhas.reduce((s,l)=>s+l.valor,0); let acum=0;
  return linhas.map(l=>{ const antes=acum/total; acum+=l.valor;
    return {...l,percentual:l.valor/total,acumulado:acum/total,
      classe:antes<corteA?"A":(antes<corteB?"B":"C")}; });
}
function calcular(dados,opcoes={}){
  const encargosPercentual=Number(opcoes.encargosPercentual??0);
  if(!Number.isFinite(encargosPercentual)||encargosPercentual<0)
    throw new Error("Encargos sociais: informe um percentual maior ou igual a zero.");
  const servicos=dados.orcamento.map(o=>{ const base=dados.composicoes.get(o.codigo)||dados.insumos.get(o.codigo);
    const preco=precoUnitario(dados,o.codigo,[],encargosPercentual);
    const precoSemEncargos=precoUnitario(dados,o.codigo,[],0);
    const explosao=explodir(dados,o.codigo,o.quantidade);
    let hh=0; const hhCat={};
    for(const [cod,q] of explosao){ const ins=dados.insumos.get(cod);
      if(ins.natureza==="mao_de_obra"){ hh+=q; const c=ins.categoria||ins.descricao;
        hhCat[c]=(hhCat[c]||0)+q; } }
    return {codigo:o.codigo,descricao:base.descricao,unidade:base.unidade,
      quantidade:o.quantidade,precoUnitario:preco,
      precoUnitarioSemEncargos:precoSemEncargos,valor:o.quantidade*preco,
      valorSemEncargos:o.quantidade*precoSemEncargos,
      encargos:o.quantidade*(preco-precoSemEncargos),
      hh,hhPorCategoria:hhCat,inicio:o.inicio,duracao:o.duracao,explosao}; });
  const total=servicos.reduce((s,x)=>s+x.valor,0);
  const totalSemEncargos=servicos.reduce((s,x)=>s+x.valorSemEncargos,0);
  const encargosValor=total-totalSemEncargos;
  const abcServicos=classificar([...servicos].sort((a,b)=>b.valor-a.valor));
  const qtdInsumo=new Map();
  for(const s of servicos) for(const [k,v] of s.explosao) qtdInsumo.set(k,(qtdInsumo.get(k)||0)+v);
  const insumos=[...qtdInsumo].map(([cod,q])=>{const ins=dados.insumos.get(cod);
    const preco=precoEfetivoInsumo(ins,encargosPercentual);
    return {codigo:cod,descricao:ins.descricao,unidade:ins.unidade,natureza:ins.natureza,
      categoria:ins.categoria,quantidade:q,precoBase:ins.preco,precoUnitario:preco,
      valorSemEncargos:q*ins.preco,encargos:q*(preco-ins.preco),valor:q*preco};})
    .sort((a,b)=>b.valor-a.valor);
  const maoDeObraBase=insumos.filter(i=>i.natureza==="mao_de_obra")
    .reduce((s,i)=>s+i.valorSemEncargos,0);
  const maoDeObraComEncargos=insumos.filter(i=>i.natureza==="mao_de_obra")
    .reduce((s,i)=>s+i.valor,0);
  const abcInsumos=classificar(insumos);
  const abcMaoDeObra=classificar(insumos.filter(i=>i.natureza==="mao_de_obra"));
  const naturezas={}; for(const i of insumos) naturezas[i.natureza]=(naturezas[i.natureza]||0)+i.valor;
  const hhCategorias={}; for(const s of servicos)
    for(const [c,v] of Object.entries(s.hhPorCategoria)) hhCategorias[c]=(hhCategorias[c]||0)+v;
  const sensibilidade=abcInsumos.filter(i=>i.classe==="A").map(i=>(
    {codigo:i.codigo,descricao:i.descricao,impacto10:0.10*i.valor,
     impactoPercentual:0.10*i.valor/total})).sort((a,b)=>b.impacto10-a.impacto10);
  const semanas=Math.max(...servicos.map(s=>s.inicio+s.duracao-1));
  const curvaS=Array.from({length:semanas},(_,i)=>({semana:i+1,hh:0}));
  for(const s of servicos) for(let w=0;w<s.duracao;w++)
    curvaS[s.inicio-1+w].hh+=s.hh/s.duracao;
  let acum=0; const hhTotal=servicos.reduce((s,x)=>s+x.hh,0);
  curvaS.forEach(p=>{acum+=p.hh;p.acumulado=hhTotal?acum/hhTotal:0;});
  return {total,totalSemEncargos,encargosPercentual,encargosValor,
    maoDeObraBase,maoDeObraComEncargos,servicos,abcServicos,abcInsumos,
    abcMaoDeObra,naturezas,hhCategorias,hhTotal,sensibilidade,curvaS};
}
if(typeof module!=="undefined") module.exports={analisarCsv,calcular,explodir,
  precoUnitario,precoEfetivoInsumo,classificar};
