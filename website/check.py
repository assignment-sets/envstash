"""Validate internal links, GitHub link behavior and assets before release."""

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
            host = urlsplit(attrs["href"]).hostname or ""
            if host == "github.com" or host.endswith(".github.com"):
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
