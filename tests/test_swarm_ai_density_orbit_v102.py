from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from analyze_swarm_ai_density_orbit_v102 import compare
from prepare_swarm_ai_fields_v102 import AUTHOR_TIME, EPOCHS, AuthorSnapshot, read_fields, run
from atmosphere.fourcastden_density import FourCastDENDensity
from atmosphere.tiegcm_density_provider import DATUM


class V102Test(TestCase):
    def test_author_snapshot_frozen(self):
        lat,lon=np.array([-5.,5.]),np.array([0.,180.])
        den=np.full((29,2,2),1e-15)
        z=np.broadcast_to((1e7+np.arange(29)*1e6)[:,None,None],den.shape).copy()
        model=AuthorSnapshot(lat,lon,den,z)
        a=model.query_native(AUTHOR_TIME,0.,179.,190000.,datum=DATUM)
        b=model.query_native(run.END,0.,179.,190000.,datum=DATUM)
        self.assertTrue(a.valid)
        self.assertEqual(a,b)
        self.assertFalse(model.query_native(run.END,0.,179.,1e6,datum=DATUM).valid)

    def test_poisoned_author_future_truth_never_used_by_Direct(self):
        lat,lon=np.array([-5.,5.]),np.array([0.,180.])
        iv=np.arange(-7,7.01,.5)
        tn=np.full((2,28,2,2),700.)
        tl=np.full((2,1,2,2),180.)
        ti=np.concatenate((tl,tn[:,:27],tn[:,-1:]),axis=1)
        pressure=5e-4*np.exp(-iv)
        pressure[-1]=pressure[-2]
        rho=pressure[None,:,None,None]*20/(8.314e7*ti)
        ph=np.zeros((1,2,171,2,2))
        ph[0,:,:28]=tn
        ph[0,:,113:142]=np.broadcast_to((9600000+np.arange(29)*200000)[None,:,None,None],rho.shape)
        ph[0,:,142:171]=rho
        with TemporaryDirectory(dir=run.RAW) as folder:
            cache=Path(folder)/'direct.npz'
            np.savez(cache,pred=ph,means=np.zeros((171,1,1)),stds=np.ones((171,1,1)))
            author=Path(folder)/'future.npz'
            def reconstruct(truth):
                np.savez(author,TLBC=tl[1],f107d=[120.],f107a=[150.],Kp=[2.],
                         DEN=np.full((29,2,2),truth),ZG=np.full((29,2,2),truth))
                aux=read_fields(author,('TLBC','f107d','f107a','Kp'))
                return FourCastDENDensity.from_saved(cache,expected_sha256=run.prior.sha(cache),model='Direct',
                    epochs=EPOCHS[:2],lat=lat,lon=lon,ilev=iv,tlbc=np.stack((tl[0],aux['TLBC'])))
            original,poisoned=reconstruct(1.),reconstruct(np.nan)
            np.testing.assert_array_equal(original.rho,poisoned.rho)
            np.testing.assert_array_equal(original.height,poisoned.height)
            np.testing.assert_array_equal(original.valid,poisoned.valid)

    def test_paired_gain_can_have_opposite_signs(self):
        orbit=[dict(method=m,hours=6,RMS_m=r,terminal_m=r,A_RMS_m=r)
               for m,r in [('D',100.),('E',90.)]]
        density=[dict(method=m,hours=6,mask='common',RMSE=r,log_RMS=r)
                 for m,r in [('D',1.),('E',2.)]]
        row=compare(orbit,density)[0]
        self.assertEqual(row['position_gain_pct'],10.)
        self.assertEqual(row['density_RMSE_gain_pct'],-100.)
