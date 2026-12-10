from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np
from netCDF4 import Dataset

from atmosphere.tiegcm_frozen_snapshot import ROOT, FrozenTiegcmSnapshot, trend_density
from atmosphere.tiegcm_density_provider import DATUM, TiegcmDensityProvider


class FrozenSnapshotTest(TestCase):
    def setUp(self):
        root = ROOT/'data/raw/swarm_3d_density_orbit_v100'
        self.temp = TemporaryDirectory(dir=root)
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'test.nc'
        with Dataset(self.path,'w') as ds:
            for variable,n in [('time',3),('ilev',2),('lat',3),('lon',4)]:
                ds.createDimension(variable,n)
            times=ds.createVariable('time','f8',('time',))
            times.units='seconds since 2023-03-22 17:50:00'
            times[:]=[0,600,1200]
            ds.createVariable('lat','f8',('lat',))[:]=[-80,0,80]
            ds.createVariable('lon','f8',('lon',))[:]=[0,90,180,270]
            for name,unit,base in [('ZG','cm',1e7),('DEN','g/cm3',1e-15)]:
                var=ds.createVariable(name,'f8',('time','ilev','lat','lon'))
                var.units=unit
                slope=2 if name=='ZG' else .25
                horizontal=np.ones((3,4)) if name=='ZG' else np.broadcast_to([1.,2.,3.,4.],(3,4))
                var[:]=np.array([base,base*slope])[None,:,None,None]*horizontal[None,None,:,:]
                if name=='DEN':
                    var[1]*=2

    def test_snapshot_poison_and_formal_external_gate(self):
        timestamp='2023-03-22T18:00:00'
        before=FrozenTiegcmSnapshot(self.path,1,timestamp)
        with Dataset(self.path,'a') as ds:
            for field in ('DEN','ZG'):
                ds[field][2]=np.nan
        after=FrozenTiegcmSnapshot(self.path,1,timestamp)
        r0=before.query_native(timestamp,20,45,150000,datum=DATUM)
        r1=after.query_native('2023-03-23T00:00:00',20,45,150000,datum=DATUM)
        self.assertEqual(r0,r1)
        self.assertAlmostEqual(r0.rho_kg_m3/1e-12,1.5)
        self.assertEqual(after.query_external(None).reason,'EXTERNAL_DATUM_UNVERIFIED')
        with self.assertRaises(ValueError):
            FrozenTiegcmSnapshot(self.path,2,timestamp)

    def test_trend_snapshot_pair_ignores_poison_and_rejects_bad_column(self):
        recent_utc = '2023-03-22T18:00:00'
        previous_utc = '2023-03-22T17:50:00'

        def forecast():
            values = [FrozenTiegcmSnapshot(self.path,index,utc)
                      .query_native(utc,20,45,150000,datum=DATUM).rho_kg_m3
                      for index,utc in ((1,recent_utc),(0,previous_utc))]
            return trend_density(*values,elapsed=1200)

        original = forecast()
        with Dataset(self.path,'a') as ds:
            ds['DEN'][2] = np.nan
            ds['ZG'][2] = np.nan
        self.assertEqual(original,forecast())
        with Dataset(self.path,'a') as ds:
            ds['DEN'][1,1,1,1] = 0.
        loaded = FrozenTiegcmSnapshot(self.path,1,recent_utc)
        self.assertEqual(loaded.query_native(recent_utc,20,45,150000,datum=DATUM).reason,
                         'INVALID_COLUMN')

    def test_matches_parent_at_single_epoch_and_continuity(self):
        # Supply the forecast-time neighbour only in this synthetic fixture.
        with Dataset(self.path,'a') as ds:
            ds.createVariable('year','i4',('time',))[:]=2023
            ds.createDimension('mcomp',3)
            ds.createVariable('mtime','i4',('time','mcomp'))[:]=[[81,17,50],[81,18,0],[81,18,10]]
        timestamp='2023-03-22T18:00:00'
        snapshot=FrozenTiegcmSnapshot(self.path,1,timestamp)
        with TiegcmDensityProvider([self.path],'test',start='2023-03-22T17:50:00',
                                  stop='2023-03-22T18:10:00') as provider:
            for longitude in (0.,89.,180.,359.9):
                native=provider.query_native(timestamp,17,longitude,160000,datum=DATUM)
                frozen=snapshot.query_native(timestamp,17,longitude,160000,datum=DATUM)
                np.testing.assert_allclose(native.rho_kg_m3,frozen.rho_kg_m3,rtol=1e-13)
        for boundary in (0.,90.,180.):
            left=snapshot.query_native(timestamp,-1e-7,boundary-1e-7,150000,datum=DATUM)
            right=snapshot.query_native(timestamp,1e-7,boundary+1e-7,150000,datum=DATUM)
            np.testing.assert_allclose(left.rho_kg_m3,right.rho_kg_m3,rtol=1e-7)
        self.assertEqual(snapshot.query_native(timestamp,0,0,250000,datum=DATUM).reason,'VERTICAL_OUTSIDE')

    def test_trend_formula_and_overflow_rejection(self):
        self.assertAlmostEqual(trend_density(4.,2.,1200.),16.)
        with self.assertRaises(ValueError):
            trend_density(4.,2.,1e9)
