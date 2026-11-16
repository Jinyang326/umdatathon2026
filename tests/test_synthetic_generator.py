import unittest

import duckdb
import numpy as np
import pandas as pd

from synthetic_generator import (COLUMNS,ConditionalAlias,PaymentGenerator,RaggedAlias,conversion_errors,mix64,
                                 probabilities,rendered_select,sparse_lookup)


def toy_model():
    """An independent small universe; no participant data or fitted cache needed."""
    alias=lambda values:RaggedAlias({i:(values,np.ones(len(values))) for i in range(4)},(values,np.ones(len(values))))
    return dict(nb=4,countries=['US','GB'],bank_country=np.array([0,0,1,1]),
        endpoint_a=np.array([0,1,2,3]),endpoint_b=np.array([3,2,1,0]),endpoint_pc=np.array([2,3,4,2]),endpoint_p=np.ones(4)/4,
        source_start=1682899200,weekday=np.array([5,5,5,5,5,1,1]),
        first_values=np.arange(4),first_p=np.ones(4)/4,transitions=alias(np.arange(4)),
        lengths=alias(np.array([2,3,4])),currency_names=['USD','GBP'],currency=alias(np.array([0,1])),
        roles=alias(np.arange(4)),residence=alias(np.array([0,1])),residence_names=['US','GB'],
        joint_residence=ConditionalAlias([0,1,2,3],{i:([0,1],[1,1]) for i in range(4)},([0],[1])),
        receiver_slot_keys=np.arange(16),receiver_slot_values=np.full(16,1000),
        hour=alias(np.arange(24)),slots={(r,i,b):1000 for r in ['sender','receiver'] for i in range(4) for b in [False,True]},
        omissions=(.05,.05),gap_prob=.1,bank_time=np.array([5,12,100,400]),
        pair_delay_keys=np.array([1,6]),pair_delay_values=np.array([0.,100.]),
        delay_probability=.1,delay_values=np.array([100.,200.]),noise=np.arange(-2,3),correction=5.,
        pair_type_keys=np.array([1,6]),pair_type_values=np.array([True,False]),pcovered=.3,zones=np.array([0,1]),
        levels=np.array([2.,3.]),bank_mu=np.zeros(4),rates=np.array([1.,1.2]),
        amount=dict(sender_factor_log10=1.,receiver_factor_log10=1.,spread_log10=.7,p15=.1,prest=.1,pwhole=.1,
                    other_digits=np.array([2.,3.]),other_weights=np.array([.5,.5])),
        label_rates={'DUPLICATE_PAYMENT':.02,'ROMANCE_SCAM':.04,'CEO_SCAM':.01,
                     'ACCOUNT_REPLACEMENT_SCAM':.01,'FAT_FINGER_MISTAKE':.01,'CUSTOMER_RECALL':.01},
        duplicate_sizes=np.arange(2,6),duplicate_size_p=np.ones(4)/4,
        romance_sizes=np.arange(2,9),romance_size_p=np.ones(7)/7,
        typo_k=np.array([-2,1,2,3,4]),typo_p=np.ones(5)/5,structured_probability=(.5,.5))


class SamplingTests(unittest.TestCase):
    def test_invalid_probability_mass_rejected(self):
        for values in [[],[0,0],[-1,2],[np.nan,1]]:
            with self.assertRaises(ValueError):probabilities(values)

    def test_sparse_conditional_sampler_preserves_each_distribution(self):
        sampler=RaggedAlias({0:([10,20],[1,3]),1:([30],[1])},([99],[1]))
        rng=np.random.default_rng(8);a=sampler.draw(np.zeros(100_000,dtype=int),rng)
        self.assertAlmostEqual(np.mean(a==20),.75,delta=.006)
        self.assertTrue((sampler.draw(np.ones(1000,dtype=int),rng)==30).all())

    def test_sparse_lookup_does_not_assign_nearest_unseen_pair(self):
        result=sparse_lookup(np.array([2,10]),np.array([20,100]),np.array([0,2,5,10,20]),-1)
        np.testing.assert_array_equal(result,[-1,20,-1,100,-1])

    def test_unseen_joint_condition_uses_explicit_fallback(self):
        sampler=ConditionalAlias([5,99],{5:([1],[1]),99:([2],[1])},([3],[1]))
        np.testing.assert_array_equal(sampler.draw([0,5,6,99,100],np.random.default_rng(7)),[3,1,3,2,3])

    def test_stable_integer_mixing(self):
        a=np.array([0,1,2,2**63],dtype=np.uint64)
        np.testing.assert_array_equal(mix64(a),mix64(a.copy()))
        self.assertEqual(len(np.unique(mix64(a))),len(a))


class FullSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=toy_model()
        cls.frame=PaymentGenerator(cls.model,2026,10_000).chunk(10_000,0)
        cls.con=duckdb.connect();cls.con.register('chunk_frame',cls.frame)
        cls.con.execute('CREATE VIEW rendered AS '+rendered_select())

    @classmethod
    def tearDownClass(cls):cls.con.close()

    def test_seed_reproduces_all_generated_columns(self):
        other=PaymentGenerator(self.model,2026,10_000).chunk(10_000,0)
        pd.testing.assert_frame_equal(self.frame,other)

    def test_all_21_columns_and_route_invariants(self):
        columns=[r[0] for r in self.con.execute('DESCRIBE SELECT '+','.join(COLUMNS)+' FROM rendered').fetchall()]
        self.assertEqual(columns,COLUMNS)
        bad=self.con.execute("""SELECT count(*) FROM rendered WHERE
            PARTICIPANT_COUNT<>len(string_split(replace(BIC8_PATH,';...',''),';')) OR
            (CONTINUITY_QFLAG='N')<>contains(BIC8_PATH,'...') OR
            (TRANSACTION_TYPE_CODE='Direct')<>(PARTICIPANT_COUNT=2) OR
            NOT isfinite(USD_AMOUNT) OR USD_AMOUNT<=0 OR TOTAL_DURATION<0""").fetchone()[0]
        self.assertEqual(bad,0)

    def test_account_attributes_and_token_patterns_are_consistent(self):
        for side in ['ORDERING','BENEFICIARY']:
            conflicts=self.con.execute(f"""SELECT count(*) FROM (SELECT {side}_ACCOUNT FROM rendered GROUP BY 1
                HAVING count(DISTINCT {side}_TYPE)>1 OR count(DISTINCT regexp_extract({side}_TOKENS,'<country_code:([A-Z]{{2}})>',1))>1)""").fetchone()[0]
            self.assertEqual(conflicts,0)
            bad=self.con.execute(f"""SELECT count(*) FROM rendered WHERE
                regexp_extract({side}_TOKENS,'^/<chr:([^<>]*)>',1)<>regexp_replace(substr({side}_ACCOUNT,7),'[0-9]','9','g') OR
                list_max(list_transform(string_split({side}_DETAILS,chr(10)),lambda x:length(x)))>35""").fetchone()[0]
            self.assertEqual(bad,0)

    def test_conversion_checker_detects_corrupted_counts(self):
        self.assertEqual(conversion_errors(self.con,{'US':0,'GB':1},'rendered'),0)
        self.con.execute('CREATE OR REPLACE TEMP VIEW broken AS SELECT BIC8_PATH,CURRENCY_CONVERSION_COUNT+1 AS CURRENCY_CONVERSION_COUNT FROM rendered')
        self.assertEqual(conversion_errors(self.con,{'US':0,'GB':1},'broken'),len(self.frame))

    def test_injected_sequences_keep_their_joint_signatures(self):
        counts=dict(self.con.execute('SELECT ANOMALY_TYPE,count(*) FROM rendered GROUP BY 1').fetchall())
        self.assertGreater(counts['ROMANCE_SCAM'],0);self.assertGreater(counts['DUPLICATE_PAYMENT'],0)
        for kind,maximum in [('ROMANCE_SCAM',8),('DUPLICATE_PAYMENT',5)]:
            amount_check=' OR count(DISTINCT USD_AMOUNT)<>1' if kind=='DUPLICATE_PAYMENT' else ''
            errors=self.con.execute(f"""SELECT count(*) FROM (SELECT ORDERING_ACCOUNT,BENEFICIARY_ACCOUNT FROM rendered WHERE ANOMALY_TYPE='{kind}'
                GROUP BY 1,2 HAVING count(*) NOT BETWEEN 2 AND {maximum} OR count(DISTINCT (CURRENCY_CODE,BIC8_PATH,TOTAL_DURATION))<>1
                OR max(EPOCH_SECONDS)-min(EPOCH_SECONDS)>7200 {amount_check})""").fetchone()[0]
            self.assertEqual(errors,0)
        self.assertEqual(self.con.execute("SELECT count(*) FROM rendered WHERE (ANOMALY_TYPE='ROMANCE_SCAM' AND ORDERING_TYPE<>'C') OR (ANOMALY_TYPE='CEO_SCAM' AND ORDERING_TYPE<>'B')").fetchone()[0],0)


if __name__=='__main__':unittest.main()
