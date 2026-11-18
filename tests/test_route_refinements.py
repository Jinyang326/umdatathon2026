import unittest

import duckdb
import numpy as np

from route_refinements import account_evidence, draw_route_currency, prepare_routes


class RouteRefinementTests(unittest.TestCase):
    def test_only_earlier_unlabelled_payments_define_home_currency(self):
        with duckdb.connect() as con:
            con.execute('CREATE TABLE pay(es BIGINT, cur VARCHAR, route VARCHAR, label VARCHAR)')
            con.execute("""INSERT INTO pay VALUES
                (1688169599,'JPY','TESTJP01;...;TESTUS01',''),
                (1688169599,'USD','TESTUS01;TESTJP01',''),
                (1688169599,'EUR','TESTUS01;TESTJP01','CUSTOMER_RECALL'),
                (1688169600,'EUR','TESTUS01;TESTJP01',''),
                (1688169601,'EUR','TESTUS01;TESTJP01','')""")
            prepare_routes(con)
            self.assertEqual(con.execute('SELECT * FROM route_home ORDER BY country').fetchall(),
                             [('JP','JPY'),('US','USD')])
            self.assertEqual(con.execute("SELECT node_home FROM route_currencies WHERE cur='JPY'").fetchone()[0],
                             ['JPY','USD'])

    def test_route_currency_retains_home_and_positive_off_route_support(self):
        model={'currency_home_v4':np.array([0,1]),'bank_country':np.array([0,1]),
               'currency_v4':{0:np.array([[1,1,9,1],[2,1,9,1]])}}
        size=10_000
        first=np.zeros(size,dtype=int)
        routes=np.tile([0,1],(size,1))
        original=np.ones(size,dtype=np.int32)
        original[:100]=0
        drawn=draw_route_currency(model,first,routes,original,np.arange(size,dtype=np.uint64),2026)
        self.assertTrue((drawn[:100]==0).all())
        self.assertGreater((drawn[100:]==1).mean(),.85)
        self.assertGreater((drawn[100:]==2).mean(),.05)

    def test_wrong_country_and_two_bank_corruption_are_detected(self):
        with duckdb.connect() as con:
            con.execute("""CREATE TABLE payments AS SELECT
                'ABC001MY'||repeat('0',20) AS ORDERING_ACCOUNT, 'BANKMY01' AS ORDERING_BIC8,
                'DEF002MY'||repeat('0',20) AS BENEFICIARY_ACCOUNT, 'BANKMY02' AS BENEFICIARY_BIC8""")
            clean=account_evidence(con,'payments',generated=True)
            self.assertEqual(clean['beneficiary'],{'shaped_accounts':1,'wrong_country':0,'multiple_banks':0})
            con.execute("""INSERT INTO payments SELECT ORDERING_ACCOUNT,ORDERING_BIC8,
                BENEFICIARY_ACCOUNT,'BANKSG01' FROM payments""")
            corrupt=account_evidence(con,'payments',generated=True)
            self.assertEqual(corrupt['beneficiary'],{'shaped_accounts':1,'wrong_country':1,'multiple_banks':1})


if __name__=='__main__':
    unittest.main()
