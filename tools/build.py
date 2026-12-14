#!/usr/bin/env python3
"""
Builds the static inner pages of the main site.

  tools/layout/header.html   shared header (youth strip + nav)
  tools/layout/footer.html   shared footer + cookie banner
  tools/pages/<slug>.html    page content, starting with a front-matter comment:

      <!--
      title: אודות
      description: one sentence for search results / sharing
      section: about        (highlights the matching nav item)
      -->
      <main id="main"> ... </main>

Output: site/<slug>.html. English pages: tools/pages-en/<slug>.html -> site/en/<slug>.html,
with tools/layout/header-en.html + footer-en.html (index.html there is the English home). It also refreshes the header/footer inside site/index.html
(between the @header / @footer markers) and adds a content hash to CSS/JS links so
browsers always load the latest files.

Run:  python3 tools/build.py
"""
import hashlib, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / 'site'
LAYOUT = ROOT / 'tools' / 'layout'
PAGES = ROOT / 'tools' / 'pages'
PAGES_EN = ROOT / 'tools' / 'pages-en'


def asset_hash():
    h = hashlib.sha1()
    for f in sorted((SITE / 'css').glob('*.css')) + sorted((SITE / 'js').glob('*.js')):
        h.update(f.read_bytes())
    return h.hexdigest()[:8]


def front_matter(text, name):
    m = re.match(r'\s*<!--(.*?)-->\s*', text, re.S)
    if not m:
        sys.exit(f'{name}: missing front-matter comment')
    meta = {}
    for line in m.group(1).strip().splitlines():
        if ':' in line:
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip()
    for key in ('title', 'description'):
        if key not in meta:
            sys.exit(f'{name}: front matter needs "{key}"')
    return meta, text[m.end():]


def mark_current(header, slug, section):
    # highlight the nav section, and mark the exact link as the current page
    if section:
        header = header.replace(f'data-section="{section}"', f'data-section="{section}" data-current', 1)
    return header.replace(f'<a href="{slug}.html">', f'<a href="{slug}.html" aria-current="page">')


def head(meta, v, lang='he', slug='', home=False):
    he = lang == 'he'
    brand = 'עמית לדרך' if he else 'Amit LaDerech'
    title = meta['title'] if meta['title'].startswith(brand) or meta['title'].endswith(brand) else f"{meta['title']} | {brand}"
    up = '' if he else '../'                      # English pages live in site/en/
    page = '' if slug == 'index' else f'{slug}.html'
    alt_he, alt_en = (page or './', f'en/{page}') if he else (f'../{page}', page or './')
    pages_css = '' if home else f'<link rel="stylesheet" href="{up}css/pages.css?v={v}">\n'
    body = '' if home else ' class="inner"'
    return f'''<!doctype html>
<html lang="{lang}" dir="{'rtl' if he else 'ltr'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><!-- preview build: remove at launch -->
<title>{title}</title>
<meta name="description" content="{meta['description']}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{meta['description']}">
<meta property="og:locale" content="{'he_IL' if he else 'en_US'}">
<link rel="alternate" hreflang="he" href="{alt_he}">
<link rel="alternate" hreflang="en" href="{alt_en}">
<link rel="icon" href="{up}assets/brand/symbol/compass-mark.svg" type="image/svg+xml">
<link rel="preload" href="{up}assets/fonts/Heebo-Variable.ttf" as="font" type="font/ttf" crossorigin>
<link rel="stylesheet" href="{up}css/tokens.css?v={v}">
<link rel="stylesheet" href="{up}css/base.css?v={v}">
<link rel="stylesheet" href="{up}css/main.css?v={v}">
{pages_css}<script>document.documentElement.classList.add('js');</script>
<script src="{up}js/cookies.js?v={v}" defer></script>
<script src="{up}js/route-draw.js?v={v}" defer></script>
<script src="{up}js/main.js?v={v}" defer></script>
<script src="{up}js/stories.js?v={v}" defer></script>
</head>
<body{body}>
'''


NEWTAB = {'he': ' (נפתח בלשונית חדשה)', 'en': ' (opens in a new tab)'}


def announce_new_tabs(html, lang='he'):
    """Links that open a new tab say so to screen readers (WCAG 3.2.5). Idempotent."""
    note = NEWTAB[lang]

    def fix(m):
        attrs, inner = m.group(1), m.group(2)
        if 'נפתח' in inner or 'new tab' in inner or 'new window' in inner or note.strip() in attrs:
            return m.group(0)
        if 'aria-label="' in attrs:
            attrs = re.sub(r'aria-label="([^"]*)"', lambda a: f'aria-label="{a.group(1)}{note}"', attrs, count=1)
            return f'<a{attrs}>{inner}</a>'
        return f'<a{attrs}>{inner}<span class="sr-only">{note}</span></a>'

    return re.sub(r'<a(\s[^>]*target="_blank"[^>]*)>(.*?)</a>', fix, html, flags=re.S)


def main():
    v = asset_hash()
    header = (LAYOUT / 'header.html').read_text()
    footer = (LAYOUT / 'footer.html').read_text()
    built = []
    for page in sorted(PAGES.glob('*.html')):
        slug = page.stem
        meta, body = front_matter(page.read_text(), page.name)
        hdr = mark_current(header, slug, meta.get('section')).replace('@LANG@', f'en/{slug}.html' if (PAGES_EN / page.name).exists() else 'en/')
        html = head(meta, v, 'he', slug) + hdr + '\n' + body.strip() + '\n\n' + footer + '</body>\n</html>\n'
        (SITE / f'{slug}.html').write_text(announce_new_tabs(html))
        built.append(slug)

    # home page: refresh shared header/footer and asset versions
    index = SITE / 'index.html'
    s = index.read_text()
    s = re.sub(r'<!-- @header -->.*?<!-- /@header -->', lambda m: '<!-- @header -->\n' + header.replace('@LANG@', 'en/') + '<!-- /@header -->', s, flags=re.S)
    s = re.sub(r'<!-- @footer -->.*?<!-- /@footer -->', lambda m: '<!-- @footer -->\n' + footer + '<!-- /@footer -->', s, flags=re.S)
    s = re.sub(r'((?:css|js)/[\w-]+\.(?:css|js))(\?v=[\w]+)?"', lambda m: f'{m.group(1)}?v={v}"', s)
    index.write_text(announce_new_tabs(s))

    # youth mini-site: asset versions only
    young = SITE / 'young' / 'index.html'
    y = young.read_text()
    y = re.sub(r'(\.\./(?:css|js)/[\w-]+\.(?:css|js))(\?v=[\w]+)?"', lambda m: f'{m.group(1)}?v={v}"', y)
    young.write_text(announce_new_tabs(y))

    # English site: tools/pages-en/<slug>.html -> site/en/<slug>.html (index.html is the home page)
    built_en = []
    if PAGES_EN.exists():
        header_en = (LAYOUT / 'header-en.html').read_text()
        footer_en = (LAYOUT / 'footer-en.html').read_text()
        (SITE / 'en').mkdir(exist_ok=True)
        for page in sorted(PAGES_EN.glob('*.html')):
            slug = page.stem
            meta, body = front_matter(page.read_text(), 'en/' + page.name)
            home = slug == 'index'
            he_page = '' if home else f'{slug}.html'
            hdr = mark_current(header_en, slug, meta.get('section')).replace('@LANG@', f'../{he_page}')
            html = head(meta, v, 'en', slug, home) + hdr + '\n' + body.strip() + '\n\n' + footer_en + '</body>\n</html>\n'
            (SITE / 'en' / f'{slug}.html').write_text(announce_new_tabs(html, 'en'))
            built_en.append(slug)

    print(f'built {len(built)} pages (assets v={v}): ' + ', '.join(built))
    if built_en:
        print(f'built {len(built_en)} English pages: ' + ', '.join(built_en))


if __name__ == '__main__':
    main()
