import unittest

import duckdb
import numpy as np

from synthetic_generator import CUT, PaymentGenerator
from three_bank_routes import JointCounts, draw_three_bank_routes, fit_three_bank_routes


class ThreeBankRouteTests(unittest.TestCase):
    def test_omit_only_unseen_delays_on_three_bank_routes(self):
        generator=PaymentGenerator.__new__(PaymentGenerator)
        generator.seed=2026
        generator.rng=np.random.default_rng(2026)
        generator.m={'nb':4,'bank_time':np.full(4,5.),'correction':0.,'delay_probability':1.,
                     'delay_values':np.array([50.]),'pair_delay_keys':np.array([1]),
                     'pair_delay_values':np.array([20.]),'noise':np.array([0.])}
        path=np.array([[2,3,-1],[0,1,2]])
        lengths=np.array([2,3])
        np.testing.assert_array_equal(generator.duration(path,lengths),[60,85])
        generator.m['three_bank_known_delays_only']=True
        np.testing.assert_array_equal(generator.duration(path,lengths),[60,35])

    def test_sparse_weighted_counts_respect_key_boundaries(self):
        table=JointCounts(np.array([9,2,2]),np.array([400,100,110]),np.array([2,3,1]))
        slots=table.lookup(np.array([2,9,5,10]))
        np.testing.assert_array_equal(table.support[slots],[4,2,0,0])
        np.testing.assert_array_equal(table.draw(slots[[0,0,1]],np.array([0,.75,.99])),[100,110,400])

    def test_fit_uses_only_earlier_unlabelled_three_bank_payments(self):
        banks=['DESTJP01','MIDAGB01','MIDBUS01','ORIGMY01']
        model={'version':4,'route_v4_components':['middle','currency','accounts'],
               'nb':4,'countries':['JP','GB','US','MY'],'bank_country':np.arange(4),
               'currency_names':['GBP','USD']}
        midpoint=CUT-100
        with duckdb.connect() as con:
            con.execute('CREATE TABLE pay(es BIGINT,label VARCHAR,pc INT,route VARCHAR,cur VARCHAR,ob VARCHAR,bb VARCHAR)')
            options=[(midpoint-1,'',3,banks[3]+';'+banks[1]+';'+banks[0],'GBP',banks[3],banks[0]),
                     (midpoint,'',3,banks[3]+';'+banks[2]+';'+banks[0],'USD',banks[3],banks[0]),
                     (midpoint-1,'CEO_SCAM',3,banks[3]+';'+banks[2]+';'+banks[0],'USD',banks[3],banks[0]),
                     (CUT,'',3,banks[3]+';'+banks[2]+';'+banks[0],'USD',banks[3],banks[0])]
            con.executemany('INSERT INTO pay VALUES (?,?,?,?,?,?,?)',options)
            fitted=fit_three_bank_routes(con,model,cutoff=midpoint)
            self.assertEqual(fitted['three_bank_fit']['rows'],1)
            self.assertEqual(model['version'],4)
            with self.assertRaisesRegex(ValueError,'before July'):
                fit_three_bank_routes(con,model,cutoff=CUT+1)
        first=np.repeat([3,0],1000)
        last=np.repeat([0,3],1000)
        positions,middles,currencies=draw_three_bank_routes(fitted,first,last,np.arange(2000),2026)
        self.assertGreater(len(positions),0)
        self.assertLess(len(positions),1000)
        self.assertTrue(np.all(positions<1000))
        self.assertTrue(np.all(middles==1))
        self.assertTrue(np.all(currencies==0))


if __name__=='__main__':
    unittest.main()
