import unittest

import numpy as np

from additive_fidelity import duration
from supported_fidelity import route_hashes, supported_duration


class TimingTests(unittest.TestCase):
    def test_additive_time_follows_bank_role_and_directed_edges(self):
        model={'nb':3,'correction':2.,'supported_routes':{'noise':np.array([0.])},
            'additive_timing':{'bank':np.array([10.,20.,30.]),'middle':np.array([0.,4.,0.]),
                               'edge_keys':np.array([1,5]),'edge':np.array([7.,3.])}}
        path=np.array([[0,1,2],[0,1,-1],[2,1,0]])
        np.testing.assert_array_equal(duration(model,path,np.array([3,2,3]),np.arange(3),42),[72,37,62])

    def test_supported_aggregate_and_bounded_fallback(self):
        path=np.array([[0,1,-1],[1,0,-1]])
        self.assertEqual(route_hashes(path[:1])[0],route_hashes(np.array([[0,1]]))[0])
        self.assertNotEqual(*route_hashes(path))
        model={'supported_routes':{'keys':route_hashes(path[:1]),'center':np.array([20.]),'noise':np.array([0.])},
               'v7_duration':{2:(np.array([10.,30.]),np.array([20.,40.]))}}
        np.testing.assert_array_equal(supported_duration(model,path,np.array([2,2]),np.array([26,26]),np.arange(2),7),[20,28])



class ReceiverIdentityTests(unittest.TestCase):
    def test_new_affiliation_reuses_the_actual_account_number(self):
        from generation_refinements import account_representations
        from population_refinements import receiver_ids
        from synthetic_generator import ConditionalAlias
        from three_bank_routes import JointCounts
        from test_population_refinements import population_toy
        model=population_toy()
        roster=model['global_receiver']
        roster['sampler']=ConditionalAlias([0],{0:([1],[1.])},([-1],[1.]))
        roster['repeat_sampler']=roster['sampler']
        key=2*len(model['residence_names'])
        table=JointCounts(np.array([key]),np.array([1]),np.array([1]))
        model.update(additional_affiliations=table,supported_fit={'redirect_fraction_of_novelty':1.},
                     identity_fit={'canonical_selected_slot':True},top_receiver_transfer=(table,np.array([1]),np.zeros(2)))
        tags=np.arange(2,dtype=np.uint64)
        business=np.zeros(2,dtype=bool)
        ids,_,primary=receiver_ids(model,np.array([0,1]),business,np.zeros(2,dtype=int),tags,tags,7)
        self.assertEqual(ids.tolist(),[1,1])
        out,_,_=account_representations(model,ids,primary,business,np.array(['US','US']),1,7,tags)
        self.assertEqual(out[0],out[1])


class AffiliationEventTests(unittest.TestCase):
    def test_bank_pairing_preserves_country_type_and_observed_banks(self):
        from types import SimpleNamespace
        from generation_refinements import NEW_SLOT
        from receiver_affiliations import add_second_observations
        model={'bank_country':np.array([0,1]),'global_receiver':{'frequency':np.array([7,6])},
               'affiliation_fit':{'reference_rows':3,'pair_probability':1.},
               'affiliation_corridors':{(0,0,1):(np.array([0]),np.array([1]))}}
        gen=SimpleNamespace(m=model,seed=42,rows=3,seen_secondary=set(),top_receiver_slots=[],
                            affiliations_placed=0,affiliations_requested=0)
        ids=np.array([NEW_SLOT+12,1,1],dtype=np.uint64)
        banks=np.array([0,1,1]); primary=banks.copy()
        flags=add_second_observations(gen,ids,np.array([0,0,0]),primary,banks,np.zeros(3,dtype=bool),
                                      np.array(['','','CUSTOMER_RECALL']),np.arange(3))
        self.assertEqual(ids.tolist(),[NEW_SLOT+12,NEW_SLOT+12,1])
        self.assertEqual(banks.tolist(),[0,1,1])
        self.assertEqual(primary.tolist(),[0,0,1])
        self.assertEqual(flags.tolist(),[True,True,False])
        self.assertEqual(gen.affiliations_placed,1)


class CityContractTests(unittest.TestCase):
    def test_verified_long_city_and_corruption_controls(self):
        import duckdb
        from party_city_fidelity import unexplained_overlong_lines
        city='A'*34
        good='/123\n1/Example\n3/MY/'+city
        token='/<chr:999>\n1/<business:7>\n3/<country_code:MY>/<city:MY:34>'
        with duckdb.connect() as con:
            con.execute('CREATE TABLE t(ORDERING_DETAILS VARCHAR,ORDERING_TOKENS VARCHAR)')
            con.executemany('INSERT INTO t VALUES (?,?)',[(good,token),(good,token.replace(':34>',':33>')),
                (good.replace('3/MY/','3/GB/'),token),(good+'\nshort',token),
                (good.replace('1/Example','1/'+'B'*36),token),('/123\nplain\n3/MY/'+city,token)])
            self.assertEqual(unexplained_overlong_lines(con,'t','ORDERING',{'MY':[34]}),5)
