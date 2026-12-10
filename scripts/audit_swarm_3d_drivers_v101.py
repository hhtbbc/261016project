"""Audit archived driver dependencies at the frozen V101 origin."""
from datetime import date, datetime, timedelta, timezone

import numpy as np
from netCDF4 import Dataset, num2date

from atmosphere.tiegcm_drivers import GpiDriver
from atmosphere.msis_density_provider import FrozenGfzDrivers
import run_swarm_3d_density_orbit_v101 as run
from astropy.time import Time

GPI = run.ROOT/'data/processed/tiegcm2023/gpi_20230312_20230325.nc'
GPI_SHA256 = '60fa18244fcdbd8b1bb5300bda86cde68abcca9a9152539bcdc5fc30377aa9f6'
S7_DAY = 2023080
S7_SECONDS = 6*3600+50*60
RELEASE = 'AVAILABILITY_UNVERIFIED'


def iso(value):
    return value.isoformat()


def daily_window(day):
    return [iso(day-timedelta(days=40)),iso(day+timedelta(days=40))]


def msis_receipt():
    target = datetime.fromisoformat(run.T0).replace(tzinfo=timezone.utc)
    record = FrozenGfzDrivers(run.prior.GFZ).at(Time(target))
    values = [record.f107_previous_day,record.f107a_centered81,*record.ap]
    np.testing.assert_allclose(values,[156.1,160.79135802469133,6,6,4,9,9,10.75,8.5],rtol=0,atol=1e-12)
    bucket = target.replace(hour=6,minute=0,second=0)
    return dict(status=['RETROSPECTIVE_ONLY','HINDCAST',RELEASE], available_at_origin_verified=False,
        model='NRLMSISE-00 / pymsis version 0; same implementation as V100',
        vector=dict(f107_previous_day=values[0], f107a_centered81=values[1], ap=values[2:]),
        GFZ_path=str(run.prior.GFZ.relative_to(run.ROOT)),GFZ_SHA256=run.prior.sha(run.prior.GFZ),
        previous_F107_date=iso(target.date()-timedelta(days=1)),previous_F107_release=RELEASE,
        centered_F107A_dates_inclusive=daily_window(target.date()),centered_F107A_has_future=True,
        daily_Ap_utc_interval=[iso(target.replace(hour=0,minute=0,second=0)),
                              iso(target.replace(hour=0,minute=0,second=0)+timedelta(days=1))],
        current_Ap_bucket_utc=[iso(bucket),iso(bucket+timedelta(hours=3))],
        completed_lag_ap_offsets_hours=[3,6,9,list(range(12,34,3)),list(range(36,58,3))],
        per_bucket_release_verified=False, frozen_all_21600_s=True,
        release_evidence='experiments/thermosphere_historical_geomagnetic_features_v70/availability_receipt.json')


def gpi_receipt():
    run.v98.v96.verify(GPI,GPI_SHA256)
    driver = GpiDriver(GPI)
    expected = driver.at(S7_DAY,S7_SECONDS)
    with Dataset(run.NC) as nc:
        for name,unit in [('DEN','g/cm3'),('ZG','cm')]:
            if nc[name].dimensions!=('time','ilev','lat','lon') or nc[name].units!=unit:
                raise ValueError('Unexpected model terrain grid contract')
        i=16
        if list(nc['mtime'][i])!=[80,6,50] or nc['year'][i]!=2023:
            raise ValueError('Model time coordinates disagree')
        actual = num2date(nc['time'][i],nc['time'].units,
                          only_use_cftime_datetimes=False,only_use_python_datetimes=True)
        if abs((Time(actual)-Time(run.SNAPSHOT,scale='utc')).sec)>1e-6:
            raise ValueError('NetCDF UTC mismatch')
        stored={name:float(nc[name][i]) for name in expected}
        vertical=dict(dimensions=list(nc['DEN'].dimensions),shape=list(nc['DEN'].shape),
                      DEN_units=nc['DEN'].units,ZG_units=nc['ZG'].units,ilev_formula=nc['ilev'].formula)
        marker={name:float(nc[name].missing_value) for name in ('DEN','ZG')}
    np.testing.assert_allclose(list(stored.values()),list(expected.values()),atol=1e-10,rtol=0)
    day=date(2023,3,21)
    idx=int(np.flatnonzero(driver.days==S7_DAY)[0])
    nodes = [day+timedelta(days=n) for n in (-2,-1,0,1)]
    return dict(status=['RETROSPECTIVE_ONLY','HINDCAST',RELEASE],available_at_origin_verified=False,
        GPI=str(GPI.relative_to(run.ROOT)),GPI_SHA256=GPI_SHA256,snapshot_utc=run.SNAPSHOT,
        NetCDF_record=16,record_17_utc='2023-03-21T07:00:00',future_DEN_ZG_records_used=0,
        stored_at_snapshot=stored,reproduced_at_snapshot=expected,vertical_grid=vertical,
        NetCDF_missing_markers=marker,
        solar_noon_interpolation_nodes=[dict(noon_utc=iso(n)+'T12:00:00Z',f107d=float(driver.f107d[idx-2+j]),
             f107a=float(driver.f107a[idx-2+j]),centered_dates_inclusive=daily_window(n))
             for j,n in enumerate(nodes)],
        solar_interpolation='TIE-GCM gpi.F timeterp cubic before noon; uses March21 and March22 noon nodes',
        Kp_nodes=[dict(start_utc='2023-03-21T03:00:00Z',end_utc='2023-03-21T06:00:00Z',
                       center_utc='2023-03-21T04:30:00Z',Kp=float(driver.kp[idx,1])),
                  dict(start_utc='2023-03-21T06:00:00Z',end_utc='2023-03-21T09:00:00Z',
                       center_utc='2023-03-21T07:30:00Z',Kp=float(driver.kp[idx,2]))],
        Kp_interpolation='Linear at bucket centers; 06–09 bucket remains open at both 06:50 and 06:59:52',
        POWER_CTPOTEN='Derived from interpolated Kp by util.F',
        source_audit='logs/tiegcm2023_driver_audit.json',per_bucket_release_verified=False)


if __name__=='__main__':
    run.prior.dump(run.EX/'driver_availability.json',dict(NRLMSISE00=msis_receipt(),S7=gpi_receipt()))
