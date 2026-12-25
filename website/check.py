"""Validate internal links, GitHub link behavior and assets before release."""

import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from build import OUT, SITE, groups, pages


class Check(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.urls = []
        self.controls = set()
        self.shortcuts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, attrs
            self.ids.add(attrs["id"])
        if "aria-controls" in attrs:
            target = attrs["aria-controls"]
            self.controls.add(target)
            if target.startswith("dock-"):
                self.shortcuts.append((attrs["aria-label"], target))
        if tag == "a" and "href" in attrs:
            url = urlsplit(attrs["href"])
            host = url.hostname or ""
            if url.scheme in ("http", "https") and host != urlsplit(SITE).hostname:
                assert attrs.get("target") == "_blank", attrs
                assert {"noopener", "noreferrer"} <= set(attrs.get("rel", "").split()), attrs
        for key in ("src", "href"):
            if key in attrs:
                self.urls.append(attrs[key])


docs = {}
for file in OUT.rglob("*.html"):
    doc = Check()
    doc.feed(file.read_text())
    assert doc.controls <= doc.ids, (file, doc.controls - doc.ids)
    assert doc.shortcuts == [(name, f"dock-{name.lower()}") for name in groups], file
    docs[file] = doc
assert len(docs) == len(pages) + 1
for file, doc in docs.items():
    for ref in doc.urls:
        url = urlsplit(urljoin(SITE + str(file.relative_to(OUT)), ref))
        if url.hostname != urlsplit(SITE).hostname:
            continue
        target = OUT.parent / url.path.lstrip("/")
        if target.is_dir():
            target /= "index.html"
        assert target.is_file(), (file, ref)
        if url.fragment:
            assert url.fragment in docs[target].ids, (file, ref)
print(f"Checked {len(docs)} pages")

# Validate sitemap.xml
expected_urls = {f"{SITE}{k}{'/' if k else ''}" for k in pages}
sitemap_file = OUT / "sitemap.xml"
assert sitemap_file.is_file(), "Missing sitemap.xml"
sitemap_root = ET.fromstring(sitemap_file.read_text())
ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
sitemap_urls = [loc.text for loc in sitemap_root.findall("sm:url/sm:loc", ns)]
assert len(sitemap_urls) == len(expected_urls), sitemap_urls
assert set(sitemap_urls) == expected_urls, (set(sitemap_urls), expected_urls)
assert all("404" not in u for u in sitemap_urls), sitemap_urls

# Validate robots.txt
robots_file = OUT / "robots.txt"
assert robots_file.is_file(), "Missing robots.txt"
assert f"{SITE}sitemap.xml" in robots_file.read_text(), "robots.txt missing sitemap URL"

# Validate llms.txt
llms_file = OUT / "llms.txt"
assert llms_file.is_file(), "Missing llms.txt"
llms_text = llms_file.read_text()
assert llms_text.strip(), "llms.txt is empty"
assert llms_text.startswith("# EnvStash\n"), "llms.txt must start with '# EnvStash\\n'"
assert len(re.findall(r"^# ", llms_text, re.M)) == 1, "llms.txt must have exactly one H1"
assert re.search(r"^> .+", llms_text, re.M), "llms.txt missing blockquote summary"
assert "## Core Docs" in llms_text, "llms.txt missing '## Core Docs'"
assert "## Optional" in llms_text, "llms.txt missing '## Optional'"
assert f"{SITE}llms-full.txt" in llms_text, "llms.txt missing link to llms-full.txt"
site_host = urlsplit(SITE).hostname
for link in re.findall(r"https://assignment-sets\.github\.io/envstash/[^\s)\]]*", llms_text):
    parsed = urlsplit(link)
    assert parsed.hostname == site_host, link
    target = OUT.parent / parsed.path.lstrip("/")
    if target.is_dir():
        target /= "index.html"
    assert target.is_file(), f"Broken llms.txt link: {link} -> {target}"

# Validate llms-full.txt
llms_full_file = OUT / "llms-full.txt"
assert llms_full_file.is_file(), "Missing llms-full.txt"
llms_full_text = llms_full_file.read_text()
assert llms_full_text.strip(), "llms-full.txt is empty"
assert llms_full_text.startswith("# EnvStash\n"), "llms-full.txt must start with '# EnvStash\\n'"
for url in expected_urls:
    assert f"Source: {url}" in llms_full_text, f"llms-full.txt missing Source: {url}"
raw_html_matches = re.findall(
    r"<(pre|svg|install-picker|section|details|summary|button|figure|figcaption)\b",
    llms_full_text,
    re.I,
)
assert not raw_html_matches, f"Raw HTML tags found in llms-full.txt: {raw_html_matches}"
assert "(/envstash/" not in llms_full_text, "Relative (/envstash/ link found in llms-full.txt"
assert not re.search(r"secret[-_]?man", llms_full_text, re.I), "Old repo name found in llms-full.txt"

print(
    f"Checked sitemap.xml ({len(sitemap_urls)} URLs), robots.txt, llms.txt, and llms-full.txt"
)
