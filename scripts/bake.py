import html
import json
import os
import re
from datetime import datetime
from urllib.parse import quote

import markdown
import yaml
from pygments.formatters import HtmlFormatter

CONTENT_DIR = 'content'
OUTPUT_DIR = 'posts'
TEMPLATE_FILE = 'templates/post_layout.html'
JSON_DB = 'data/notes.json'
SYNTAX_CSS = 'styles/syntax.css'
SITE_URL = 'https://meledo.me'


def parse_frontmatter(text):
    """Parse simple YAML frontmatter without requiring python-frontmatter."""
    if text.startswith('---'):
        parts = text.split('---', 2)
        if len(parts) == 3:
            meta = yaml.safe_load(parts[1]) or {}
            if not isinstance(meta, dict):
                meta = {}
            return meta, parts[2].lstrip('\n')
    return {}, text


def parse_date(date_str):
    value = str(date_str).strip()
    for fmt in ('%d %b %Y', '%d %B %Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass
    return datetime.min


def estimate_reading_time(md_text):
    clean = re.sub(r'```.*?```', ' ', md_text, flags=re.S)
    clean = re.sub(r'`[^`]*`', ' ', clean)
    clean = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', clean)
    clean = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', clean)
    words = re.findall(r"[\w'-]+", clean)
    return max(1, round(len(words) / 200))


def make_description(meta, rendered_html, body_md):
    if meta.get('description'):
        return str(meta['description']).strip()
    for pattern in (r'<p>(.*?)</p>',):
        match = re.search(pattern, rendered_html, re.S)
        if match:
            text = re.sub(r'<[^>]+>', '', match.group(1))
            text = html.unescape(re.sub(r'\s+', ' ', text)).strip()
            if text:
                if len(text) > 160:
                    text = text[:157].rsplit(' ', 1)[0].rstrip('.,;:') + '…'
                return text
    plain = re.sub(r'[#>*_`\-\[\]()]', ' ', body_md)
    plain = re.sub(r'\s+', ' ', plain).strip()
    return (plain[:160] + '…') if len(plain) > 160 else (plain or 'A note from moonweft.')


def build_toc(tokens):
    if not tokens:
        return '<p class="toc-empty">NO SECTIONS FOUND</p>'

    def render(items):
        parts = ['<ul class="toc-list">']
        for token in items:
            title = html.escape(token.get('name', ''))
            anchor = html.escape(token.get('id', ''))
            children = token.get('children') or []
            child_html = render(children) if children else ''
            parts.append(f'<li><a href="#{anchor}">{title}</a>{child_html}</li>')
        parts.append('</ul>')
        return ''.join(parts)

    return render(tokens)


def build_post_navigation(older_post, newer_post):
    links = []
    if older_post:
        links.append(
            '<a class="post-nav-link prev" href="{url}">'
            '<span class="post-nav-label">← OLDER</span>'
            '<span class="post-nav-title">{title}</span>'
            '</a>'.format(
                url=html.escape(quote(older_post['filename']), quote=True),
                title=html.escape(older_post['title']),
            )
        )
    if newer_post:
        links.append(
            '<a class="post-nav-link next" href="{url}">'
            '<span class="post-nav-label">NEWER →</span>'
            '<span class="post-nav-title">{title}</span>'
            '</a>'.format(
                url=html.escape(quote(newer_post['filename']), quote=True),
                title=html.escape(newer_post['title']),
            )
        )
    if not links:
        return ''
    return '<nav class="post-nav" aria-label="Post navigation">' + ''.join(links) + '</nav>'


def write_syntax_css():
    formatter = HtmlFormatter(style='monokai')
    css = formatter.get_style_defs('.codehilite')
    # Let the site's own pre background show through instead of Pygments' block color.
    css = re.sub(r'\.codehilite\s*\{[^}]*\}', '', css)
    with open(SYNTAX_CSS, 'w', encoding='utf-8') as f:
        f.write('/* Pygments syntax highlighting for blog code blocks */\n')
        f.write(css)
        f.write('\n')


def bake():
    with open(TEMPLATE_FILE, 'r', encoding='utf-8') as f:
        template = f.read()

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(JSON_DB), exist_ok=True)

    posts = []
    md = markdown.Markdown(
        extensions=['fenced_code', 'tables', 'toc', 'codehilite'],
        extension_configs={
            'toc': {'permalink': False},
            'codehilite': {
                'css_class': 'codehilite',
                'guess_lang': False,
                'use_pygments': True,
                'noclasses': False,
            },
        },
    )

    for filename in sorted(os.listdir(CONTENT_DIR)):
        if not filename.endswith('.md'):
            continue
        filepath = os.path.join(CONTENT_DIR, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            meta, body_md = parse_frontmatter(f.read())

        md.reset()
        rendered = md.convert(body_md)
        toc_html = build_toc(getattr(md, 'toc_tokens', []))

        title = str(meta.get('title', 'Untitled Unit'))
        date = str(meta.get('date', 'UNKNOWN'))
        tags_raw = meta.get('tags', [])
        if isinstance(tags_raw, str):
            tags = [tags_raw]
        elif isinstance(tags_raw, list):
            tags = [str(t) for t in tags_raw]
        else:
            tags = []

        output_filename = filename[:-3] + '.html'
        reading_time = estimate_reading_time(body_md)
        description = make_description(meta, rendered, body_md)

        posts.append({
            'filename': output_filename,
            'title': title,
            'date': date,
            'date_obj': parse_date(date),
            'tags': tags,
            'url': f'posts/{output_filename}',
            'content': rendered,
            'toc': toc_html,
            'reading_time': reading_time,
            'description': description,
        })

    # Newest first, with filename as a stable tiebreaker.
    posts.sort(key=lambda p: (p['date_obj'], p['filename']), reverse=True)

    for index, post in enumerate(posts):
        newer_post = posts[index - 1] if index > 0 else None
        older_post = posts[index + 1] if index < len(posts) - 1 else None
        canonical = f"{SITE_URL}/posts/{quote(post['filename'])}"

        replacements = {
            '{{ title }}': html.escape(post['title']),
            '{{ date }}': html.escape(post['date']),
            '{{ tags }}': html.escape(' / '.join(post['tags']).upper()),
            '{{ reading_time }}': str(post['reading_time']),
            '{{ description }}': html.escape(post['description'], quote=True),
            '{{ canonical }}': html.escape(canonical, quote=True),
            '{{ content }}': post['content'],
            '{{ toc }}': post['toc'],
            '{{ post_navigation }}': build_post_navigation(older_post, newer_post),
        }
        final_html = template
        for key, value in replacements.items():
            final_html = final_html.replace(key, value)

        output_path = os.path.join(OUTPUT_DIR, post['filename'])
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(final_html)
        print(f"Compiled: {post['filename']} ({post['reading_time']} min)")

    posts_metadata = [
        {
            'title': post['title'],
            'date': post['date'],
            'url': post['url'],
            'tags': post['tags'],
            'readTime': post['reading_time'],
            'description': post['description'],
        }
        for post in posts
    ]
    with open(JSON_DB, 'w', encoding='utf-8') as f:
        json.dump(posts_metadata, f, indent=4)
        f.write('\n')

    write_syntax_css()
    print("Database updated.")


if __name__ == '__main__':
    bake()
