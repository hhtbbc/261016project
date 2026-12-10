"""Offline force scenarios on frozen B0 tracks, with no orbit propagations."""
from pathlib import Path

import astropy.units as u
from astropy.constants import au,c,L_sun,R_sun
from astropy.time import Time,TimeDelta
import cdflib
import numpy as np

from analyze_swarm_density_orbit_replay_v97 import hill_response
from evaluation.orbit_metrics import rac_errors
from orbit.drag import EarthFixedFrame,drag_acceleration
from orbit.force_budget_estimates import schwarzschild_monopole,spherical_shadow_class
from orbit.gravity_degree40 import Degree40EarthGravity
from orbit.j2 import j2_acceleration,terrestrial_z_in_gcrs
from orbit.spherical_harmonics_gravity import GM,RADIUS_M
from orbit.swarm_force_inputs import cdf_epoch_utc64
from orbit.third_body_gravity import ThirdBodyGravity
import run_swarm_orbit_initial_adaptation_v104 as run

prior=run.prior


def mass_and_thrust(date,times):
    if date!='2023-01-04':
        return None,dict(date=date,mass_status='NOT_AVAILABLE',actual_thrust='UNKNOWN',
                         reason='No qualified local March24 SC_ADYN; March21–23 not substituted')
    root=run.ROOT/'data/raw/swarm_physical_force_readiness_v1/extracted'
    path=next(root.glob('*SC_ADYN*20230104*0601_MDR_SC_DYN.cdf'))
    expected='b07c7b523fcd5118d7edf6d329a5ccf17dfe9209376415d77ad78eb4127593b4'
    run.v98.v96.verify(path,expected)
    with cdflib.CDF(path) as data:
        if (data.globalattsget()['File_Version']!=['0601']
                or data.varinq('Timestamp').Data_Type_Description!='CDF_EPOCH'
                or data.varattsget('m_SC')['UNITS']!='kg'
                or data.varattsget('f_thr')['UNITS']!='mN' or data.varattsget('dt_thr')['UNITS']!='s'):
            raise ValueError('SC_ADYN identity or unit mismatch')
        source_time=cdf_epoch_utc64(data.varget('Timestamp'))
        t=times.utc.to_value('datetime64').astype('datetime64[ns]')
        indices=np.searchsorted(source_time,t,side='right')-1
        if np.any(indices<0):
            raise ValueError('SC_ADYN beginning outside coverage')
        age=((t-source_time[indices])/np.timedelta64(1,'s')).astype(float)
        if np.any((age>1.1)|(age<0)):
            raise ValueError('SC_ADYN data gap in output interval')
        left,right=np.searchsorted(source_time,t[[0,-1]],side='left')
        bounds=dict(startrec=int(indices[0]),endrec=int(right))
        values=data.varget('m_SC',**bounds)
        state_mass=values[indices-indices[0]]
        dt=data.varget('dt_thr',startrec=int(left),endrec=int(right-1))
        thr=data.varget('f_thr',startrec=int(left),endrec=int(right-1))
        if not np.isfinite(state_mass).all() or not (state_mass>0).all():
            raise ValueError('Invalid SC_ADYN mass')
    return state_mass,dict(date=date,mass_status='PARTIAL_OBSERVED_0601',path=str(path.relative_to(run.ROOT)),
        sha256=expected,latest_past_matching=True,age_min_s=float(age.min()),age_max_s=float(age.max()),
        matched_points=len(t),mass_range_kg=[float(state_mass.min()),float(state_mass.max())],
        force_fraction_from_mass_only=[float((400/state_mass-1).min()),float((400/state_mass-1).max())],
        nonzero_on_time_rows=int(np.count_nonzero(np.any(dt>0,axis=1))),
        nonzero_nominal_force_rows=int(np.count_nonzero(np.any(thr!=0,axis=1))),
        thrust_evidence_rows=len(dt),thrust_statistics_scope='1Hz product rows within six-hour UTC window',
        actual_thrust='UNKNOWN; nominal f_thr and dt_thr alone do not identify calibrated net force',
        actual_Cd_and_area='UNKNOWN',range_is_uncertainty=False)


def summarize(date,label,forces,basis_position,basis_velocity,seconds):
    mag=np.linalg.norm(forces,axis=1)
    rac=rac_errors(forces,basis_position,basis_velocity)
    radius=np.linalg.norm(basis_position,axis=1)
    n=float(np.sqrt(GM/np.mean(radius)**3))
    dr,_=hill_response(seconds,rac,n)
    return dict(date=date,scenario=label,median_m_s2=np.median(mag),RMS_m_s2=np.sqrt(np.mean(mag**2)),
        P95_m_s2=np.percentile(mag,95),max_m_s2=mag.max(),
        R_RMS_m_s2=np.sqrt(np.mean(rac[:,0]**2)),A_RMS_m_s2=np.sqrt(np.mean(rac[:,1]**2)),
        C_RMS_m_s2=np.sqrt(np.mean(rac[:,2]**2)),
        end_Hill_A_m=dr[-1,1],RMS_Hill_position_m=np.sqrt(np.mean(np.sum(dr**2,axis=1))))


def budgets(date):
    origin=run.source_origin(date)
    _,raw=run.sources(date)
    track=raw/'full_B.npz'
    prior_sha=prior.read_json(track.with_suffix('.json'))['trajectory_SHA256']
    run.v98.v96.verify(track,prior_sha)
    with np.load(track,allow_pickle=False) as data:
        sec,states,samples=data['seconds'],data['states'],data['drag']
    np.testing.assert_array_equal(sec,samples[:,0])
    epoch=Time(origin['t0'],scale='utc')
    times=epoch+TimeDelta(sec,format='sec')
    mass,mass_info=mass_and_thrust(date,times)
    r,v=states[:,:3],states[:,3:]
    frame=EarthFixedFrame(epoch)
    bodies=ThirdBodyGravity(epoch,21600)
    axes=terrestrial_z_in_gcrs(times)
    model20,model40=Degree40EarthGravity(20),Degree40EarthGravity(40)
    pressure=float((L_sun/(4*np.pi*au**2*c)).to_value(u.N/u.m**2))
    vectors={label:[] for label in ('drag_nominal','SRP_high_scenario','solid_tide_k2_0.3',
             'Schwarzschild_monopole','delta_Cbar20_1e-10','static40_minus20')}
    if mass is not None:
        vectors['mass_only_delta']=[]
    shadows={}
    for i,t in enumerate(sec):
        _,re,ve,Q=frame.state_to_itrs(t,r[i],v[i])
        rho=samples[i,1]
        drag=Q.T@drag_acceleration(rho,2.2,1.,400.,ve)
        np.testing.assert_allclose(np.linalg.norm(drag),samples[i,2],rtol=1e-11)
        vectors['drag_nominal'].append(drag)
        if mass is not None:
            vectors['mass_only_delta'].append((400./mass[i]-1.)*drag)
        positions=bodies.positions(t)
        shadow,_,hi=spherical_shadow_class(r[i],positions['sun'],RADIUS_M,float(R_sun.value))
        shadows[shadow]=shadows.get(shadow,0)+1
        away=r[i]-positions['sun']
        distance=np.linalg.norm(away)
        vectors['SRP_high_scenario'].append(hi*pressure*(float(au.value)/distance)**2*(2.*2./400.)*away/distance)
        tide=np.zeros(3)
        for body,R in positions.items():
            norm=np.linalg.norm(R)
            j2=-.3*bodies.mu[body]/GM*(RADIUS_M/norm)**3
            tide+=j2_acceleration(r[i],axis=R/norm,mu=GM,radius_m=RADIUS_M,j2=j2)
        vectors['solid_tide_k2_0.3'].append(tide)
        vectors['Schwarzschild_monopole'].append(schwarzschild_monopole(r[i],v[i],GM))
        vectors['delta_Cbar20_1e-10'].append(j2_acceleration(r[i],axis=axes[i],mu=GM,
                                                            radius_m=RADIUS_M,j2=-np.sqrt(5)*1e-10))
        vectors['static40_minus20'].append(Q.T@(model40.acceleration_itrs(re)-model20.acceleration_itrs(re)))
    drag=np.asarray(vectors['drag_nominal'])
    for scale in (.5,1.,1.5):
        vectors[f'drag_delta_CdAm_scale_{scale:g}']=(scale-1)*drag
    result=[summarize(date,key,np.asarray(value),r,v,sec) for key,value in vectors.items()]
    receipt=dict(trajectory=str(track.relative_to(run.ROOT)),trajectory_sha256=prior_sha,shadow_counts=shadows,
        SRP='Scenario 2m², Cr=2, m=400; fully lit at penumbra end of range; not spacecraft upper bound',
        tides='Isotropic k2=0.3 degree-two scenario; no ocean/pole tides or phase corrections',
        static='40 minus 20 same EGM2008 at frozen states; above 40 unavailable',
        low_degree='Artificial delta Cbar20=1e-10; not actual coefficient change',
        response='V97 constant-n Hill convolution, zero initial offset; sensitivity only, not integrated error',
        aero='0.5/1/1.5 scenarios are not confidence bounds; mass-only keeps Cd and area fixed')
    return result,mass_info,receipt


if __name__=='__main__':
    prior.configure_time_data()
    outputs,observations,receipts=[],[],{}
    for date in run.DATES:
        result,mass,receipt=budgets(date)
        outputs.extend(result)
        observations.append(mass)
        receipts[date]=receipt
    prior.table(run.RES/'force_budget.csv',outputs)
    prior.dump(run.EX/'force_budget_receipt.json',receipts)
    prior.dump(run.EX/'mass_and_thrust_evidence.json',observations)
