"""Build the static project site with Python 3.12+."""

import re
import shutil
from pathlib import Path
from html import escape, unescape

ROOT = Path(__file__).resolve().parent
BASE = "/secretMan/"
SITE = "https://assignment-sets.github.io" + BASE
OUT = ROOT.parent / "build/site/secretMan"
REPO = "https://github.com/assignment-sets/secretMan"
PYPI = "https://pypi.org/project/envstash/"
groups = {
    "Product": {
        "": "Overview",
        "how-it-works": "How it works",
        "security": "Security",
        "#faq": "FAQ",
    },
    "Guides": {
        "installation": "Installation",
        "configuration": "Configuration",
        "cli": "CLI reference",
        "troubleshooting": "Troubleshooting",
    },
    "Project": {
        "about": "About",
        "contact": "Contact",
        "privacy": "Privacy",
        "license": "License & notices",
    },
}
pages = {
    k: v for group in groups.values() for k, v in group.items() if not k.startswith("#")
}
sections = {
    "overview": "Overview",
    "workflow": "How it works",
    "installation": "Installation",
    "commands": "Commands",
    "security": "Security",
    "faq": "FAQ",
}
copy = """<button class="copy" aria-label="Copy command"><svg width="19" height="19" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="6" y="6" width="11" height="12" rx="2"/><path d="M3 14V4Q3 2 5 2H14"/></svg><span role="status"></span></button>"""


def command(cmd):
    return f"<pre><code>{cmd}</code>{copy}</pre>"


def choices(items, name):
    buttons = "".join(
        f'<button aria-pressed="{str(i == 0).lower()}">{item}</button>'
        for i, item in enumerate(items)
    )
    return f'<div class="choices" role="group" aria-label="{name}">{buttons}</div>'


picker = (
    '<div class="picker">'
    + choices(["uv", "pipx", "pip", "uvx"], "Installation method")
    + command("uv tool install envstash")
    + "</div>"
)


def links(items, current, anchors=False):
    html = ""
    for key, title in items.items():
        url = (
            "#" + key
            if anchors
            else BASE + key + ("/" if key and "#" not in key else "")
        )
        active = ' aria-current="page"' if not anchors and key == current else ""
        html += f'<a href="{url}"{active}>{escape(title)}</a>'
    return html


def brand():
    return f'<a class="brand" href="{BASE}"><img src="{BASE}assets/mark.svg" width="36" height="36" alt="">EnvStash</a>'


def header(key):
    columns = "".join(
        f"<div><strong>{name}</strong>{links(items, key)}</div>"
        for name, items in groups.items()
    )
    external = f'<div class="external"><a href="{REPO}" target="_blank" rel="noopener noreferrer">GitHub ↗</a><a href="{PYPI}">PyPI ↗</a></div>'
    buttons = "".join(
        f'<div class="dropdown"><button aria-expanded="false" aria-controls="nav-{name.lower()}">{name}</button>'
        f'<div class="panel" id="nav-{name.lower()}" hidden>{links(items, key)}</div></div>'
        for name, items in groups.items()
    )
    head = f"""<a href="#main" class="skip">Skip to content</a><header><div class="wrap top">{brand()}
    <nav aria-label="Main">{buttons}<button class="menu" aria-controls="index" aria-expanded="false">Menu</button></nav>{external}</div>
    <div id="index" class="panel" hidden><div class="wrap columns">{columns}{external}</div></div></header>"""
    foot = f"""<footer><div class="wrap columns"><div>{brand()}<p>Encrypted .env files<br>in your own S3 bucket.</p>{external}</div>{columns}</div>
    <div class="wrap credit"><a href="https://github.com/assignment-sets" target="_blank" rel="noopener noreferrer">© 2026 Gourab Mondal ↗</a><a href="#main">Back to top ↑</a></div></footer>"""
    return head, foot


def phone_nav(key):
    buttons, panels = [], []
    current = ""
    slot = 0
    for index, (name, items) in enumerate(groups.items()):
        slug = name.lower()
        icon = (ROOT / "assets" / f"{slug}.svg").read_text()
        if key in items:
            current, slot = name, index
        active = ' aria-current="true"' if key in items else ""
        buttons.append(
            f'<button type="button" aria-label="{name}" aria-controls="dock-{slug}" '
            f'aria-expanded="false"{active}>{icon}</button>'
        )
        panels.append(
            f'<div class="dock-panel" id="dock-{slug}" hidden>'
            f'<strong>{name}</strong>{links(items, key)}</div>'
        )
    return (ROOT / "dock.html").read_text().format(
        current=current, slot=slot, buttons="".join(buttons), panels="".join(panels)
    )


def render(key, title):
    home = key == ""
    missing = key == "404"
    head, foot = header(key)
    if home:
        body = (
            (ROOT / "home.html")
            .read_text()
            .replace("HERO_SVG", (ROOT / "assets/hero.svg").read_text())
            .replace("TRANSFER", choices(["Upload", "Fetch"], "Transfer direction"))
            .replace("INSTALL", command("uv tool install envstash"))
        )
        desc = "Encrypt .env files locally and share them across clones using your own AWS S3 bucket with EnvStash, an open-source Python CLI."
        side = links(sections, key, True)
        title = "Share your .env without committing it"
    elif missing:
        body = f'<h1>{title}</h1><p>This page doesn’t exist.</p><a href="{BASE}">Return to EnvStash →</a>'
        side = ""
        desc = title
    else:
        fragment = (ROOT / "pages" / f"{key}.html").read_text()
        desc = unescape(re.sub("<[^>]+>", "", fragment.split("</p>")[0])).strip()
        fragment = fragment.replace("</pre>", copy + "</pre>")
        toc = {
            k: unescape(re.sub("<[^>]+>", "", v))
            for k, v in re.findall('<h2 id="([^"]+)">(.*?)</h2>', fragment)
        }
        group = next(name for name in groups if key in groups[name])
        side = f"<strong>{group}</strong>" + links(groups[group], key)
        body = f'<article><h1>{escape(title)}</h1>{fragment}</article><aside class="toc"><strong>On this page</strong>{links(toc, key, True)}</aside>'
    body = body.replace("<install-picker></install-picker>", picker)
    url = SITE + (key + "/" if key else "")
    meta = (
        '<meta name="robots" content="noindex">'
        if missing
        else f'<link rel="canonical" href="{url}">'
    )
    mobile = (
        f'<details class="pageindex"><summary>{"On this page" if home else group}</summary>{side}</details>'
        if side
        else ""
    )
    typing = (
        f'<link rel="stylesheet" href="{BASE}assets/typing.css">'
        f'<script defer src="{BASE}assets/typing.js"></script>'
        if home
        else ""
    )
    html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{escape(title)} · EnvStash</title><meta name="description" content="{escape(desc)}">{meta}
<meta property="og:title" content="{escape(title)} · EnvStash"><meta property="og:description" content="{escape(desc)}">
<meta property="og:image" content="{SITE}assets/social.png"><meta property="og:url" content="{url}"><meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{BASE}assets/mark.svg"><link rel="apple-touch-icon" href="{BASE}assets/touch.png">
<link rel="preload" href="{BASE}assets/sans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{BASE}assets/site.css?v=4"><script defer src="{BASE}assets/site.js?v=4"></script>{typing}
<noscript><style>button,.choices,header nav{{display:none!important}}#index[hidden]{{display:block;position:static;opacity:1;pointer-events:auto;max-height:none;height:auto}}header{{position:static}}</style></noscript>
</head><body>{head}{phone_nav(key)}<div class="wrap layout"><aside class="rail">{side}</aside>
<main id="main" class="{"home" if home else "reading"}">{mobile}{body}</main></div>{foot}</body></html>'''
    dest = OUT / "404.html" if missing else OUT / key / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html)


if __name__ == "__main__":
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    for key, title in pages.items():
        render(key, title)
    render("404", "Page not found")
    urls = "".join(f"<url><loc>{SITE}{k}{'/' if k else ''}</loc></url>" for k in pages)
    (OUT / "sitemap.xml").write_text(
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'
    )
    (OUT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n"
    )
