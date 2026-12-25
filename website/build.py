"""Build the static project site with Python 3.12+."""

import json
import re
import shutil
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent
BASE = "/envstash/"
SITE = "https://assignment-sets.github.io" + BASE
OUT = ROOT.parent / "build/site/envstash"
REPO = "https://github.com/assignment-sets/envstash"
PYPI = "https://pypi.org/project/envstash/"
SOCIAL_IMG = SITE + "assets/social.png"
SOCIAL_ALT = (
    'EnvStash homepage showing the headline "Share your .env without committing it.", '
    'the install command "uv tool install envstash", and a diagram of encrypted '
    '.env lines flowing into an S3 bucket.'
)
THEME_COLOR = "#f8f7f2"
GUIDES = {
    "how-it-works",
    "security",
    "installation",
    "configuration",
    "cli",
    "troubleshooting",
}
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
    external = f'<div class="external"><a href="{REPO}" target="_blank" rel="noopener noreferrer">GitHub ↗</a><a href="{PYPI}" target="_blank" rel="noopener noreferrer">PyPI ↗</a></div>'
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


def json_ld(key, title, desc, url):
    if key == "404":
        return ""
    author = {
        "@type": "Person",
        "name": "Gourab Mondal",
        "url": "https://github.com/assignment-sets",
    }
    if key == "":
        data = {
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": "EnvStash",
            "applicationCategory": "DeveloperApplication",
            "operatingSystem": "Linux, macOS",
            "description": desc,
            "url": SITE,
            "downloadUrl": PYPI,
            "sameAs": [REPO, PYPI],
            "license": "https://opensource.org/licenses/MIT",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "author": author,
        }
    else:
        is_guide = key in GUIDES
        page = {
            "@type": "TechArticle" if is_guide else "WebPage",
            "name": title,
            "description": desc,
            "url": url,
            "isPartOf": {"@type": "WebSite", "name": "EnvStash", "url": SITE},
        }
        if is_guide:
            page["headline"] = title
            page["author"] = author
        data = {
            "@context": "https://schema.org",
            "@graph": [
                page,
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {
                            "@type": "ListItem",
                            "position": 1,
                            "name": "EnvStash",
                            "item": SITE,
                        },
                        {
                            "@type": "ListItem",
                            "position": 2,
                            "name": title,
                            "item": url,
                        },
                    ],
                },
            ],
        }
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{payload}</script>'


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
        desc = "The link may be out of date. Check the URL or try one of these links."
        body = f"""<div class="lost-copy">
          <code>Error 404</code>
          <h1>{title}<em>.</em></h1>
          <p>{desc}</p>
          <div class="actions"><a href="{BASE}">Back to home →</a>
          <a href="{BASE}cli/">CLI reference →</a></div>
        </div>
        <img src="{BASE}assets/missing.svg" alt="" width="640" height="390">"""
        side = ""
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
    full_title = escape(f"{title} · EnvStash")
    safe_desc = escape(desc)
    safe_alt = escape(SOCIAL_ALT)
    og_type = "article" if key in GUIDES else "website"
    meta = (
        '<meta name="robots" content="noindex">'
        if missing
        else f'<meta name="robots" content="index, follow"><link rel="canonical" href="{url}">'
    )
    og_url = "" if missing else f'<meta property="og:url" content="{url}">'
    mono_preload = (
        ""
        if missing
        else f'<link rel="preload" href="{BASE}assets/mono.woff2" as="font" type="font/woff2" crossorigin>'
    )
    ld = json_ld(key, title, desc, url)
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
    main_class = "lost" if missing else "home" if home else "reading"
    rail = f'<aside class="rail">{side}</aside>' if side else ""
    html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{full_title}</title><meta name="description" content="{safe_desc}"><meta name="theme-color" content="{THEME_COLOR}">{meta}
<meta property="og:site_name" content="EnvStash"><meta property="og:locale" content="en_US"><meta property="og:type" content="{og_type}">
<meta property="og:title" content="{full_title}"><meta property="og:description" content="{safe_desc}">{og_url}
<meta property="og:image" content="{SOCIAL_IMG}"><meta property="og:image:secure_url" content="{SOCIAL_IMG}"><meta property="og:image:type" content="image/png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{safe_alt}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{full_title}"><meta name="twitter:description" content="{safe_desc}">
<meta name="twitter:image" content="{SOCIAL_IMG}"><meta name="twitter:image:alt" content="{safe_alt}">
{ld}
<link rel="icon" href="{BASE}assets/mark.svg"><link rel="apple-touch-icon" href="{BASE}assets/touch.png">
<link rel="preload" href="{BASE}assets/sans.woff2" as="font" type="font/woff2" crossorigin>{mono_preload}
<link rel="stylesheet" href="{BASE}assets/site.css?v=6"><script defer src="{BASE}assets/site.js?v=5"></script>{typing}
<noscript><style>button,.choices,header nav{{display:none!important}}#index[hidden]{{display:block;position:static;opacity:1;pointer-events:auto;max-height:none;height:auto}}header{{position:static}}</style></noscript>
</head><body>{head}{phone_nav(key)}<div class="wrap layout">{rail}
<main id="main" class="{main_class}">{mobile}{body}</main></div>{foot}</body></html>'''
    dest = OUT / "404.html" if missing else OUT / key / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html)


INSTALL_BLOCK = (
    "<pre><code>uv tool install envstash\n"
    "# or: pipx install envstash\n"
    "# or: pip install envstash\n"
    "# or: uvx envstash init</code></pre>"
)
CORE_DOCS = [
    "",
    "installation",
    "configuration",
    "cli",
    "how-it-works",
    "security",
    "troubleshooting",
]
OPTIONAL_DOCS = ["about", "contact", "privacy", "license"]
LLMS_SUMMARY = (
    "> Open-source Python CLI to encrypt `.env` files locally and sync them "
    "across machines using your own AWS S3 bucket."
)
LLMS_PREAMBLE = (
    "EnvStash requires Python 3.12+, Git (or `--repo`), and access to an existing "
    "AWS S3 bucket. Your master password and plaintext `.env` stay local; S3 stores "
    "ciphertext and a random salt in object metadata under a SHA-1 key derived from "
    "the normalized repository URL. Install via `uv tool install envstash`, "
    "`pipx install envstash`, or `pip install envstash`."
)


def canonical_url(key):
    return f"{SITE}{key}{'/' if key else ''}"


def page_lead(key):
    if key == "":
        return "Overview of EnvStash: encrypt `.env` files locally and sync them across clones via your own AWS S3 bucket."
    fragment = (ROOT / "pages" / f"{key}.html").read_text()
    match = re.search(r'<p class="lead">(.*?)</p>', fragment, re.S)
    text = match.group(1) if match else fragment.split("</p>")[0]
    text = unescape(re.sub(r"<[^>]+>", "", text))
    return re.sub(r"\s+", " ", text).strip()


class _HtmlToMarkdown(HTMLParser):
    """Minimal stdlib HTML fragment to Markdown converter for llms-full.txt."""

    SKIP_TAGS = {"svg", "button", "figure"}

    def __init__(self, page_url):
        super().__init__(convert_charrefs=True)
        self.page_url = page_url
        self.parts = []
        self.skip_depth = 0
        self.in_pre = False
        self.pre_buf = []
        self.in_code = False
        self.in_link = False
        self.link_href = ""
        self.link_buf = []
        self.step_depth = 0
        self.list_depth = 0
        self.in_li = False

    def _emit(self, text):
        if self.in_pre:
            self.pre_buf.append(text)
        elif self.in_link:
            self.link_buf.append(text)
        else:
            self.parts.append(text)

    def _nl(self, count=1):
        if self.in_pre or self.in_link:
            return
        self.parts.append("\n" * count)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        cls = set(attrs.get("class", "").split())
        if self.skip_depth:
            if tag not in {"br", "img"}:
                self.skip_depth += 1
            return
        if tag in self.SKIP_TAGS or (tag == "div" and "choices" in cls):
            self.skip_depth = 1
            return
        if tag == "div" and "step" in cls:
            self.step_depth = 1
            return
        if self.step_depth:
            if tag == "div":
                self.step_depth += 1
            elif tag == "span":
                self.skip_depth = 1
                return
        if tag == "pre":
            self.in_pre = True
            self.pre_buf = []
            self._nl(2)
        elif tag == "code":
            if not self.in_pre:
                self.in_code = True
                self._emit("`")
        elif tag == "h1":
            self._nl(2)
            self._emit("### ")
        elif tag == "h2":
            self._nl(2)
            self._emit("### ")
        elif tag == "h3":
            self._nl(2)
            self._emit("#### ")
        elif tag == "p":
            self._nl(2)
        elif tag == "small":
            self._nl(2)
        elif tag == "ul":
            self.list_depth += 1
            self._nl(2)
        elif tag == "li":
            self.in_li = True
            self._nl(1)
            self._emit("- ")
        elif tag == "details":
            self._nl(2)
        elif tag == "summary":
            self._nl(2)
            self._emit("**")
        elif tag == "strong":
            self._emit("**")
        elif tag == "em":
            self._emit("*")
        elif tag == "br":
            self._emit(" ")
        elif tag == "a":
            href = attrs.get("href", "")
            self.in_link = True
            self.link_href = urljoin(self.page_url, href) if href else ""
            self.link_buf = []
            if self.parts and self.parts[-1].endswith(")"):
                self.parts.append(" ")

    def handle_endtag(self, tag):
        if self.skip_depth:
            if tag not in {"br", "img"}:
                self.skip_depth -= 1
            return
        if self.step_depth and tag == "div":
            self.step_depth -= 1
        if tag == "pre":
            code = "".join(self.pre_buf).strip("\n")
            self.in_pre = False
            self.pre_buf = []
            lang = "toml" if ('"' in code and " = " in code and "envstash" not in code) else "sh"
            self.parts.append(f"\n\n```{lang}\n{code}\n```\n\n")
        elif tag == "code":
            if not self.in_pre and self.in_code:
                self.in_code = False
                self._emit("`")
        elif tag == "ul":
            self.list_depth = max(0, self.list_depth - 1)
            self._nl(2)
        elif tag in {"h1", "h2", "h3", "p", "small", "details"}:
            self._nl(2)
        elif tag == "li":
            self.in_li = False
            self._nl(1)
        elif tag == "summary":
            self._emit("**")
            self._nl(2)
        elif tag == "strong":
            self._emit("**")
        elif tag == "em":
            self._emit("*")
        elif tag == "a" and self.in_link:
            label = re.sub(r"\s+", " ", "".join(self.link_buf)).strip()
            href = self.link_href
            self.in_link = False
            self.link_href = ""
            self.link_buf = []
            if href and label:
                self.parts.append(f"[{label}]({href})")
            elif label:
                self.parts.append(label)

    def handle_data(self, data):
        if self.skip_depth:
            return
        if self.in_pre:
            self.pre_buf.append(data)
            return
        if self.in_code or self.in_link:
            self._emit(re.sub(r"\s+", " ", data))
            return
        # Collapse internal whitespace while preserving word boundaries.
        cleaned = re.sub(r"\s+", " ", data)
        if not cleaned.strip():
            if self.list_depth and not self.in_li:
                return
            if self.parts and not self.parts[-1].endswith((" ", "\n", "`", "*", "**", "(")):
                self.parts.append(" ")
            return
        self._emit(cleaned)

    def markdown(self):
        text = "".join(self.parts)
        lines = []
        in_fence = False
        for raw in text.splitlines():
            if raw.startswith("```"):
                in_fence = not in_fence
                lines.append(raw)
                continue
            if in_fence:
                lines.append(raw)
            else:
                line = raw.strip()
                # Avoid stray space before closing punctuation outside inline code spans.
                segments = re.split(r"(`[^`]*`)", line)
                for i in range(0, len(segments), 2):
                    segments[i] = re.sub(r"\s+([.,:;!?])", r"\1", segments[i])
                lines.append("".join(segments))
        text = "\n".join(lines)
        text = re.sub(r"\n{3,}", "\n\n", text)
        # Keep consecutive Markdown bullet items compact.
        text = re.sub(r"(^- .*)\n\n(?=- )", r"\1\n", text, flags=re.M)
        return text.strip()


def fragment_to_markdown(key):
    page_url = canonical_url(key)
    if key == "":
        raw = (
            (ROOT / "home.html")
            .read_text()
            .replace("HERO_SVG", "")
            .replace("TRANSFER", "")
            .replace("INSTALL", INSTALL_BLOCK)
        )
    else:
        raw = (ROOT / "pages" / f"{key}.html").read_text()
    raw = raw.replace("<install-picker></install-picker>", INSTALL_BLOCK)
    conv = _HtmlToMarkdown(page_url)
    conv.feed(raw)
    conv.close()
    return conv.markdown()


def render_sitemap():
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for key in pages:
        lines.append("  <url>")
        lines.append(f"    <loc>{escape(canonical_url(key))}</loc>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def render_llms_txt():
    core_lines = [
        f"- [Full documentation (llms-full.txt)]({SITE}llms-full.txt): Complete documentation combined into a single Markdown file for LLM context windows."
    ]
    for key in CORE_DOCS:
        core_lines.append(f"- [{pages[key]}]({canonical_url(key)}): {page_lead(key)}")

    optional_lines = [
        f"- [{pages[key]}]({canonical_url(key)}): {page_lead(key)}"
        for key in OPTIONAL_DOCS
    ]
    optional_lines.append(
        f"- [Source repository]({REPO}): EnvStash source code, issue tracker, and release history on GitHub."
    )
    optional_lines.append(
        f"- [PyPI package]({PYPI}): Published `envstash` Python package on PyPI."
    )

    return "\n".join(
        [
            "# EnvStash",
            "",
            LLMS_SUMMARY,
            "",
            LLMS_PREAMBLE,
            "",
            "## Core Docs",
            "",
            *core_lines,
            "",
            "## Optional",
            "",
            *optional_lines,
            "",
        ]
    )


def render_llms_full_txt():
    sections_out = [
        "\n".join(
            [
                "# EnvStash",
                "",
                LLMS_SUMMARY,
                "",
                LLMS_PREAMBLE,
                "",
                f"Index: {SITE}llms.txt",
            ]
        )
    ]
    for key in CORE_DOCS + OPTIONAL_DOCS:
        sections_out.append(
            "\n".join(
                [
                    f"## {pages[key]}",
                    "",
                    f"Source: {canonical_url(key)}",
                    "",
                    fragment_to_markdown(key),
                ]
            )
        )
    return "\n\n".join(sections_out) + "\n"


if __name__ == "__main__":
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    for key, title in pages.items():
        render(key, title)
    render("404", "Page not found")
    (OUT / "sitemap.xml").write_text(render_sitemap())
    (OUT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n"
    )
    (OUT / "llms.txt").write_text(render_llms_txt())
    (OUT / "llms-full.txt").write_text(render_llms_full_txt())
