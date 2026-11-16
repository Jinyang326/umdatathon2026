import unittest

import duckdb
import numpy as np
import pandas as pd

from generation_refinements import (account_representations,encode_identity_pattern,
    fit_frequency_moments,pattern_capacity,receiver_slots)
from synthetic_generator import ConditionalAlias,PaymentGenerator,duplicate_group_errors,rendered_select
from test_synthetic_generator import toy_model


def refined_toy():
    m=toy_model()
    def sampler(n,values,p):
        tables={k:(values,p) for k in range(n)}
        return ConditionalAlias(tables,tables,([-1],[1]))
    m.update(sender_activity=sampler(8,[0,1,-1],[.7,.2,.1]),
             receiver_activity=sampler(16,[0,1,-1],[.5,.3,.2]),
             scam_activity=sampler(1,[0,1,2,-1],[.3,.2,.2,.3]),
             scam_metadata={'bank':np.arange(4),'business':np.array([True,False,True,False]),
                            'residence':np.array([0,1,0,1]),'p':np.ones(4)/4},
             payee_preference=.35,
             account_formats=sampler(32,[0,1,2],[.6,.3,.1]),
             format_catalog=[('AA'+'9'*20,'GB'),('99AAA/9 9 99',''),('9'*8,'')],
             format_countries=['US','GB'],structured_keys=np.arange(32),structured_probabilities=np.full(32,.5),
             iban_presentation_keys=np.arange(64),iban_presentation_probabilities=np.full(64,.9),iban_presentation_fallback=.9)
    return m


class RefinementTests(unittest.TestCase):
    def test_activity_moments_match_training_counts(self):
        result=fit_frequency_moments([1,2,5,20],[500,100,30,5])
        self.assertLess(result['moment_relative_error'],.03)
        self.assertTrue(0<=result['tail_probability']<1)

    def test_identifier_pattern_encoding_stays_unique_at_large_slots(self):
        local=np.arange(10000,dtype=np.int64)*50000
        ids=local.astype(np.uint64)
        body=encode_identity_pattern('AA'+'9'*20,local,np.zeros(len(local),dtype=int),ids,2026)
        self.assertEqual(len(set(body)),len(body))
        self.assertTrue(all(len(x)==22 for x in body))
        self.assertEqual(pattern_capacity('9A9'),2600)

    def test_preferred_payee_is_stable_for_same_sender_and_context(self):
        m=refined_toy();keys=np.zeros(1000,dtype=int);sid=np.ones(1000,dtype=np.uint64)
        slots=receiver_slots(m,keys,sid,np.arange(1000,dtype=np.uint64),5,1)
        self.assertEqual(len(np.unique(slots)),1)

    def test_format_variation_preserves_canonical_receiver_identity(self):
        m=refined_toy();ids=np.full(1000,42,dtype=np.uint64)
        bank=np.zeros(1000,dtype=int);business=np.zeros(1000,dtype=bool);countries=np.full(1000,'US')
        # Force the underlying IBAN-style body while allowing record-level tags.
        tables={k:([0],[1]) for k in range(32)}
        m['account_formats']=ConditionalAlias(tables,tables,([0],[1]))
        account,tokens,_=account_representations(m,ids,bank,business,countries,1,2026,np.arange(1000,dtype=np.uint64))
        self.assertEqual(len(set(account)),1)
        self.assertTrue(any('<iban:' in t for t in tokens))
        self.assertTrue(any('<chr:' in t for t in tokens))
        self.assertTrue(all(len(a)-6==22 for a in account))

    def test_refined_schema_preserves_constraints_and_duplicate_groups(self):
        m=refined_toy();g=PaymentGenerator(m,2026,20000)
        frame=pd.concat([g.chunk(10000,0),g.chunk(10000,10000)],ignore_index=True)
        c=duckdb.connect();c.register('chunk_frame',frame);c.execute('CREATE VIEW rendered AS '+rendered_select())
        self.assertGreater(c.execute("SELECT count(*) FROM rendered WHERE starts_with(ORDERING_TOKENS,'/<iban:')").fetchone()[0],0)
        for side in ['ORDERING','BENEFICIARY']:
            conflicts=c.execute(f"""SELECT count(*) FROM (SELECT {side}_ACCOUNT FROM rendered GROUP BY 1
                HAVING count(DISTINCT {side}_TYPE)>1 OR count(DISTINCT regexp_extract({side}_TOKENS,'<country_code:([A-Z]{{2}})>',1))>1)""").fetchone()[0]
            self.assertEqual(conflicts,0)
        self.assertEqual(duplicate_group_errors(c,'rendered'),0)
        dup=frame[frame.label.eq('DUPLICATE_PAYMENT')].groupby('event_tag')
        self.assertTrue(dup.size().between(2,5).all())
        for col in ['sacc','racc','amt','cur','route','dur']:
            self.assertTrue(dup[col].nunique().eq(1).all())
        c.close()

    def test_distinct_duplicate_events_on_same_pair_and_corruption(self):
        c=duckdb.connect()
        data=pd.DataFrame({'ORDERING_ACCOUNT':['s']*4,'BENEFICIARY_ACCOUNT':['r']*4,
            'CURRENCY_CODE':['USD']*4,'USD_AMOUNT':[100.]*4,'BIC8_PATH':['AAAAUS00;BBBBGB00']*4,
            'TOTAL_DURATION':[10]*4,'EPOCH_SECONDS':[0,60,86400,86460],
            'ANOMALY_TYPE':['DUPLICATE_PAYMENT']*4})
        c.register('events',data)
        self.assertEqual(duplicate_group_errors(c,'events'),0)
        damaged=data.copy();damaged.loc[0,'USD_AMOUNT']=101.;c.register('damaged',damaged)
        self.assertGreater(duplicate_group_errors(c,'damaged'),0);c.close()


if __name__=='__main__':unittest.main()
