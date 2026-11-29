import csv
import io
import json
import re
import unittest
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / 'tableau' / 'workbook_v6'


class TableauPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with zipfile.ZipFile(WORKBOOK / 'PEARSEN_dashboard_interactive_v6.twbx') as package:
            cls.xml = ElementTree.fromstring(package.read('PEARSEN_dashboard_interactive_v6.twb'))
            cls.files = {name: package.read(f'Data/PEARSEN/{name}')
                         for name in ('chart_values.csv', 'audit.csv')}

    def rows(self, name):
        return list(csv.DictReader(io.StringIO(self.files[name].decode('utf-8'))))

    def test_packaged_data_sources_match_the_export(self):
        connections = self.xml.findall(".//connection[@class='textscan']")
        self.assertEqual({c.get('filename') for c in connections}, set(self.files))
        self.assertTrue(all(c.get('directory') == 'Data/PEARSEN' for c in connections))
        for name, data in self.files.items():
            self.assertEqual(data, (WORKBOOK / name).read_bytes(), name)

    def test_currency_chart_contains_both_periods_for_every_source_country(self):
        source = json.loads((ROOT / 'dashboard/v5/data/r018_chart_numbers.json').read_text())
        expected = Counter((row['country'], period) for row in source['rows']
                           for period in ('Before July', 'July'))
        actual = Counter((row['Category'], row['Series']) for row in self.rows('chart_values.csv')
                         if row['Chart'] == 'Currency 03')
        self.assertEqual(actual, expected)

    def test_search_matches_a_displayed_percentage(self):
        formula = self.xml.find(".//column[@name='[Calc_match]']/calculation").get('formula')
        fields = re.findall(r'IFNULL\(\[([^\]]+)\], ""\)', formula)
        matches = [row for row in self.rows('chart_values.csv')
                   if '46.2%' in ' '.join(row[name] for name in fields).lower()]
        self.assertTrue(any(row['Chart'] == 'Routing 01' and row['Category'] == 'First bank alone'
                            and row['Value shown'] == '46.2%' for row in matches))

    def test_cumulative_gaps_use_their_own_measure_and_benchmark(self):
        comparisons = [row for row in self.rows('audit.csv') if row['Section'].startswith('3 ')]
        curves = [row for row in comparisons if row['Item'].endswith('cdf')]
        self.assertEqual(len(curves), 4)
        for row in curves:
            self.assertIn('maximum cumulative gap', row['Unit'])
            self.assertIn('95th percentile', row['Comparison'])
            self.assertIn('analytical', row['Detail'])
        for row in comparisons:
            if row not in curves:
                self.assertIn('total variation', row['Unit'])
                self.assertIn('largest of 20', row['Comparison'])
