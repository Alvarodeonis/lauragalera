#!/usr/bin/env python3
"""Genera la sección de actualidad de lauragalera.es.

Cada noticia es un fichero _actualidad/<idioma>/<slug>.md con una cabecera
(title, description, date, tag, figure, figure_label, source...) y el cuerpo en HTML.

Uso:  python3 _actualidad/build.py      (desde la raíz del repositorio)

Hace cuatro cosas:
  1. Crea la página de cada noticia y el índice de la sección en cada idioma.
  2. Crea la imagen de portada (1200x630) de las noticias que no la tengan,
     salvo que la noticia traiga su propia foto (campo image).
  3. Añade el enlace a la sección en el menú y el pie de todas las páginas.
  4. Actualiza el sitemap.

Jekyll (GitHub Pages) ignora las carpetas que empiezan por "_", así que esta
carpeta no se publica.
"""
import html
import json
import os
import re
import subprocess
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "_actualidad")
SITE = "https://lauragalera.es"
CSS_VERSION = "16"

LANGS = {
    "es": dict(prefix="", section="actualidad", name="Actualidad", home="Inicio", locale="es_ES",
               template="headhunter-industria", scope="España",
               h1="Actualidad del <em>sector</em>",
               title="Actualidad del sector energético e industrial en España | Laura Galera",
               desc="Noticias y análisis del sector energético, las renovables y la industria en España, y lo que significan para la contratación de directivos e ingenieros.",
               intro="Las noticias más relevantes de la energía, las renovables y la industria en España, con una lectura de lo que significan para las empresas y para el talento del sector.",
               photo="Foto", sources="Fuentes", published="Publicado el", read="Leer", back="Volver a Actualidad",
               more="Más actualidad", months=["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"],
               datefmt="{d} de {m} de {y}",
               home_h2="Lo último del <em>sector</em>", all="Ver toda la actualidad",
               toc="En este artículo", faqh="Preguntas frecuentes", minread="min de lectura", updatedl="Actualizado el",
               search_ph="Buscar noticias…", all_tags="Todas", empty="No hay noticias con ese filtro.", search_l="Buscar"),
    "en": dict(prefix="/en", section="news", name="News", home="Home", locale="en_GB",
               template="en/industrial-headhunter", scope="World",
               h1="Energy and industry <em>news</em>",
               title="Energy and Industry News from Around the World | Laura Galera",
               desc="News and analysis on energy, renewables and industry worldwide, and what they mean for hiring executives and engineers.",
               intro="The most relevant energy, renewables and industry news from around the world, with a view on what it means for companies and for talent in the sector.",
               photo="Photo", sources="Sources", published="Published", read="Read", back="Back to News",
               more="More news", months=["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
               datefmt="{d} {m} {y}",
               home_h2="Latest from the <em>sector</em>", all="See all news",
               toc="In this article", faqh="Frequently asked questions", minread="min read", updatedl="Updated",
               search_ph="Search news…", all_tags="All", empty="No news match this filter.", search_l="Search"),
    "pt": dict(prefix="/pt", section="atualidade", name="Atualidade", home="Início", locale="pt_PT",
               template="pt/headhunter-industria", scope="Portugal",
               h1="Atualidade do <em>setor</em>",
               title="Atualidade do Setor Energético e Industrial em Portugal | Laura Galera",
               desc="Notícias e análise do setor energético, das renováveis e da indústria em Portugal, e o que significam para a contratação de diretores e engenheiros.",
               intro="As notícias mais relevantes da energia, das renováveis e da indústria em Portugal, com uma leitura do que significam para as empresas e para o talento do setor.",
               photo="Foto", sources="Fontes", published="Publicado a", read="Ler", back="Voltar à Atualidade",
               more="Mais atualidade", months=["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"],
               datefmt="{d} de {m} de {y}",
               home_h2="O mais recente do <em>setor</em>", all="Ver toda a atualidade",
               toc="Neste artigo", faqh="Perguntas frequentes", minread="min de leitura", updatedl="Atualizado a",
               search_ph="Pesquisar notícias…", all_tags="Todas", empty="Não há notícias com este filtro.", search_l="Pesquisar"),
    "fr": dict(prefix="/fr", section="actualites", name="Actualités", home="Accueil", locale="fr_FR",
               template="fr/chasseur-de-tetes-industrie", scope="France",
               h1="Actualités du <em>secteur</em>",
               title="Actualités de l'Énergie et de l'Industrie en France | Laura Galera",
               desc="Actualités et analyses du secteur de l'énergie, des renouvelables et de l'industrie en France, et ce qu'elles signifient pour le recrutement de dirigeants et d'ingénieurs.",
               intro="Les actualités les plus importantes de l'énergie, des renouvelables et de l'industrie en France, avec une lecture de ce qu'elles signifient pour les entreprises et les talents du secteur.",
               photo="Photo", sources="Sources", published="Publié le", read="Lire", back="Retour aux actualités",
               more="Plus d'actualités", months=["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
               datefmt="{d} {m} {y}",
               home_h2="Les dernières nouvelles <em>du secteur</em>", all="Voir toutes les actualités",
               toc="Dans cet article", faqh="Questions fréquentes", minread="min de lecture", updatedl="Mis à jour le",
               search_ph="Rechercher une actualité…", all_tags="Toutes", empty="Aucune actualité ne correspond.", search_l="Rechercher"),
    "de": dict(prefix="/de", section="aktuelles", name="Aktuelles", home="Startseite", locale="de_DE",
               template="de/headhunter-industrie", scope="Deutschland",
               h1="Aktuelles aus der <em>Branche</em>",
               title="Aktuelles aus Energie und Industrie in Deutschland | Laura Galera",
               desc="Nachrichten und Analysen zu Energie, erneuerbaren Energien und Industrie in Deutschland und was sie für die Besetzung von Führungs- und Fachkräften bedeuten.",
               intro="Die wichtigsten Nachrichten aus Energie, erneuerbaren Energien und Industrie in Deutschland, mit einer Einordnung, was sie für Unternehmen und Talente der Branche bedeuten.",
               photo="Foto", sources="Quellen", published="Veröffentlicht am", read="Lesen", back="Zurück zu Aktuelles",
               more="Weitere Nachrichten", months=["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"],
               datefmt="{d}. {m} {y}",
               home_h2="Neues aus der <em>Branche</em>", all="Alle Nachrichten ansehen",
               toc="In diesem Artikel", faqh="Häufige Fragen", minread="Min. Lesezeit", updatedl="Aktualisiert am",
               search_ph="Nachrichten durchsuchen…", all_tags="Alle", empty="Keine Nachrichten gefunden.", search_l="Suchen"),
    "it": dict(prefix="/it", section="attualita", name="Attualità", home="Home", locale="it_IT",
               template="it/headhunter-industria", scope="Italia",
               h1="Attualità del <em>settore</em>",
               title="Attualità del Settore Energetico e Industriale in Italia | Laura Galera",
               desc="Notizie e analisi su energia, rinnovabili e industria in Italia, e cosa significano per la selezione di dirigenti e ingegneri.",
               intro="Le notizie più rilevanti su energia, rinnovabili e industria in Italia, con una lettura di cosa significano per le aziende e per i talenti del settore.",
               photo="Foto", sources="Fonti", published="Pubblicato il", read="Leggi", back="Torna all'Attualità",
               more="Altre notizie", months=["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"],
               datefmt="{d} {m} {y}",
               home_h2="Le ultime dal <em>settore</em>", all="Vedi tutta l'attualità",
               toc="In questo articolo", faqh="Domande frequenti", minread="min di lettura", updatedl="Aggiornato il",
               search_ph="Cerca notizie…", all_tags="Tutte", empty="Nessuna notizia trovata.", search_l="Cerca"),
}
LANG_NAMES = {"es": "Español", "en": "English", "pt": "Português", "fr": "Français", "de": "Deutsch", "it": "Italiano"}
AUTHOR = {"@type": "Person", "@id": SITE + "/#laura", "name": "Laura Galera San Miguel", "url": SITE + "/"}


def section_path(lang):
    c = LANGS[lang]
    return f"{c['prefix']}/{c['section']}/"


def fmt_date(lang, iso):
    y, m, d = (int(x) for x in iso.split("-"))
    c = LANGS[lang]
    return c["datefmt"].format(d=d, m=c["months"][m - 1], y=y)


def esc(s):
    return html.escape(s, quote=True)


def parse(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    if not m:
        sys.exit(f"Sin cabecera: {path}")
    meta, body = {"sources": [], "faq": []}, m.group(2).strip()
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip()
        if len(v) > 1 and v[0] == v[-1] == '"':
            v = v[1:-1]
        if k == "source":
            t, u = v.rsplit("|", 1)
            meta["sources"].append((t.strip(), u.strip()))
        elif k == "faq":
            q, a = v.split("|", 1)
            meta["faq"].append((q.strip(), a.strip()))
        else:
            meta[k] = v
    for k in ("title", "description", "date", "tag", "figure", "figure_label"):
        if k not in meta:
            sys.exit(f"Falta '{k}' en {path}")
    meta["body"] = body
    meta["slug"] = os.path.splitext(os.path.basename(path))[0]
    return meta


def load():
    arts = {}
    for lang in LANGS:
        d = os.path.join(SRC, lang)
        items = [parse(os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.endswith(".md")] if os.path.isdir(d) else []
        for a in items:
            a["lang"] = lang
            a["url"] = section_path(lang) + a["slug"] + "/"
            a["image"] = a.get("image") or f"{section_path(lang)}{a['slug']}/portada.jpg"
            a["generated_cover"] = "image_credit" not in a
        items.sort(key=lambda a: (a["date"], a.get("order", "0")), reverse=True)
        arts[lang] = items
    return arts


# ---------- piezas sacadas de las páginas existentes de cada idioma ----------
def template_parts(lang):
    t = open(os.path.join(ROOT, LANGS[lang]["template"], "index.html"), encoding="utf-8").read()
    nav = re.search(r"<nav id=\"nav\">.*?</nav>", t, re.S).group(0)
    nav = nav.replace(' aria-current="page"', "")
    # selector de idioma: cada idioma apunta a su propia sección
    lm = "".join(
        f'<li><a href="{section_path(l)}" hreflang="{l}" lang="{l}"{" aria-current=\"page\"" if l == lang else ""}>{LANG_NAMES[l]}</a></li>'
        for l in LANGS)
    nav = re.sub(r'<ul class="lang-menu">.*?</ul>', f'<ul class="lang-menu">{lm}</ul>', nav, flags=re.S)
    btn_lang = lang.upper()
    nav = re.sub(r'(<button class="lang-btn".*?<span>)[A-Z]{2}(</span>)', rf"\g<1>{btn_lang}\2", nav, flags=re.S)
    contact = re.search(r"<!-- ============ CONTACTO ============ -->.*?</section>", t, re.S).group(0)
    footer = re.search(r"<footer>.*</html>", t, re.S).group(0).replace(' aria-current="page"', "")
    return nav, contact, footer


def head(lang, title, desc, canonical, og_type, image, alternates=None, schema=None):
    c = LANGS[lang]
    alt = ""
    if alternates:
        alt = "".join(f'<link rel="alternate" hreflang="{l}" href="{SITE}{u}">\n' for l, u in alternates)
    img_abs = image if image.startswith("http") else SITE + image
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}{canonical}">
{alt}<link rel="alternate" type="application/rss+xml" title="{esc(c['name'])} · Laura Galera" href="{SITE}{section_path(lang)}feed.xml">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="{og_type}">
<meta property="og:url" content="{SITE}{canonical}">
<meta property="og:image" content="{img_abs}">
<meta property="og:locale" content="{c['locale']}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0b1a2b">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<script type="application/ld+json">
{json.dumps(schema, ensure_ascii=False, indent=2)}
</script>
<link rel="stylesheet" href="/estilos.css?v={CSS_VERSION}">
</head>
<body>
"""


def search_text(a):
    """Texto en el que busca el buscador de la sección: título, resumen, tema,
    preguntas frecuentes y las palabras del artículo (sin repetir)."""
    head = " ".join([a["title"], a["description"], a["tag"]] + [q for q, _ in a["faq"]]).lower()
    plain = html.unescape(re.sub(r"<[^>]+>", " ", a["body"])).lower()
    seen, words = set(head.split()), []
    for w in re.findall(r"[\w][\w\-]*[\w]|\w", plain):
        if len(w) > 2 and w not in seen:
            seen.add(w); words.append(w)
    return head + " " + " ".join(words)


def card(a, lang, heading="h2"):
    c = LANGS[lang]
    return f"""      <a class="news-card reveal" href="{a['url']}" data-tag="{esc(a['tag'])}" data-text="{esc(search_text(a))}">
        <img src="{a['image']}" alt="{esc(a.get('image_alt') or a['title'])}" width="1200" height="630" loading="lazy">
        <div class="news-card-body">
          <span class="k">{esc(a['tag'])} · <time datetime="{a['date']}">{fmt_date(lang, a['date'])}</time></span>
          <{heading}>{esc(a['title'])}</{heading}>
          <p>{esc(a['description'])}</p>
          <span class="go">{c['read']} →</span>
        </div>
      </a>
"""


def build_article(a, others, parts):
    lang, c = a["lang"], LANGS[a["lang"]]
    nav, contact, footer = parts
    home = c["prefix"] + "/"
    schema = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": c["home"], "item": SITE + home},
            {"@type": "ListItem", "position": 2, "name": c["name"], "item": SITE + section_path(lang)},
            {"@type": "ListItem", "position": 3, "name": a["title"], "item": SITE + a["url"]}]},
        {"@type": "NewsArticle", "headline": a["title"], "description": a["description"],
         "inLanguage": lang, "datePublished": a["date"], "dateModified": a.get("updated", a["date"]),
         "image": [SITE + a["image"]], "mainEntityOfPage": SITE + a["url"],
         "articleSection": a["tag"], "author": AUTHOR, "publisher": AUTHOR,
         "citation": [u for _, u in a["sources"]]}]}
    body, toc = add_ids(a["body"])
    words = len(re.sub("<[^>]+>", " ", body).split())
    minutes = max(1, round(words / 220))
    toc_html = ""
    if len(toc) >= 3:
        toc_html = f'<nav class="news-toc" aria-label="{c["toc"]}"><b>{c["toc"]}</b><ol>' + "".join(
            f'<li><a href="#{i}">{t}</a></li>' for i, t in toc) + "</ol></nav>"
    faq_html = ""
    if a["faq"]:
        faq_html = f'<section class="news-faq" id="preguntas-frecuentes"><h2>{c["faqh"]}</h2><div class="faq">' + "".join(
            f"<details><summary>{esc(q)}</summary><p>{esc(ans)}</p></details>" for q, ans in a["faq"]) + "</div></section>"
        schema["@graph"].append({"@type": "FAQPage", "inLanguage": lang, "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in a["faq"]]})
    schema["@graph"][1]["wordCount"] = words
    upd = ""
    if a.get("updated") and a["updated"] != a["date"]:
        upd = f' · {c["updatedl"]} <time datetime="{a["updated"]}">{fmt_date(lang, a["updated"])}</time>'
    src = "".join(f'<li><a href="{esc(u)}" target="_blank" rel="noopener">{esc(t)}</a></li>' for t, u in a["sources"])
    credit = ""
    if a.get("image_credit"):
        # image_credit: "Diego Delso" ; image_source: página del archivo ; image_license: "CC BY-SA 4.0 | URL"
        who = esc(a["image_credit"])
        if a.get("image_source"):
            who = f'<a href="{esc(a["image_source"])}" target="_blank" rel="noopener">{who}</a>'
        lic = ""
        if a.get("image_license"):
            ln, _, lu = a["image_license"].partition("|")
            lic = f' · <a href="{esc(lu.strip())}" target="_blank" rel="noopener license">{esc(ln.strip())}</a>' if lu.strip() else f" · {esc(ln.strip())}"
        credit = f'<figcaption>{c["photo"]}: {who}{lic}</figcaption>'
    more = ""
    if others:
        more = f"""
<section class="approach news-more">
  <div class="wrap">
    <div class="reveal"><span class="label">{c['name']}</span><h2>{c['more']}</h2></div>
    <div class="news-grid">
{''.join(card(o, lang, 'h3') for o in others[:3])}    </div>
  </div>
</section>
"""
    out = head(lang, a.get("seo_title") or f"{a['title']} | Laura Galera", a["description"], a["url"], "article", a["image"], schema=schema)
    out += nav + f"""

<article class="news-article">
  <header class="wrap news-head">
    <div class="crumbs" role="navigation" aria-label="Breadcrumb"><a href="{home}">{c['home']}</a><span>/</span><a href="{section_path(lang)}">{c['name']}</a></div>
    <span class="label">{esc(a['tag'])}</span>
    <h1>{esc(a['title'])}</h1>
    <p class="news-meta">{c['published']} <time datetime="{a['date']}">{fmt_date(lang, a['date'])}</time>{upd} · {minutes} {c['minread']}</p>
  </header>
  <figure class="wrap news-cover"><img src="{a['image']}" alt="{esc(a.get('image_alt') or a['figure'] + ' ' + a['figure_label'])}" width="1200" height="630" fetchpriority="high">{credit}</figure>
  <div class="wrap news-body">
{toc_html}
{body}
{faq_html}
    <aside class="news-sources">
      <h2>{c['sources']}</h2>
      <ul>{src}</ul>
    </aside>
    <p class="news-back"><a href="{section_path(lang)}">← {c['back']}</a></p>
  </div>
</article>
{more}
{contact}

{footer}
"""
    write(a["url"] + "index.html", out)


def slugify(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", re.sub("<[^>]+>", "", t)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60]


def add_ids(body):
    toc = []
    def rep(m):
        attrs, text = m.group(1), m.group(2)
        if "id=" in attrs:
            i = re.search(r'id="([^"]+)"', attrs).group(1)
        else:
            i = slugify(text)
            attrs = f' id="{i}"' + attrs
        toc.append((i, re.sub("<[^>]+>", "", text)))
        return f"<h2{attrs}>{text}</h2>"
    return re.sub(r"<h2([^>]*)>(.*?)</h2>", rep, body), toc


def filters(lang, items):
    c = LANGS[lang]
    tags = []
    for a in items:
        if a["tag"] not in tags:
            tags.append(a["tag"])
    chips = f'<button type="button" class="chip on" data-tag="">{c["all_tags"]}</button>' + "".join(
        f'<button type="button" class="chip" data-tag="{esc(t)}">{esc(t)}</button>' for t in tags)
    return f"""<div class="news-filters">
      <label class="news-search"><span class="sr">{c['search_l']}</span><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input type="search" id="news-q" placeholder="{c['search_ph']}" autocomplete="off"></label>
      <div class="chips" role="group">{chips}</div>
    </div>
    <script>
    document.addEventListener("DOMContentLoaded", function () {{
      var q = document.getElementById("news-q"), chips = document.querySelectorAll(".news-filters .chip"),
          cards = document.querySelectorAll("#news-grid .news-card"), empty = document.getElementById("news-empty"), tag = "";
      function norm(s) {{ return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }}
      function run() {{
        var t = norm(q.value).split(/\s+/).filter(Boolean), n = 0;
        cards.forEach(function (c) {{
          var txt = norm(c.dataset.text);
          var ok = (!tag || c.dataset.tag === tag) && t.every(function (w) {{ return txt.indexOf(w) > -1; }});
          c.hidden = !ok; if (ok) {{ n++; c.classList.add("in"); }}
        }});
        empty.hidden = n > 0;
      }}
      q.addEventListener("input", run);
      chips.forEach(function (b) {{ b.addEventListener("click", function () {{
        tag = b.dataset.tag; chips.forEach(function (x) {{ x.classList.toggle("on", x === b); }}); run();
      }}); }});
    }});
    </script>"""


def build_index(lang, items, parts):
    c = LANGS[lang]
    nav, contact, footer = parts
    home = c["prefix"] + "/"
    alternates = [(l, section_path(l)) for l in LANGS] + [("x-default", section_path("es"))]
    schema = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": c["home"], "item": SITE + home},
            {"@type": "ListItem", "position": 2, "name": c["name"], "item": SITE + section_path(lang)}]},
        {"@type": "CollectionPage", "name": re.sub("<[^>]+>", "", c["h1"]), "description": c["desc"],
         "inLanguage": lang, "url": SITE + section_path(lang),
         "mainEntity": {"@type": "ItemList", "itemListElement": [
             {"@type": "ListItem", "position": i + 1, "url": SITE + a["url"], "name": a["title"]} for i, a in enumerate(items)]}}]}
    image = items[0]["image"] if items else "/foto.jpg"
    out = head(lang, c["title"], c["desc"], section_path(lang), "website", image, alternates, schema)
    out += nav + f"""

<header class="hero news-hero">
  <div class="wrap">
    <div class="crumbs" role="navigation" aria-label="Breadcrumb"><a href="{home}">{c['home']}</a><span>/</span>{c['name']}</div>
    <span class="label">{c['name']} · {c['scope']}</span>
    <h1>{c['h1']}</h1>
    <p class="lead">{c['intro']}</p>
  </div>
</header>

<section class="news-list">
  <div class="wrap">
    {filters(lang, items)}
    <div class="news-grid" id="news-grid">
{''.join(card(a, lang) for a in items)}    </div>
    <p class="news-empty" id="news-empty" hidden>{c['empty']}</p>
  </div>
</section>

{contact}

{footer}
"""
    write(section_path(lang) + "index.html", out)
    # RSS
    rss_items = "".join(f"""  <item>
    <title>{esc(a['title'])}</title>
    <link>{SITE}{a['url']}</link>
    <guid>{SITE}{a['url']}</guid>
    <pubDate>{rfc822(a['date'])}</pubDate>
    <description>{esc(a['description'])}</description>
  </item>
""" for a in items)
    write(section_path(lang) + "feed.xml", f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>{esc(c['name'])} · Laura Galera San Miguel</title>
  <link>{SITE}{section_path(lang)}</link>
  <description>{esc(c['desc'])}</description>
  <language>{lang}</language>
{rss_items}</channel>
</rss>
""")


def rfc822(iso):
    d = date.fromisoformat(iso)
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{days[d.weekday()]}, {d.day:02d} {months[d.month - 1]} {d.year} 08:00:00 +0000"


def write(rel, content):
    p = os.path.join(ROOT, rel.lstrip("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)


# ---------- enlace en el menú y el pie de todas las páginas ----------
def link_everywhere():
    for dirpath, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith((".", "_"))]
        if "index.html" not in files:
            continue
        p = os.path.join(dirpath, "index.html")
        rel = "/" + os.path.relpath(dirpath, ROOT).replace(os.sep, "/") + "/"
        rel = "/" if rel == "/./" else rel
        lang = next((l for l in LANGS if l != "es" and rel.startswith(f"/{l}/")), "es")
        c = LANGS[lang]
        s = open(p, encoding="utf-8").read()
        sp = section_path(lang)
        cur = ' aria-current="page"' if rel.startswith(sp) else ""
        item = f'<li><a href="{sp}"{cur}>{c["name"]}</a></li><!--actualidad-->'
        s2 = re.sub(r'<li><a href="[^"]*"(?: aria-current="page")?>[^<]*</a></li><!--actualidad-->', "", s)
        s2 = re.sub(r'(<li><a href="[^"]*#eventos">[^<]*</a></li>)', lambda m: m.group(1) + "\n      " + item, s2, count=1)
        s2 = s2.replace("\n      \n", "\n")
        flink = f'<a href="{sp}">{c["name"]}</a><!--actualidad-f-->'
        s2 = re.sub(r'<a href="[^"]*">[^<]*</a><!--actualidad-f-->', "", s2)
        s2 = s2.replace('<span class="footer-links">', '<span class="footer-links">' + flink, 1)
        s2 = re.sub(r'estilos\.css\?v=\d+', f'estilos.css?v={CSS_VERSION}', s2)
        if s2 != s:
            open(p, "w", encoding="utf-8").write(s2)


# ---------- sitemap ----------
def sitemap(arts):
    p = os.path.join(ROOT, "sitemap.xml")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"\n  <!-- actualidad -->.*?<!-- /actualidad -->", "", s, flags=re.S)
    block = ["  <!-- actualidad -->"]
    alts = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{section_path(l)}"/>' for l in LANGS)
    alts += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{section_path("es")}"/>'
    for lang in LANGS:
        last = arts[lang][0]["date"] if arts[lang] else date.today().isoformat()
        block.append(f"  <url>\n    <loc>{SITE}{section_path(lang)}</loc>\n    <lastmod>{last}</lastmod>{alts}\n  </url>")
        for a in arts[lang]:
            block.append(f"  <url>\n    <loc>{SITE}{a['url']}</loc>\n    <lastmod>{a.get('updated', a['date'])}</lastmod>\n  </url>")
    block.append("  <!-- /actualidad -->")
    s = s.replace("</urlset>", "\n".join(block) + "\n</urlset>")
    open(p, "w", encoding="utf-8").write(s)


# ---------- portadas ----------
def covers(arts):
    todo = []
    for lang, items in arts.items():
        for a in items:
            if not a["generated_cover"]:
                continue
            out = os.path.join(ROOT, a["image"].lstrip("/"))
            if os.path.exists(out):
                continue
            todo.append({"out": out, "tag": a["tag"], "figure": a["figure"], "label": a["figure_label"],
                         "title": a["title"], "scope": LANGS[lang]["scope"], "section": LANGS[lang]["name"]})
    if todo:
        subprocess.run(["node", os.path.join(SRC, "portada.js")], input=json.dumps(todo), text=True, check=True)


# ---------- bloque de noticias en la portada de cada idioma ----------
def home_block(lang, items):
    c = LANGS[lang]
    p = os.path.join(ROOT, c["prefix"].lstrip("/"), "index.html")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"\n<!-- ============ ACTUALIDAD ============ -->.*?<!-- /actualidad-home -->\n", "", s, flags=re.S)
    if items:
        cards = "".join(card(a, lang, "h3") for a in items[:3])
        block = f"""
<!-- ============ ACTUALIDAD ============ -->
<section id="actualidad" class="home-news">
  <div class="wrap">
    <div class="home-news-head reveal">
      <div><span class="label">{c['name']} · {c['scope']}</span><h2>{c['home_h2']}</h2></div>
      <a class="btn btn-gold" href="{section_path(lang)}">{c['all']} <svg width="18" height="12" viewBox="0 0 18 12" fill="none" aria-hidden="true"><path d="M0 6h16M11 1l5 5-5 5" stroke="currentColor" stroke-width="1.6"/></svg></a>
    </div>
    <div class="news-grid">
{cards}    </div>
  </div>
</section>
<!-- /actualidad-home -->
"""
        # Justo debajo de la cabecera (foto y botones), antes de las cifras
        s = s.replace("\n<!-- ============ CIFRAS ============ -->", block + "\n<!-- ============ CIFRAS ============ -->", 1)
    open(p, "w", encoding="utf-8").write(s)


def main():
    arts = load()
    for lang in LANGS:
        parts = template_parts(lang)
        for a in arts[lang]:
            build_article(a, [o for o in arts[lang] if o is not a], parts)
        build_index(lang, arts[lang], parts)
    covers(arts)
    for lang in LANGS:
        home_block(lang, arts[lang])
    link_everywhere()
    sitemap(arts)
    print("OK:", {l: len(v) for l, v in arts.items()})


if __name__ == "__main__":
    main()
