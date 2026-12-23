"use strict";
/* Teste da importação SINAPI com o arquivo oficial real.
   Uso: node teste_sinapi_node.js caminho/SINAPI_Referência_AAAA_MM.xlsx
   No Node, o inflate vem do zlib; no navegador, DecompressionStream. */
const fs=require("fs"), zlib=require("zlib");
const {lerPacoteSinapi,mapearSinapi,buscarSinapi,validarPrecosSinapi}=
  require("./sinapi_core.js");
const {calcular,explodir,precoUnitario}=require("./engenharia_orcamento_core.js");
(async()=>{
  const caminho=process.argv[2];
  if(!caminho) throw new Error("Informe o caminho do XLSX/ZIP oficial do SINAPI.");
  const buf=fs.readFileSync(caminho);
  const {abas,arquivoInterno}=await lerPacoteSinapi(buf,
    async b=>zlib.inflateRawSync(b));
  console.log("abas:",Object.keys(abas).join(", "),
    arquivoInterno?`(interno: ${arquivoInterno})`:"");
  /* DF tem insumo sem preço neste orçamento: o bloqueio precisa disparar. */
  const baseDf=mapearSinapi(abas,"DF","sem_desoneracao");
  baseDf.orcamento=[{codigo:"104658",quantidade:10,inicio:1,duracao:2},
                    {codigo:"103328",quantidade:50,inicio:1,duracao:3}];
  let bloqueou=false;
  try{ validarPrecosSinapi(baseDf,explodir); }
  catch(e){ bloqueou=true; console.log("bloqueio DF ok:",e.message.slice(0,110)+"…"); }
  if(!bloqueou) throw new Error("Validação de preço faltante não disparou no DF.");
  const base=mapearSinapi(abas,"SP","sem_desoneracao");
  console.log("meta:",JSON.stringify(base.meta));
  console.log("busca alvenaria 9x19:",
    buscarSinapi(base,"alvenaria 9x19x19","COMPOSICAO",3)
      .map(i=>`${i.codigo} ${i.unidade} R$ ${i.precoPublicado}`).join(" | "));
  /* Orçamento de conferência: piso podotátil + alvenaria. */
  base.orcamento=[{codigo:"104658",quantidade:10,inicio:1,duracao:2},
                  {codigo:"103328",quantidade:50,inicio:1,duracao:3}];
  validarPrecosSinapi(base,explodir);
  for(const o of base.orcamento){
    const recalculado=precoUnitario(base,o.codigo,[],0);
    const publicado=base.publicado.get(o.codigo).custo;
    console.log(`${o.codigo}: recalculado R$ ${recalculado.toFixed(2)} `+
      `publicado R$ ${publicado.toFixed(2)} `+
      `diferença R$ ${(recalculado-publicado).toFixed(2)}`);
  }
  const r=calcular(base,{encargosPercentual:0});
  const somaAbc=r.abcInsumos.reduce((s,i)=>s+i.valor,0);
  console.log(`total R$ ${r.total.toFixed(2)} | ABC insumos R$ ${somaAbc.toFixed(2)} `+
    `| HH ${r.hhTotal.toFixed(1)} h | categorias: `+
    Object.entries(r.hhCategorias).map(([c,v])=>`${c} ${v.toFixed(1)}h`).join("; "));
  if(Math.abs(somaAbc-r.total)>0.01) throw new Error("ABC de insumos não fecha com o total.");
  if(!(r.hhTotal>0)) throw new Error("HH zerado: mão de obra não foi reconhecida.");
  console.log("OK");
})().catch(e=>{ console.error(e); process.exit(1); });
