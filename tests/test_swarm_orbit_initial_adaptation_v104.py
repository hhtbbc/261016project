from types import SimpleNamespace
from unittest import TestCase

import numpy as np

from orbit.historical_initial_adaptation import FIT,HOLDOUT,adapt,central_position_jacobian
from orbit.rk45_propagator import propagate
from orbit.two_body import EARTH_MU,two_body_rhs


class AdaptationTest(TestCase):
    def test_future_and_holdout_rejected_before_integrator(self):
        bogus=lambda *args: self.fail('Invalid window reached optimizer')
        with self.assertRaises(ValueError):
            adapt(np.r_[FIT,HOLDOUT],np.ones((len(FIT)+len(HOLDOUT),6)),bogus,bogus)
        with self.assertRaises(ValueError):
            adapt(FIT+5400,np.ones((len(FIT),6)),bogus,bogus)

    def test_known_history_state_recovered_by_bounded_update(self):
        t=(FIT-FIT[0]).astype(float)
        state=np.array([6500000.,0.,0.,0.,7500.,0.])
        jac=np.vstack([np.column_stack((np.eye(3),seconds*np.eye(3))) for seconds in t])
        def fake_arc(x,grid):
            np.testing.assert_array_equal(grid,FIT)
            # Synthetic constant velocity plus a fixed 20 m bias in x.
            positions=(jac@x).reshape(-1,3)+[20.,0.,0.]
            positions[0]=x[:3]+[20.,0.,0.]
            return SimpleNamespace(states=np.column_stack((positions,np.tile(x[3:],(len(t),1)))),
                                   dense_solution=None)
        reference=fake_arc(state,FIT).states.copy()
        adapted,original,improved,trace,status=adapt(FIT,reference,fake_arc,lambda *_:jac)
        np.testing.assert_allclose(adapted,state,atol=1e-6)
        np.testing.assert_allclose(improved.states,reference,atol=1e-6)
        self.assertTrue(trace[0]['accepted'])
        self.assertEqual(status,'SMALL_UPDATE')

    def test_central_stm_has_correct_position_velocity_units(self):
        grid=np.arange(0,121,60)
        r=np.array([6900000.,0,0])
        v=np.array([0.,7500.,100.])
        arc=propagate(two_body_rhs,r,v,(0,120),grid)
        jac=central_position_jacobian(arc.dense_solution,grid,EARTH_MU)
        np.testing.assert_allclose(jac[:3],np.column_stack((np.eye(3),np.zeros((3,3)))))
        delta=np.array([1,0,2,.01,.02,.0])
        moved=propagate(two_body_rhs,r+delta[:3],v+delta[3:],(0,120),grid)
        difference=(moved.states[:,:3]-arc.states[:,:3]).ravel()
        np.testing.assert_allclose(jac@delta,difference,atol=1e-5,rtol=1e-5)
