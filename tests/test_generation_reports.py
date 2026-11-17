from pathlib import Path
import tempfile
import unittest

from scripts.report_regeneration import load_country_groups


class ReportTests(unittest.TestCase):
    def test_country_na_is_a_code_while_empty_numeric_cell_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/'groups.csv'
            p.write_text('sc,sb,rb,n_source,n_generated,median_source,median_generated,eligible,generated_to_source_median\n'
                         'NA,False,True,500,,12.5,,False,\nUS,True,False,1000,900,100,110,True,1.1\n')
            frame=load_country_groups(p)
            self.assertEqual(frame.loc[0,'sc'],'NA')
            self.assertTrue(frame.n_generated.isna().iloc[0])
            self.assertEqual(frame.loc[1,'n_generated'],900)
            self.assertEqual(frame.loc[1,'generated_to_source_median'],1.1)


if __name__=='__main__':unittest.main()
