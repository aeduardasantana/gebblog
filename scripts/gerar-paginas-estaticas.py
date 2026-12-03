#!/usr/bin/env python3
"""Generate crawlable static HTML for all published Blog GEB articles."""
import json, pathlib, html, re, urllib.parse
ROOT=pathlib.Path(__file__).resolve().parent.parent
BASE="https://blog.grupoeduardabispo.com.br"
manifest=json.loads((ROOT/"conteudo/indices/manifesto-completo.json").read_text(encoding="utf-8"))
template=(ROOT/"artigo.html").read_text(encoding="utf-8")
def esc(x): return html.escape(str(x or ""),quote=True)
def clean(x): return re.sub(r"<[^>]+>"," ",str(x or "")).strip()
def render_static_ctas(markup):
    # Em paginas pre-renderizadas, o CTA precisa funcionar sem JavaScript.
    markup=re.sub(
        r'<p[^>]*>\s*\[CTA\]\s*</p>(.*?)<p[^>]*>\s*\[/CTA\]\s*</p>',
        lambda m: '<section data-geb-component="cta">'+m.group(1)+'</section>',
        markup,flags=re.I|re.S)
    pattern=re.compile(r'<section\b[^>]*\bdata-geb-component=["\x27]cta["\x27][^>]*>.*?</section>',re.I|re.S)
    def convert(m):
        section=m.group(0)
        if 'class="component-button"' in section: return section
        # Preservar o CTA editorial ja aprovado em artigos diarios:
        # apenas normalizar a classe visual do link, sem reescrever texto, destino ou corpo.
        # Suportar as duas classes editoriais ja usadas nos JSON publicados.
        # A conversao preserva literalmente o rotulo, o href e os demais elementos.
        for legacy_class in ('geb-cta-botao', 'geb-cta-button'):
            marker='class="'+legacy_class+'"'
            if marker in section:
                return section.replace(marker,'class="component-button"',1)
        button=re.search(r'<p[^>]*>\s*BOTÃO:\s*(.*?)\s*</p>',section,re.I|re.S)
        link=re.search(r'<p[^>]*>\s*LINK:\s*(https?://[^\s<]+)\s*</p>',section,re.I|re.S)
        if not (button and link): return section
        label=html.unescape(clean(button.group(1)))
        url=html.unescape(link.group(1)).rstrip('.,;')
        if not label or not url.startswith('https://'): return section
        section=section.replace(button.group(0),'',1).replace(link.group(0),'',1)
        section=section.replace('data-geb-component="cta"',
            'data-geb-component="cta" class="geb-component cta-component" data-type="cta"',1)
        action='<a class="component-button" href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+esc(label)+'</a>'
        return section.replace('</section>',action+'</section>',1)
    return pattern.sub(convert,markup)

def render_static_references(refs,markup):
    # Dados estruturados ou referencias antigas no corpo: nunca duplicar.
    if re.search(r'<h[2-4][^>]*>\s*(?:fontes e referências|referências(?: bibliográficas)?|fontes consultadas)\s*</h[2-4]>',markup,re.I):
        return ''
    if isinstance(refs,str):
        refs=[v.strip() for v in refs.split('\n') if v.strip()]
    if not isinstance(refs,list): return ''
    items=[]
    for ref in refs:
        if isinstance(ref,dict):
            ref=(str(ref.get('titulo') or ref.get('fonte') or '')+' '+str(ref.get('url') or '')).strip()
        if not isinstance(ref,str) or not ref.strip(): continue
        ref=ref.strip()
        match=re.search(r'https?://[^\s<>"]+',ref)
        if match:
            url=match.group(0).rstrip('.,;)')
            description=(ref[:match.start()]+ref[match.end():]).strip()
            items.append('<p class="reference-item">'+esc(description)+' <a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">Acessar fonte ↗</a></p>')
        else:
            items.append('<p class="reference-item">'+esc(ref)+'</p>')
    return ''.join(items)

count=0
for item in manifest:
    slug=item["slug"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]+",slug): raise ValueError("Invalid slug: "+slug)
    source=(ROOT/"conteudo"/item["arquivo"].removeprefix("./")).resolve()
    if not source.is_relative_to((ROOT/"conteudo").resolve()): raise ValueError("Unsafe path")
    data=json.loads(source.read_text(encoding="utf-8"))
    if data.get("slug")!=slug or data.get("status")!="Publicado": raise ValueError("Article mismatch: "+slug)
    url=BASE+"/artigo/"+urllib.parse.quote(slug)+"/"
    title=esc(data.get("tituloSEO") or data.get("titulo") or "Blog GEB")
    description=esc(data.get("descricaoSEO") or data.get("resumo") or "")
    category=esc(data.get("categoria") or "")
    content=data.get("conteudoHTML") or ""
    if not content.strip(): raise ValueError("Empty article: "+slug)
    content=render_static_ctas(content)
    references=render_static_references(data.get("referenciasPublicas") or [],content)
    output=template
    # Pagina publicada tem artigo estatico valido, sem quadro de erro dinamico.
    output=re.sub(r'<section id="erro-artigo"[^>]*>.*?</section>','',output,count=1,flags=re.S)
    if references:
        old='<section id="referencias" class="article-references container narrow" hidden><p class="eyebrow">Referências</p><h2>Fontes e referências</h2><div id="lista-referencias"></div></section>'
        new='<section id="referencias" class="article-references container narrow"><p class="eyebrow">Referências</p><h2>Fontes e referências</h2><div id="lista-referencias">'+references+'</div></section>'
        if old not in output: raise ValueError("Reference placeholder missing in article template")
        output=output.replace(old,new,1)
    output=re.sub(r"<title>.*?</title>","<title>"+title+" | Blog GEB</title>",output,count=1,flags=re.S)
    output=re.sub(r'<meta name="description" content="[^"]*">','<meta name="description" content="'+description+'">',output,count=1)
    output=re.sub(r'<link id="canonical-link" rel="canonical" href="[^"]*">','<link id="canonical-link" rel="canonical" href="'+url+'">',output,count=1)
    output=output.replace('<meta id="og-title" property="og:title" content="Blog GEB">','<meta id="og-title" property="og:title" content="'+title+'">')
    output=output.replace('<meta id="og-description" property="og:description" content="">','<meta id="og-description" property="og:description" content="'+description+'">')
    output=output.replace('<meta id="og-url" property="og:url" content="">','<meta id="og-url" property="og:url" content="'+url+'">')
    output=output.replace('<article id="artigo" class="article-shell" hidden>','<article id="artigo" class="article-shell">')
    output=output.replace('<p id="categoria" class="eyebrow"></p>','<p id="categoria" class="eyebrow">'+category+'</p>')
    output=output.replace('<h1 id="titulo"></h1>','<h1 id="titulo">'+esc(data.get("titulo"))+'</h1>')
    output=output.replace('<p id="subtitulo" class="article-subtitle"></p>','<p id="subtitulo" class="article-subtitle">'+esc(data.get("subtitulo"))+'</p>')
    output=output.replace('<span id="autor"></span>','<span id="autor">'+esc(data.get("autorPublico") or "Blog GEB")+'</span>')
    output=output.replace('<time id="data"></time>','<time id="data" datetime="'+esc(data.get("dataPublicacaoISO"))+'">'+esc(data.get("dataPublicacao"))+'</time>')
    output=output.replace('<div id="conteudo-artigo" class="article-body container narrow"></div>','<div id="conteudo-artigo" class="article-body container narrow">'+content+'</div>')
    output=output.replace('<script src="./assets/api-client.js?v=20261025lote10correcao23"></script>','<script src="./assets/api-client.js?v=20261029manifesto214"></script>')
    output=output.replace('<script src="./assets/article.js?v=20261025refs-unicas"></script>','<script src="./assets/article.js?v=20261029static"></script>')
    output=output.replace('</head>','<script type="application/ld+json">'+json.dumps({"@context":"https://schema.org","@type":"Article","headline":data.get("titulo"),"description":data.get("descricaoSEO") or data.get("resumo"),"datePublished":data.get("dataPublicacaoISO"),"mainEntityOfPage":url,"inLanguage":"pt-BR"},ensure_ascii=False).replace("</","<\\/")+'</script></head>',1)
    if data.get("serieEditorial")=="Gestão em Pauta":
        # A publicacao falha no build se o HTML nao apresentar o rodape correto.
        if (not references or '<section id="referencias" class="article-references container narrow">' not in output):
            raise ValueError("Gestao em Pauta sem referencias estaticas: "+slug)
        if ('BOTÃO:' in output or 'LINK:' in output or 'class="component-button"' not in output):
            raise ValueError("Gestao em Pauta com CTA nao renderizado: "+slug)
        if 'id="erro-artigo"' in output:
            raise ValueError("Gestao em Pauta com quadro de artigo inexistente: "+slug)
        if output.count('class="geb-video-player"')!=1 or output.count('data-geb-component="cta"')!=1:
            raise ValueError("Gestao em Pauta com player ou CTA ausente/duplicado: "+slug)
    # Protecao CTA V1.3 para novas publicacoes: validacao tecnica, sem revisao editorial.
    # Artigos historicos e a serie Gestao em Pauta conservam seus fluxos originais.
    if str(data.get("dataPublicacaoISO") or "") >= "2026-11-14" and data.get("serieEditorial") != "Gestão em Pauta":
        official={
            "Desenvolvimento":"https://aeduardabispo.com.br/",
            "Empresarial":"https://gebempresarial.grupoeduardabispo.com.br/",
            "Educação":"https://gebeducacao.grupoeduardabispo.com.br/",
            "Saúde":"https://gebsaude.grupoeduardabispo.com.br/",
            "Tecnologia":"https://gebtecnologia.grupoeduardabispo.com.br/",
            "Inclusão":"https://gebinclusao.grupoeduardabispo.com.br/",
            "Institucional":"https://grupoeduardabispo.com.br/",
        }
        categories=data.get("categorias") or [data.get("categoria")]
        if isinstance(categories,str): categories=[categories]
        allowed={official[c] for c in [data.get("categoria")]+categories if c in official}
        if not allowed: raise ValueError("CTA: categoria sem destino canonico: "+slug)
        # Excecao precisa estar expressamente justificada nos metadados editoriais.
        exc=str(data.get("excecaoCTAJustificada") or "").strip()
        sections=re.findall(r'<section\b[^>]*\bdata-geb-component=["\x27]cta["\x27][^>]*>(.*?)</section>',content,re.I|re.S)
        if exc:
            if len(sections)>1: raise ValueError("CTA: componentes duplicados: "+slug)
        else:
            if len(sections)!=1: raise ValueError("CTA: componente ausente/duplicado: "+slug)
            section=sections[0]
            buttons=re.findall(r'<a class="component-button" href="([^"]+)"[^>]*>(.*?)</a>',section,re.I|re.S)
            if len(buttons)!=1: raise ValueError("CTA: botao ausente/duplicado: "+slug)
            href=html.unescape(buttons[0][0])
            label=html.unescape(clean(buttons[0][1]))
            if href not in allowed: raise ValueError("CTA: destino nao corresponde a editoria: "+slug)
            if not label or re.fullmatch(r'(?:Conhecer GEB(?: [A-Za-zÀ-ÿ]+)?|Saiba mais|Clique aqui|Acessar site)',label,re.I):
                raise ValueError("CTA: rotulo generico/ausente: "+slug)
            paragraphs=re.findall(r'<p\b[^>]*>(.*?)</p>',section,re.I|re.S)
            heading=re.search(r'<h[2-4][^>]*>(.*?)</h[2-4]>',section,re.I|re.S)
            with_two_paragraphs=len(paragraphs)>=2 and all(len(clean(v))>=12 for v in paragraphs[:2])
            with_heading_and_description=(heading is not None and len(clean(heading.group(1)))>=12 and
                                          len(paragraphs)>=1 and len(clean(paragraphs[0]))>=12)
            if not (with_two_paragraphs or with_heading_and_description):
                raise ValueError("CTA: titulo/texto ausente ou sem informacao: "+slug)
            if re.search(r'Acesse informa[cç][oõ]es sobre a atua[cç][aã]o correspondente|avalie o que faz sentido para sua necessidade',section,re.I):
                raise ValueError("CTA: texto antigo e generico: "+slug)
            if re.search(r'BOTÃO\s*:|LINK\s*:|\[/?CTA\]',section,re.I):
                raise ValueError("CTA: marcador editorial nao convertido: "+slug)
            if not references or '<section id="referencias" class="article-references container narrow">' not in output:
                raise ValueError("Artigo sem secao unica de fontes publicas: "+slug)
            if output.index('data-geb-component="cta"')>output.index('<section id="referencias"'):
                raise ValueError("CTA posicionado depois das fontes: "+slug)
    dest=ROOT/"artigo"/slug/"index.html"
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(output,encoding="utf-8")
    count+=1
print("Generated crawlable article HTML pages:",count)

# Snapshot integral gerado SOMENTE depois da geração válida das páginas.
# O acervo de segurança jamais usa catálogo parcial ou lista avulsa de lotes.
import hashlib
if not manifest or len({a["slug"] for a in manifest})!=len(manifest):
    raise ValueError("Manifesto integral com entradas duplicadas ou vazio")
payload=json.dumps({"total":len(manifest),"artigos":manifest},ensure_ascii=False,separators=(",",":")).replace("</","<\\/")
digest=hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]
snapshot=ROOT/"conteudo/indices/catalogo-integral.js"
snapshot.write_text("window.GEB_CATALOGO_INTEGRAL="+payload+";",encoding="utf-8")
homepage=ROOT/"index.html"
page=homepage.read_text(encoding="utf-8")
page=re.sub(r'<script src="\./conteudo/indices/catalogo-integral\.js\?v=[a-f0-9]+"></script>',"",page)
anchor='<script src="./conteudo/publicados/catalogo.js"></script>'
if page.count(anchor)!=1: raise ValueError("Ancora do catalogo nao encontrada na pagina inicial")
page=page.replace(anchor,'<script src="./conteudo/indices/catalogo-integral.js?v='+digest+'"></script>'+anchor,1)
page=re.sub(r'(src="\./assets/app\.js\?v=)[^"]+',lambda m:m.group(1)+digest,page)
homepage.write_text(page,encoding="utf-8")
print("Backup integral de contingencia:",len(manifest),"artigos, hash",digest)

