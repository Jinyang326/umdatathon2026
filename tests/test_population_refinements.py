import unittest
import json
import pickle
from pathlib import Path
import subprocess
import sys
import tempfile

import duckdb
import numpy as np
import pandas as pd

from generation_refinements import account_representations
from population_refinements import calendar_probabilities,fit_population,receiver_ids
from synthetic_generator import ConditionalAlias,PaymentGenerator,duplicate_group_errors,rendered_select
from test_generation_refinements import refined_toy


def population_toy():
    m=refined_toy()
    def alias(tables):return ConditionalAlias(tables,tables,([-1],[1.]))
    m['global_sender']={'sampler':alias({k:([k%2],[1.]) for k in range(8)})}
    m['global_receiver']={'sampler':alias({k:([(k%2)*2+(k//2)%2],[1.]) for k in range(16)}),
        'bank':np.zeros(4,dtype=np.int32),'residence':np.array([0,0,1,1],dtype=np.int32)}
    m['global_payee_preference']=.5;m['payee_anchor_count']=2
    return m


class PopulationTests(unittest.TestCase):
    def test_refinement_rejects_a_model_from_another_source(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);work=p/'work';base=p/'base';work.mkdir();base.mkdir()
            duckdb.connect(str(work/'source_profiles.duckdb')).close()
            (work/'source_identity.json').write_text(json.dumps({'sha256':'different'}))
            (base/'model.pkl').write_bytes(pickle.dumps({'source_sha256':'original'}))
            cli=Path(__file__).resolve().parents[1]/'scripts/regenerate_dataset.py'
            result=subprocess.run([sys.executable,str(cli),'refine','--population','--work',str(work),'--base-model',str(base),'--output',str(p/'out')],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('different source datasets',result.stderr)
            self.assertFalse((p/'out').exists())

    def test_identity_survives_changed_receiver_bank(self):
        m=population_toy()
        rid,ri,bank=receiver_ids(m,np.array([0,1]),np.zeros(2,dtype=bool),np.zeros(2,dtype=int),
                                 np.array([3,3],dtype=np.uint64),np.arange(2,dtype=np.uint64),2026,0)
        self.assertEqual(rid[0],rid[1]);self.assertEqual(bank.tolist(),[0,0])
        account,_,_=account_representations(m,rid,bank,np.zeros(2,dtype=bool),np.array(['US','US']),1,2026,np.arange(2,dtype=np.uint64))
        self.assertEqual(account[0],account[1])

    def test_unseen_context_keeps_new_actor_separate(self):
        m=population_toy();m['global_receiver']['sampler']=ConditionalAlias([0],{0:([0],[1.])},([-1],[1.]))
        rid,ri,bank=receiver_ids(m,np.array([0,1,1]),np.zeros(3,dtype=bool),np.zeros(3,dtype=int),
            np.ones(3,dtype=np.uint64),np.arange(3,dtype=np.uint64),2026,0)
        self.assertEqual(len(set(rid)),3);self.assertEqual(ri.tolist(),[0,0,0])
        self.assertEqual(bank.tolist(),[0,1,1])

    def test_preferred_actor_stable_for_same_event(self):
        m=population_toy();n=100
        a=receiver_ids(m,np.zeros(n,dtype=int),np.zeros(n,dtype=bool),np.zeros(n,dtype=int),
                       np.ones(n,dtype=np.uint64),np.zeros(n,dtype=np.uint64),42,1)[0]
        self.assertEqual(len(set(a)),1)

    def test_novelty_is_not_turned_into_a_recurring_anchor(self):
        m=population_toy();m['global_receiver']['sampling_tail_probability']=1.
        n=100
        a=receiver_ids(m,np.zeros(n,dtype=int),np.zeros(n,dtype=bool),np.zeros(n,dtype=int),
                       np.ones(n,dtype=np.uint64),np.arange(n,dtype=np.uint64),42,1)[0]
        self.assertEqual(len(set(a)),n)

    def test_singleton_retention_reweights_finite_profile_mixture(self):
        from population_refinements import draw_roster
        n=20000
        roster={'sampler':ConditionalAlias([0],{0:([0,1],[.5,.5])},([-1],[1.])),
                'repeat_sampler':ConditionalAlias([0],{0:([1],[1.])},([-1],[1.])),
                'frequency':np.array([1,20]),'singleton_mass_keys':np.array([0]),'singleton_mass':np.array([.5]),
                'singleton_retention':.05}
        draws=draw_roster(roster,np.zeros(n,dtype=int),np.arange(n,dtype=np.uint64),2026)
        self.assertAlmostEqual(float((draws==0).mean()),.05/1.05,delta=.01)

    def test_no_future_rows_can_enter_population_fit(self):
        c=duckdb.connect();c.execute('CREATE TABLE train(es BIGINT)');c.execute('INSERT INTO train VALUES (1688169600)')
        with self.assertRaises(AssertionError):fit_population(c,{})
        c.close()

    def test_calendar_is_reproducible_and_keeps_week_intensity(self):
        days=np.arange(19478,19499)
        calendar={'weeks':np.array([2783]),'levels':np.array([2.]),'weekday_shape':np.ones(7),
                  'predictive_levels':np.array([1.,3.]),'selected_point_model':'stationary'}
        a,levels=calendar_probabilities(calendar,days,int(days[0])*86400,42)
        b,other=calendar_probabilities(calendar,days,int(days[0])*86400,42)
        np.testing.assert_array_equal(a,b);self.assertEqual(levels,other)
        self.assertAlmostEqual(float(a.sum()),1.)
        for week in np.unique((days+3)//7):
            np.testing.assert_allclose(a[(days+3)//7==week],a[(days+3)//7==week][0])

    def test_two_chunks_preserve_actor_attributes_and_event_groups(self):
        m=population_toy();g=PaymentGenerator(m,2026,20000)
        df=pd.concat([g.chunk(10000,0),g.chunk(10000,10000)],ignore_index=True)
        c=duckdb.connect();c.register('chunk_frame',df);c.execute('CREATE VIEW rendered AS '+rendered_select())
        self.assertEqual(duplicate_group_errors(c,'rendered'),0)
        for side in ['ORDERING','BENEFICIARY']:
            bad=c.execute(f"""SELECT count(*) FROM (SELECT {side}_ACCOUNT FROM rendered GROUP BY 1
                HAVING count(DISTINCT {side}_TYPE)>1 OR count(DISTINCT regexp_extract({side}_TOKENS,'<country_code:([A-Z]{{2}})>',1))>1)""").fetchone()[0]
            self.assertEqual(bad,0)
        dup=df[df.label.eq('DUPLICATE_PAYMENT')].groupby('event_tag')
        self.assertTrue(dup.size().between(2,5).all())
        for field in ['sacc','racc','amt','cur','route','dur']:self.assertTrue(dup[field].nunique().eq(1).all())
        c.close()


if __name__=='__main__':unittest.main()
