"""Make every printed web address in a PDF clickable (APA references with the URL embedded).

The text is not changed: a link annotation is laid over each address, also when the address
wraps onto the next line. The addresses are those written in the slide and dashboard code.
Usage: python link_urls.py file.pdf [file.pdf ...]   (each file is rewritten in place)
"""
import re
import sys
from pathlib import Path

import pdfplumber
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link

HERE = Path(__file__).resolve().parent
SOURCES = [HERE / 'pages.py', HERE / 'pages_more.py', HERE / 'final_round_numbers.py', HERE.parent.parent / 'slides' / 'v5' / 'slides.py', HERE.parent.parent / 'slides' / 'v5' / 'slides_more.py', HERE.parent.parent / 'slides' / 'v5' / 'finale.py']
URL = re.compile(r'https?://[^\s\'"]+')


def known_urls():
    found = set()
    for src in SOURCES:
        for u in URL.findall(src.read_text()):
            found.add(u.rstrip('.,;:)'))
    return sorted(found, key=len, reverse=True)


def link_boxes(path, urls):
    """For each page: [(url, [(x0, top, x1, bottom), ...])] where the pieces of one address are found."""
    pages = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            words = sorted(page.extract_words(extra_attrs=['size']), key=lambda w: (round(w['top']), w['x0']))
            used, out = set(), []
            for i, w in enumerate(words):
                if i in used or not w['text'].startswith('http'):
                    continue
                for u in urls:
                    if not u.startswith(w['text'].rstrip('.,;:)')) and not w['text'].startswith(u):
                        continue
                    pieces, rest, last = [i], u[len(w['text'].rstrip('.,;:)')):] if not w['text'].startswith(u) else '', w
                    while rest:                                 # the address wraps: find its next piece on a following line
                        nxt = [j for j, v in enumerate(words) if j not in used and j not in pieces and 0 < v['top'] - last['top'] < 2.2 * last['size']
                               and v['text'].rstrip('.,;:)') and rest.startswith(v['text'].rstrip('.,;:)'))]
                        if not nxt:
                            break
                        j = min(nxt, key=lambda j: (words[j]['top'], -len(words[j]['text']), words[j]['x0']))
                        rest = rest[len(words[j]['text'].rstrip('.,;:)')):]; pieces.append(j); last = words[j]
                    if rest:
                        continue
                    used.update(pieces)
                    out.append((u, [(words[j]['x0'], words[j]['top'], words[j]['x1'], words[j]['bottom']) for j in pieces]))
                    break
            pages.append((float(page.height), out))
    return pages


def main(paths):
    urls = known_urls()
    for path in paths:
        boxes = link_boxes(path, urls)
        reader = PdfReader(path); writer = PdfWriter(clone_from=reader)
        n = 0
        for k, (height, items) in enumerate(boxes):
            for url, rects in items:
                for x0, top, x1, bottom in rects:
                    writer.add_annotation(page_number=k, annotation=Link(rect=(x0, height - bottom, x1, height - top), url=url))
                    n += 1
        with open(path, 'wb') as f:
            writer.write(f)
        found = sum(len(items) for _, items in boxes)
        printed = sum(len(URL.findall(p.extract_text() or '')) for p in PdfReader(path).pages)
        print(f'{path}: {found} addresses linked ({n} link areas); words starting with http in the text: {printed}')


if __name__ == '__main__':
    main(sys.argv[1:])
