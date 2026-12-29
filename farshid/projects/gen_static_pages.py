#!/usr/bin/env python3
"""Write the site's machine-readable indexes from the markdown sources.

Every page on pirahansiah.com is ONE file: a markdown file in farshid/content/.
The browser app (farshid/app.js + md.js) renders it client-side, and the same .md
file is what a crawler, an answer engine or a language model reads. There is no
build step and no generated HTML twin to keep in sync (the per-page HTML pages
were removed on the owner's request in Sep 2026 — see farshid/README.md).

The HTML rendering of each page (farshid/content/<slug>/index.html) is written by
farshid/projects/gen_page_html.py, which runs after this script and uses html_url()
below for the canonical URLs both files advertise.

What this script writes, all at the repository root:
  llms.txt        the LLM index: one line per page, grouped by section
  llms-full.txt   the same list plus the full text of every page in one file
  sitemap.xml     the same page list, for search engines
  farshid/permalinks.js   every page's front-matter permalink -> its app route,
                          which is what root 404.html resolves permanent links with

Run after adding or editing content:  python3 farshid/projects/gen_static_pages.py
"""
import os, re, sys, json, html, subprocess, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))          # .../myWebsite/farshid
SITE = os.path.abspath(os.path.join(ROOT, '..'))          # .../myWebsite
CONTENT = os.path.join(ROOT, 'content')
PAGE_DIRS = ['content']   # every page source lives in one flat markdown folder


def page_route(rel):
    """'content/wiki.md' -> 'wiki' (what the app appends to #content/)."""
    r = rel[:-3]
    return r[len('content/'):] if r.startswith('content/') else r


def page_files():
    """(rel path from the site root, absolute path), stable order."""
    for d in PAGE_DIRS:
        full = os.path.join(ROOT, d)
        if not os.path.isdir(full):
            continue
        for f in sorted(os.listdir(full)):
            if f.endswith('.md'):
                yield d + '/' + f, os.path.join(full, f)
PROJECTS = os.path.join(ROOT, 'projects')
ORIGIN = 'https://pirahansiah.com'
SPA = ORIGIN + '/farshid/content/index.html'              # the interactive app entry
LLMS_SECTIONS = ['Site', 'Publications', 'Notes & Guides', 'Courses', 'Mentoring & Coaching', 'Talks & Presentations', 'Projects']

# Hand-written pages that are not markdown (small apps, not content pages).
STANDALONE = [('/farshid/content/index.html', 'daily', '1.0'),
              ('/farshid/content/swarm.html', 'monthly', '0.5'),
              ('/farshid/content/game.html', 'monthly', '0.6'),
              ('/farshid/content/solana-games.html', 'monthly', '0.6')]


def split_front_matter(body):
    """Jekyll/Google-Sites exports start with a YAML block; it is metadata, not content."""
    m = re.match(r'\s*---\s*\n(.*?)\n---\s*\n?', body, re.S)
    if not m:
        return {}, body
    meta = {}
    for line in m.group(1).split('\n'):
        mm = re.match(r'^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$', line)
        if mm:
            meta[mm.group(1).lower()] = mm.group(2).strip().strip('"\'')
    return meta, body[m.end():]


def title_of(slug, body, meta=None):
    if meta and meta.get('title'):
        return ' '.join(meta['title'].split())
    m = re.search(r'^#\s+(.+)$', body, re.M)
    if not m:
        m = re.search(r'<h1[^>]*>(.*?)</h1>', body, re.S)
    if m:
        t = re.sub(r'<[^>]+>', '', m.group(1))
        t = re.sub(r'[*_`]', '', t)
        t = re.sub(r'[\U0001F000-\U0001FAFF\u2190-\u21FF\u2600-\u27BF\uFE0F]', ' ', t)  # body may keep emoji, metadata must not
        return ' '.join(html.unescape(t).split())
    return ' '.join(w.capitalize() for w in slug.replace('-', ' ').split())


def first_paragraph(body, meta=None):
    """Plain-text summary from the first real paragraph (HTML or markdown)."""
    if meta and meta.get('description'):
        return ' '.join(meta['description'].split())
    for block in re.split(r'\n\s*\n', body):
        b = block.strip()
        if not b or b.startswith(('#', '<style', '<script', '<div', '<nav', '<table', '- ', '* ', '|', '>')):
            continue
        if b.startswith('<'):
            m = re.search(r'<p[^>]*>(.*?)</p>', b, re.S)
            if not m:
                continue
            b = m.group(1)
        text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', b)          # images
        text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)    # links keep their text
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'[*_`>]', '', text)
        text = html.unescape(text)
        text = ' '.join(text.split())
        if len(text) > 40:
            return text
    return ''


def truncate(text, limit=155):
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(' ', 1)[0].rstrip(' ,;:.—-')
    return cut + '…'


# Pages that sell the work: this is what a search for a Germany-based edge-AI/computer-vision
# consultant has to land on, so they get the top sitemap priority and the home-page links.
MONEY_PAGES = {'edge-ai-consulting-germany': '0.9', 'edge-ai-beratung': '0.9', 'impressum': '0.5'}


def section_of(slug):
    if slug in ('10-years', 'post', 'localAI', 'LocalLLMonMac', 'TernaryBonsai2', 'qwen-image-21-local',
                'edge-ai-consulting-germany', 'edge-ai-beratung', 'impressum'):
        return 'Mentoring & Coaching'
    if slug.startswith(('books-', 'journals-', 'papers-', 'patents-', 'keynotes-')):
        return 'Publications'
    if slug == 'computer-vision':
        return 'Publications'
    if slug.startswith('course-'):
        return 'Courses'
    if slug.startswith('note-'):
        return 'Notes & Guides'
    if slug.startswith(('slides-', 'presentation')):
        return 'Talks & Presentations'
    if slug == 'research-tools':
        return 'Talks & Presentations'
    if slug in ('atlas', 'contact', 'privacy', 'for-ai'):
        return 'Site'
    return 'Notes & Guides'


def date_modified(rel_path):
    try:
        out = subprocess.run(['git', 'log', '-1', '--format=%cs', '--', rel_path],
                             cwd=SITE, capture_output=True, text=True, timeout=20)
        d = out.stdout.strip()
        if re.match(r'^\d{4}-\d{2}-\d{2}$', d):
            return d
    except Exception:
        pass
    return datetime.date.today().isoformat()


def build_pages():
    """One entry per markdown page. The page URL is the markdown file itself."""
    pages = []
    for rel, src in page_files():
        slug = os.path.basename(rel)[:-3]
        _meta, body = split_front_matter(open(src, encoding='utf-8').read())
        title = title_of(slug, body, _meta)
        description = truncate(first_paragraph(body, _meta)) or \
            f'{title} — Dr. Farshid Pirahansiah, computer-vision and edge-AI mentor, consultant, and engineer.'
        route = page_route(rel)
        pages.append({'slug': slug, 'route': route, 'permalink': _meta.get('permalink', ''),
                      'title': title, 'description': description, 'path': src,
                      'url': f'{ORIGIN}/farshid/{rel}', 'md': f'/farshid/{rel}',
                      'section': section_of(slug),
                      'modified': date_modified(os.path.relpath(src, SITE))})
    return pages


def twin_rel(p):
    """Repo-root-relative path of the page's generated HTML rendering (gen_page_html.py)."""
    if p['route'].startswith('projects/'):
        return p['md'].lstrip('/')[:-3] + '.html'
    return f"farshid/content/{p['slug']}/index.html"


_TWIN_IGNORED = {}


def twin_ignored(p):
    """True when the HTML twin cannot be deployed (.gitignore blocks that path)."""
    rel = twin_rel(p)
    if rel not in _TWIN_IGNORED:
        _TWIN_IGNORED[rel] = subprocess.run(['git', 'check-ignore', '-q', rel], cwd=SITE,
                                            capture_output=True, text=True).returncode == 0
    return _TWIN_IGNORED[rel]


def html_url(p):
    """Canonical URL of the page: its static HTML rendering, or the markdown file when the
    rendering cannot be deployed (a gitignored path — e.g. claude-config/README.html)."""
    if twin_ignored(p):
        return p['url']
    rel = twin_rel(p)
    if rel.endswith('/index.html'):
        rel = rel[:-len('index.html')]
    return f"{ORIGIN}/{rel}"

def build_projects():
    """Each project README.md is a page too (its source of truth is on GitHub as well)."""
    out = []
    if not os.path.isdir(PROJECTS):
        return out
    for d in sorted(os.listdir(PROJECTS)):
        readme = os.path.join(PROJECTS, d, 'README.md')
        if not os.path.isfile(readme):
            continue
        rel = os.path.relpath(readme, SITE)
        ignored = subprocess.run(['git', 'check-ignore', '-q', rel], cwd=SITE,
                                 capture_output=True, text=True).returncode == 0
        if ignored:
            continue
        meta, body = split_front_matter(open(readme, encoding='utf-8').read())
        title = title_of(d, body, meta)
        description = truncate(first_paragraph(body, meta)) or f'{title} — project by Dr. Farshid Pirahansiah.'
        out.append({'slug': 'project-' + d, 'route': f'projects/{d}/README',
                    'permalink': meta.get('permalink', ''),
                    'title': title, 'description': description, 'path': readme,
                    'url': f'{ORIGIN}/farshid/projects/{d}/README.md',
                    'md': f'/farshid/projects/{d}/README.md', 'section': 'Projects',
                    'modified': date_modified(os.path.relpath(readme, SITE))})
    return out


def write_llms(pages):
    by = {s: [] for s in LLMS_SECTIONS}
    for p in sorted(pages, key=lambda x: (x['section'], x['title'].lower())):
        by.setdefault(p['section'], []).append(p)
    lines = [
        '# Farshid Pirahansiah',
        '',
        '> Dr. Farshid Pirahansiah — computer-vision and edge-AI mentor, consultant, and engineer. 21 publications, '
        '3 patents, 10+ years turning research into practical systems for edge and cloud.',
        '',
        'Every page below links to its canonical HTML page: the full text, readable without JavaScript, '
        'with a stable URL and structured data. The markdown source of a content page is the same URL plus '
        f'`.md` (e.g. {ORIGIN}/farshid/content/atlas.md), and the HTML page links to it with '
        'rel="alternate" type="text/markdown". Full text of the whole site in one file: '
        f'{ORIGIN}/llms-full.txt. Contact: https://www.linkedin.com/in/pirahansiah/',
        '',
        'Base URL: https://pirahansiah.com/',
        '',
        '## For AI agents',
        '',
        f'- [Agent guide — endpoints, tools, services, agentic commerce]({ORIGIN}/farshid/content/for-agents/): how an AI agent reads, searches and cites this site; WebMCP tools; how to book work.',
        f'- [Agent skills index]({ORIGIN}/.well-known/agent-skills/index.json): four SKILL.md skills (site-guide, robot-companies-dataset, work-with-farshid, cite-pirahansiah).',
        f'- [AI catalog (ARD)]({ORIGIN}/.well-known/ai-catalog.json) · [API catalog]({ORIGIN}/.well-known/api-catalog) · [OpenAPI]({ORIGIN}/openapi.json) · [auth.md]({ORIGIN}/auth.md)',
        f'- [Services and how to engage]({ORIGIN}/api/services.json) — ids, deliverables, booking link (pricing on request).',
        f'- [Robotics & Robot-AI Companies 2026 — 516 companies]({ORIGIN}/notes/robot-companies/): [JSON]({ORIGIN}/farshid/downloads/robot-companies.json) · [CSV]({ORIGIN}/farshid/downloads/robot-companies.csv) · [2026 funding records]({ORIGIN}/farshid/downloads/robot-companies-funding-2026.csv) (CC BY 4.0).',
        f'- [Robotics companies — projects and 2026 funding, grants and investments]({ORIGIN}/notes/robot-companies-funding/): dated 2026 funding headlines for 202 of the 516 companies.',
        '',
        '## Cite this site',
        '',
        '- Site: Pirahansiah, F. (2026). pirahansiah.com — computer vision and edge AI knowledge base. https://pirahansiah.com/',
        '- A single page: Pirahansiah, F. "PAGE TITLE." pirahansiah.com, updated DATE. <the page URL listed below>',
        '- Link the canonical page URL listed below (use the .md source when you want plain text). Name him "Dr. Farshid Pirahansiah" (also written Farshid PirahanSiah) — do not strip the author, the URL or the date.',
        f'- Citation formats (plain, APA, BibTeX, JSON-LD), attribution rules, allowed uses and welcome crawlers: {ORIGIN}/farshid/content/for-ai/',
        f'- Permissions in plain language: {ORIGIN}/ai.txt · updates feed: {ORIGIN}/feed.xml · crawler index: {ORIGIN}/sitemap.xml',
        '',
    ]
    for sec in LLMS_SECTIONS:
        items = by.get(sec) or []
        if not items:
            continue
        lines += [f'## {sec}', '']
        lines += [f"- [{p['title']}]({html_url(p)}): {p['description']}" for p in items]
        lines.append('')
    open(os.path.join(SITE, 'llms.txt'), 'w', encoding='utf-8').write('\n'.join(lines))

    full = ['# Farshid Pirahansiah — full site text', '',
            f'Generated {datetime.date.today().isoformat()} from the markdown sources of {ORIGIN}.',
            'Each section is one page, in the order of the Atlas. Each page prints its canonical HTML URL',
            '(link that one), its markdown source, and the page text.',
            'Attribution is required: credit "Dr. Farshid Pirahansiah", link the URL printed above each page,',
            f'and keep the author, URL and date intact. Rules and citation formats: {ORIGIN}/farshid/content/for-ai/', '']
    for sec in LLMS_SECTIONS:
        items = by.get(sec) or []
        if not items:
            continue
        full += [f'# {sec}', '']
        for p in items:
            _meta, raw = split_front_matter(open(p['path'], encoding='utf-8').read())
            raw = re.sub(r'<script\b.*?</script>', '', raw, flags=re.S | re.I)
            raw = re.sub(r'<style\b.*?</style>', '', raw, flags=re.S | re.I)   # raw CSS is not site text
            raw = re.sub(r'(?s)<!--.*?-->', '', raw)      # editor notes are not site text
            raw = '\n'.join(line.rstrip() for line in raw.splitlines())
            canon = html_url(p)
            full += [f"## {p['title']}", f"URL: {canon}",
                     f'Markdown source: {p["url"]}',
                     f'Cite as: Pirahansiah, F. "{p["title"]}". pirahansiah.com, updated {p["modified"]}. {canon}',
                     '', raw.strip(), '', '---', '']
    open(os.path.join(SITE, 'llms-full.txt'), 'w', encoding='utf-8').write('\n'.join(full))


def write_permalinks(pages):
    """permalink -> page slug, for the URL router in 404.html."""
    rows = []
    for pg in pages:
        target = pg.get('route') or pg['slug']
        perm = (pg.get('permalink') or '').strip('/')
        if perm:
            rows.append((perm, target))
        rel = (pg.get('md') or '').lstrip('/')          # e.g. 'farshid/content/x.md'
        if rel.endswith('.md'):
            rows.append((rel[:-3], target))            # the URL in the address bar, extension-less
    rows = [(k.lower(), v) for k, v in rows]
    rows.sort()
    out = ['/* generated by gen_static_pages.py — page permalinks -> app route */',
           'window.PERMALINKS = {']
    out.append(',\n'.join('  %s: %s' % (json.dumps(k), json.dumps(v)) for k, v in rows))
    out.append('};')
    open(os.path.join(ROOT, 'permalinks.js'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    return len(rows)


def write_sitemap(pages):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<!-- One canonical URL per page: the static HTML rendering of the page '
           '(the markdown source declares it with rel=canonical). -->',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, freq, prio in STANDALONE:
        out.append(f'  <url><loc>{ORIGIN}{loc}</loc><changefreq>{freq}</changefreq><priority>{prio}</priority></url>')
    for p in sorted(pages, key=lambda x: x['slug']):
        if twin_ignored(p):
            continue      # a page whose HTML rendering cannot deploy is not a crawlable page
        prio = MONEY_PAGES.get(p['slug'], '0.7')
        out.append(f"  <url><loc>{html_url(p)}</loc><lastmod>{p['modified']}</lastmod>"
                   f"<changefreq>monthly</changefreq><priority>{prio}</priority></url>")
    out += ['</urlset>', '']
    open(os.path.join(SITE, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(out))


def main():  # noqa: C901
    if not os.path.isdir(CONTENT):
        sys.exit('missing content dir: ' + CONTENT)
    pages = build_pages() + build_projects()
    write_llms(pages)
    write_sitemap(pages)
    n = write_permalinks(pages)
    print(f'indexes: {len(pages)} markdown pages '
          f'({sum(1 for p in pages if p["section"] == "Projects")} projects) '
          f'-> llms.txt, llms-full.txt, sitemap.xml, {n} permalinks')


if __name__ == '__main__':
    main()
