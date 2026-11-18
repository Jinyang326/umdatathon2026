"""Build all twelve version 4 dashboard pages and merge them into one PDF, in the order of the slides and of the Overview numbering."""
import pages, pages_more
from pypdf import PdfWriter
ORDER = ['overview_v4', 'parties_v4', 'party_details_v4', 'routing_v4', 'institutions_v4', 'currency_v4', 'amounts_v4', 'amounts2_v4', 'time_v4',
         'duration_v4', 'scams_v4', 'payment_errors_v4']
wr = PdfWriter()
for n in ORDER: wr.append(str(pages.OUT / (n + '.pdf')))
target = pages.OUT / 'UMDAC_2026_PEARSEN_dashboards.pdf'
wr.add_metadata({'/Title': 'UMDAC Datathon 2026, Swift payments: dashboards of Team PEARSEN', '/Author': 'Team PEARSEN: Eugene, Jinyang, Wee Ming',
                 '/Subject': 'Reconstructed business rules of the provided payment file'})
wr.write(str(target)); print(target, len(ORDER), 'pages')
