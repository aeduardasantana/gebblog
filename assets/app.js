(function(){
var articles=[];var params=new URLSearchParams(location.search);
var categoria=(params.get("categoria")==="Eduarda"?"Desenvolvimento":params.get("categoria"))||"",tag=params.get("tag")||"",q=params.get("q")||"";
var lista=document.getElementById("lista-artigos"),vazio=document.getElementById("estado-vazio"),busca=document.getElementById("busca"),limpar=document.getElementById("limpar-filtros"),titulo=document.getElementById("titulo-lista"),contexto=document.getElementById("contexto-lista");
var seletor=document.getElementById("filtro-categoria"),estadoAcervo=document.getElementById("situacao-acervo");
var editorias=["Empresarial","Educação","Saúde","Inclusão","Tecnologia","Institucional","Desenvolvimento","Fé","Artigos de terceiros"];
var faixaShopping=document.getElementById("geb-discovery");if(faixaShopping)faixaShopping.hidden=(String(categoria).normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase()!=="artigos de terceiros");
function setEstado(t){if(!estadoAcervo)return;estadoAcervo.textContent=t||"";estadoAcervo.hidden=!t;}
function updateURL(){var u=new URLSearchParams();if(categoria)u.set("categoria",categoria);if(tag)u.set("tag",tag);if(q)u.set("q",q);history.replaceState(null,"","./"+(u.toString()?"?"+u.toString():""));}

function esc(v){return String(v||"").replace(/[&<>"']/g,function(m){return {"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#039;"}[m];});}
function norm(v){return String(v||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();}
function cats(a){var c=Array.isArray(a.categorias)?a.categorias.slice():(a.categoria?[a.categoria]:[]);var isPauta=norm(a.serieEditorial)==="gestao em pauta"||(a.tags||[]).some(function(t){return norm(t)==="gestao em pauta";});if(isPauta&&!c.some(function(v){return norm(v)==="institucional";}))c.push("Institucional");return c.filter(Boolean).map(function(x){return norm(x)===norm("Eduarda")?"Desenvolvimento":x;});}
function catsLabel(a){return cats(a).join(" · ");}
function theme(a){var c=cats(a);var categories=["Empresarial","Educação","Saúde","Inclusão","Tecnologia","Institucional","Desenvolvimento","Fé","Artigos de terceiros"];return categories.find(function(x){return c.some(function(y){return norm(y)===norm(x);});})||"Institucional";}
function isoDate(a){var d=String(a.dataPublicacaoISO||"");if(/^\d{4}-\d{2}-\d{2}$/.test(d))return d;var b=String(a.dataPublicacao||"").match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);return b?b[3]+"-"+b[2].padStart(2,"0")+"-"+b[1].padStart(2,"0"):"0000-00-00";}
function orderByPublication(data){return data.slice().sort(function(a,b){var da=isoDate(a),db=isoDate(b);return db.localeCompare(da)||String(b.dataEditorialISO||db).localeCompare(String(a.dataEditorialISO||da))||String(a.titulo||"").localeCompare(String(b.titulo||""),"pt-BR");});}
function mergePublished(data){var map=new Map();articles.concat(data).forEach(function(a){if(a&&a.slug)map.set(a.slug,a);});articles=orderByPublication(Array.from(map.values()));render();}
function url(a){return "./artigo/"+encodeURIComponent(a.slug)+"/";}
function cleanText(v){return String(v||"").replace(/\s+/g," ").trim();}
function isJunkSummary(v){
  var s=cleanText(v);
  return !s || /^\[?https?:\/\//i.test(s) || /blogger\.googleusercontent/i.test(s) || /^(SLUG|TAGS|CATEGORIA|CATEGORIAS|GÊNERO EDITORIAL|AUTOR PÚBLICO|DATA DE PUBLICAÇÃO)\s*:/i.test(s);
}
function fallbackSummary(a){
  var wrap=document.createElement("div");wrap.innerHTML=a.conteudoHTML||"";
  var ps=[].slice.call(wrap.querySelectorAll("p")).map(function(p){return cleanText(p.textContent);}).filter(function(t){
    return t.length>55 && !/^Nota de enquadramento:/i.test(t) && !/^\[?https?:\/\//i.test(t) && !/blogger\.googleusercontent/i.test(t);
  });
  var s=ps[0]||cleanText(a.titulo);
  return s.length>230?s.slice(0,227).replace(/\s+\S*$/,"")+"…":s;
}
function summary(a){return isJunkSummary(a.resumo)?fallbackSummary(a):cleanText(a.resumo);}
function card(a){var t=theme(a);return '<article class="article-card" data-category="'+esc(t)+'"><div class="card-banner"><span class="card-category">'+esc(t)+'</span><span class="card-motif" aria-hidden="true"></span></div><div class="card-content"><p class="card-kicker">'+esc(catsLabel(a))+'</p><h3><a class="stretched" href="'+url(a)+'">'+esc(a.titulo)+'</a></h3><p class="card-summary">'+esc(summary(a))+'</p><div class="tag-list">'+(a.tags||[]).slice(0,2).map(function(t){return '<a class="tag" href="./?tag='+encodeURIComponent(t)+'">'+esc(t)+'</a>';}).join("")+'</div><div class="card-meta"><span>'+esc(a.autorPublico||"Blog GEB")+'</span><time>'+esc(a.dataPublicacao)+'</time></div></div></article>';}
function render(){if(seletor)seletor.value=editorias.some(function(c){return norm(c)===norm(categoria);})?editorias.find(function(c){return norm(c)===norm(categoria);}):"";var nq=norm(q);var out=articles.filter(function(a){if(categoria&&!cats(a).some(function(c){return norm(c)===norm(categoria);}))return false;if(tag&&!(a.tags||[]).some(function(t){return norm(t)===norm(tag);}))return false;if(nq){var hay=norm([a.titulo,summary(a),catsLabel(a),(a.tags||[]).join(" ")].join(" "));if(hay.indexOf(nq)===-1)return false;}return true;});lista.innerHTML=out.map(card).join("");var contador=document.getElementById("contador-artigos");if(contador){contador.textContent=out.length+" "+(out.length===1?"artigo encontrado":"artigos encontrados")+" · "+articles.length+" no acervo publicado";}vazio.hidden=out.length>0;limpar.hidden=!(categoria||tag||q);if(categoria){contexto.textContent="Categoria";titulo.textContent=categoria;}else if(tag){contexto.textContent="Tag";titulo.textContent=tag;}else if(q){contexto.textContent="Busca";titulo.textContent='Resultados para “'+q+'”';}else{contexto.textContent="Últimos conteúdos";titulo.textContent="Conteúdos recentes";}}
document.getElementById("btn-buscar").addEventListener("click",function(){q=busca.value.trim();tag="";updateURL();render();});
busca.addEventListener("keydown",function(e){if(e.key==="Enter")document.getElementById("btn-buscar").click();});
if(seletor)seletor.addEventListener("change",function(v){categoria=seletor.value;q="";tag="";busca.value="";updateURL();render();});
limpar.addEventListener("click",function(){categoria=tag=q="";busca.value="";if(seletor)seletor.value="";updateURL();render();});
busca.value=q;
// Contingência atômica: snapshot completo gerado do mesmo manifesto no deploy.
// Nunca recorrer a índices parciais para mascarar ausência do acervo.
function snapshotIntegral(){
  var snap=window.GEB_CATALOGO_INTEGRAL;
  if(!snap||!Array.isArray(snap.artigos)||!snap.total||snap.total!==snap.artigos.length)return [];
  var all=snap.artigos;
  if(!all.every(function(a){return a&&a.slug&&a.arquivo&&a.status==="Publicado";}))return [];
  if(new Set(all.map(function(a){return a.slug;})).size!==all.length)return [];
  return orderByPublication(all);
}
articles=snapshotIntegral();
render();
if(!articles.length){
  var indicador=document.getElementById("contador-artigos");
  if(indicador)indicador.textContent="Carregando acervo editorial…";
  vazio.hidden=true;
}
var consulta=(window.GEB_BLOG_API&&typeof window.GEB_BLOG_API.consultar==="function")
  ?window.GEB_BLOG_API.consultar({acao:"artigos"})
  :Promise.reject(new Error("API do catálogo não carregada"));
Promise.resolve(consulta).then(function(r){
  if(!r.sucesso||!Array.isArray(r.dados)||!r.dados.length)throw new Error("API sem catálogo integral");
  articles=orderByPublication(r.dados);render();
  setEstado("");
}).catch(function(e){
  if(articles.length){
    render();
    setEstado("Acervo integral exibido a partir da cópia de contingência.");
  }else{
    articles=[];render();vazio.hidden=false;
    var indicador=document.getElementById("contador-artigos");
    if(indicador)indicador.textContent="Acervo indisponível · contagem não verificada";
    vazio.innerHTML="<h3>Conteúdos temporariamente indisponíveis</h3><p>O catálogo editorial não pôde ser consultado. Nenhum artigo foi removido por esta falha de carregamento.</p>";
  }
  console.error("Blog GEB: erro no catálogo",e);
});
})();