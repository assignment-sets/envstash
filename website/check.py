"""Validate internal pages, anchors and asset references before release."""

from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from build import OUT, SITE, pages


class Check(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            assert attrs["id"] not in self.ids, attrs
            self.ids.add(attrs["id"])
        for key in ("src", "href"):
            if key in attrs:
                self.urls.append(attrs[key])


docs = {}
for file in OUT.rglob("*.html"):
    doc = Check()
    doc.feed(file.read_text())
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
