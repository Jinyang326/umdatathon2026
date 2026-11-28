"""Build the version 4 dashboard pages and merge the 11 pages of layout_v4.ORDER into one PDF, in the order of the slides.
The Overview page is still built on its own but is not part of the merged PDF."""
import pages, pages_more
from pypdf import PdfWriter
from layout_v4 import ORDER
wr = PdfWriter()
for n in ORDER: wr.append(str(pages.OUT / (n + '.pdf')))
target = pages.OUT / 'UMDAC_2026_PEARSEN_dashboards_v5.pdf'
wr.add_metadata({'/Title': 'UMDAC Datathon 2026, Swift payments: dashboards of Team PEARSEN', '/Author': 'Team PEARSEN: Wei Min, Jinyang, Wee Ming',
                 '/Subject': 'Reconstructed business rules of the provided payment file'})
wr.write(str(target)); print(target, len(ORDER), 'pages')
import link_urls; link_urls.main([str(target)])      # every printed web address becomes clickable
