import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import numpy as np

from scripts.report_two_bank_currency import protected_row_differences
from synthetic_generator import CUT, sql_literal
from two_bank_currency import draw_two_bank_currency, fit_two_bank_currency


class TwoBankCurrencyTests(unittest.TestCase):
    def test_protection_allows_repricing_only_within_eligible_payments(self):
        with TemporaryDirectory() as folder, duckdb.connect() as con:
            baseline=sql_literal(Path(folder)/'baseline.parquet')
            allowed=sql_literal(Path(folder)/'allowed.parquet')
            forbidden=sql_literal(Path(folder)/'forbidden.parquet')
            con.execute("""CREATE TABLE sample AS SELECT * FROM (VALUES
                (2,'','JPY',15.,40),(3,'','USD',26.,100),(2,'CEO_SCAM','JPY',50.,60))
                v(PARTICIPANT_COUNT,ANOMALY_TYPE,CURRENCY_CODE,USD_AMOUNT,TOTAL_DURATION)""")
            con.execute(f'COPY sample TO {baseline} (FORMAT PARQUET)')
            con.execute("UPDATE sample SET CURRENCY_CODE='USD',USD_AMOUNT=17 WHERE PARTICIPANT_COUNT=2 AND ANOMALY_TYPE=''")
            con.execute(f'COPY sample TO {allowed} (FORMAT PARQUET)')
            con.execute("UPDATE sample SET TOTAL_DURATION=61 WHERE ANOMALY_TYPE='CEO_SCAM'")
            con.execute(f'COPY sample TO {forbidden} (FORMAT PARQUET)')
            self.assertEqual(protected_row_differences(con,[str(Path(folder)/'baseline.parquet')],[str(Path(folder)/'allowed.parquet')]),[0,0])
            self.assertEqual(protected_row_differences(con,[str(Path(folder)/'baseline.parquet')],[str(Path(folder)/'forbidden.parquet')]),[1,1])

    def test_fit_is_earlier_unlabelled_two_bank_and_preserves_off_route_support(self):
        model={'version':5,'three_bank_joint_currency':True,'three_bank_known_delays_only':True,
               'nb':3,'countries':['JP','GB','MY'],'bank_country':np.arange(3),
               'currency_names':['GBP','EUR','JPY','MYR']}
        route='ORIGMY01;DESTJP01'
        middle='HUBAGB01'
        earlier=CUT-100
        with duckdb.connect() as con:
            con.execute('CREATE TABLE pay(es BIGINT,label VARCHAR,pc INT,route VARCHAR,cur VARCHAR,ob VARCHAR,bb VARCHAR)')
            rows=[(earlier-1,'',2,route,'JPY','ORIGMY01','DESTJP01'),
                  (earlier-1,'',2,route,'EUR','ORIGMY01','DESTJP01'),
                  (earlier,'',2,route,'GBP','ORIGMY01','DESTJP01'),
                  (earlier-1,'CEO_SCAM',2,route,'GBP','ORIGMY01','DESTJP01'),
                  (earlier-1,'',3,f'ORIGMY01;{middle};DESTJP01','GBP','ORIGMY01','DESTJP01'),
                  (CUT,'',2,route,'GBP','ORIGMY01','DESTJP01')]
            con.executemany('INSERT INTO pay VALUES (?,?,?,?,?,?,?)',rows)
            fitted=fit_two_bank_currency(con,model,cutoff=earlier)
            self.assertEqual(fitted['two_bank_currency_fit']['rows'],2)
            self.assertEqual(model['version'],5)
            self.assertNotIn('two_bank_currency_tables',model)
            with self.assertRaisesRegex(ValueError,'before July'):
                fit_two_bank_currency(con,model,cutoff=CUT+1)
        first=np.repeat([2,0],4096)
        last=np.repeat([0,2],4096)
        baseline=np.full(len(first),3)
        selected=draw_two_bank_currency(fitted,first,last,baseline,np.arange(len(first)),2026)
        self.assertEqual(set(selected[:4096]),{1,2,3})
        np.testing.assert_array_equal(selected[4096:],baseline[4096:])
        np.testing.assert_array_equal(baseline,np.full(len(first),3))
        fitted['two_bank_currency_fit']['v5_share']=1.
        np.testing.assert_array_equal(draw_two_bank_currency(fitted,first,last,baseline,np.arange(len(first)),2026),baseline)


if __name__=='__main__':
    unittest.main()
