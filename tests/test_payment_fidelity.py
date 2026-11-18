import unittest

import numpy as np

from payment_fidelity import (calendar_weights, calibrate_duration, fit_currency, fit_curves,
                              route_currency, simulated_rates, event_times)


class PaymentFidelityTests(unittest.TestCase):
    def test_currency_transfer_preserves_feasibility_and_unmapped_routes(self):
        # For the same four-bank topology, make both an intermediate currency
        # and a truly off-route currency underrepresented in the parent.
        n=4000
        path=np.tile([0,1,2,2],(n,1))
        model={'currency_names':list('ABCD'),'currency_home_v4':np.array([0,1,2,-1]),
               'bank_country':np.arange(4)}
        source=np.zeros((3*4*4,4,4),dtype=int)
        baseline=source.copy()
        key=2*4*4+3
        source[key,1,1]=4000
        source[key,2,2]=4000
        source[key,3,3]=2000
        baseline[key,0,0]=10000
        model['v7_currency']=fit_currency(source,baseline)
        args=(np.full(n,4),np.zeros(n,dtype=int),np.arange(n),7)
        draws=route_currency(model,path,*args)
        self.assertEqual(set(draws),{0,1,2,3})
        np.testing.assert_array_equal(draws,route_currency(model,path,*args))
        self.assertLess(abs((draws==2).mean()-.4),.035)
        path[:,0]=3
        np.testing.assert_array_equal(route_currency(model,path,*args),args[1])

    def test_duration_transport_keeps_order_positivity_and_tail_slope(self):
        curves=fit_curves({2:[1,2,2,7,30]},{2:[1,3,3,8,20]})
        result=calibrate_duration(np.array([1,3,8,20,100,43]),np.array([2,2,2,2,2,3]),curves)
        np.testing.assert_array_equal(result,[1,2,7,30,110,43])

    def test_calendar_distinguishes_supplied_total_and_unknown_future(self):
        parent=np.array([.15,.35,.2,.3])
        days=np.arange(4)
        args=(np.array([20,40]),days,2,parent)
        free=calendar_weights(*args)
        known=calendar_weights(*args,window_total=100)
        self.assertAlmostEqual(free[:2].sum(),.5)
        self.assertAlmostEqual(known[:2].sum(),.6)
        self.assertAlmostEqual(known[0],.2)
        self.assertAlmostEqual(known[2]/known[3],2/3)
        with self.assertRaises(ValueError):
            calendar_weights(*args,window_total=59)

    def test_future_fx_is_coherent_and_source_history_is_preserved(self):
        history=np.arange(24).reshape(12,2)+1
        table=simulated_rates(history,36,42)
        np.testing.assert_array_equal(table[:12],history)
        np.testing.assert_array_equal(table,simulated_rates(history,36,42))
        self.assertTrue(set(map(tuple,table[12:])).issubset(set(map(tuple,history))))
        self.assertEqual((table[12:19]==table[12]+np.arange(7)[:,None]*2).all(),True)

    def test_groups_keep_distinct_ordered_times_inside_two_hours(self):
        timestamps=np.array([300,400,500,600,700])
        tags=np.repeat(7,len(timestamps))
        event_times(timestamps,np.arange(5),'DUPLICATE_PAYMENT',
                    {'v7_event_gaps':{('DUPLICATE_PAYMENT',5):np.full(101,4000)}},tags,7,20000)
        self.assertEqual(timestamps[0],300)
        self.assertTrue(np.all(np.diff(timestamps)>0))
        self.assertLess(timestamps[-1]-timestamps[0],7200)

