"""Offline V97 attribution using existing V96 trajectories; no orbit propagation."""
import csv
from pathlib import Path
import time

import astropy.units as u
from astropy.coordinates import EarthLocation
from astropy.time import Time, TimeDelta
import numpy as np
from scipy.integrate import cumulative_trapezoid, trapezoid

from atmosphere.swarm_observed_density_replay import AlongTrackDensityReplay
from evaluation.orbit_data import load_sp3_reference
from evaluation.orbit_metrics import rac_errors
from orbit.drag import EarthFixedFrame, drag_acceleration
from orbit.force_budget_estimates import schwarzschild_monopole
from orbit.frames import configure_time_data, transform_state
from orbit.two_body import EARTH_MU
from run_swarm_density_orbit_replay_v95 import Msise00Provider, FrozenGfzDrivers, dump, read_json, sha, table
from run_swarm_density_orbit_replay_v96 import EX as EX96, RAW as RAW96, JAN, MARCH

ROOT=Path(__file__).resolve().parents[1]
TAG='swarm_density_orbit_replay_v97'
EX,RES=(ROOT/folder/TAG for folder in ('experiments','results'))
DATES=(JAN,MARCH)
PERIODS=((0,1),(1,3),(3,6))
SCALES=(.5,.75,1.,1.25,1.5)


def project(vector,pos,vel):
    return rac_errors(vector,pos,vel)


def integrate_vector(t, a):
    dv=cumulative_trapezoid(a,t,axis=0,initial=0)
    dr=cumulative_trapezoid(dv,t,axis=0,initial=0)
    # Independent direct convolution for the piecewise-linear sampled acceleration.
    dt=np.diff(t)[:,None]
    midpoint_integral=dt*(a[:-1]+a[1:])/2
    direct=np.sum((t[-1]-t[:-1,None])*midpoint_integral-dt**2*(a[:-1]+2*a[1:])/6,axis=0)
    # Sequential trapezoids integrate the sampled velocity linearly; the exact
    # piecewise-linear-force double integral differs by its known O(dt³) term.
    correction=np.sum(dt**2*(a[1:]-a[:-1])/12,axis=0)
    np.testing.assert_allclose(dr[-1],direct+correction,rtol=1e-12,atol=1e-12)
    return dv,dr


def hill_response(t, force_rac, n):
    """Offline convolution with constant-n circular-reference Hill Green functions."""
    dr,dv=np.zeros_like(force_rac),np.zeros_like(force_rac)
    for i in range(1,len(t)):
        source=t[:i+1]
        delay=t[i]-source
        sn,cs=np.sin(n*delay),np.cos(n*delay)
        ar,aa,ac=force_rac[:i+1].T
        dr[i]=trapezoid(np.column_stack(((sn*ar+2*(1-cs)*aa)/n,
                                (-2*(1-cs)*ar+(4*sn-3*n*delay)*aa)/n,sn*ac/n)),source,axis=0)
        dv[i]=trapezoid(np.column_stack((cs*ar+2*sn*aa,-2*sn*ar+(4*cs-3)*aa,cs*ac)),source,axis=0)
    # The coordinate derivative is rotating; inertial relative velocity includes omega cross dr.
    return dr,dv+n*np.column_stack((-dr[:,1],dr[:,0],np.zeros(len(t))))


def rms(value):
    return float(np.sqrt(np.mean(np.asarray(value)**2)))


def slope(t,values):
    """OLS slope with an intercept."""
    centered=t-t.mean()
    return float(np.dot(centered,values-values.mean())/np.dot(centered,centered))


def growth(date,t,errors,velocity,delta):
    rows=[]
    for lo,hi in PERIODS:
        # Endpoints are included for each local trend; RMS counts disjoint samples.
        fit=(t>=lo*3600)&(t<=hi*3600)
        keep=fit if lo==0 else (fit&(t>lo*3600))
        for name,a,v in (*((k,errors[k],velocity[k]) for k in ('E1R','E3')),
                        ('E3_minus_E1R',delta[0],delta[1])):
            step=a[fit][-1]-a[fit][0]
            rows.append(dict(date=date,method=name,start_h=lo,end_h=hi,n=int(keep.sum()),
                position_RMS_m=rms(np.linalg.norm(a[keep],axis=1)),
                velocity_RMS_m_s=rms(np.linalg.norm(v[keep],axis=1)),
                along_end_m=a[fit][-1,1],along_secant_m_per_h=step[1]/(hi-lo),
                along_OLS_m_per_h=slope(t[fit]/3600,a[fit,1]),
                R_RMS_m=rms(a[keep,0]),A_RMS_m=rms(a[keep,1]),C_RMS_m=rms(a[keep,2])))
    return rows


def score_identity(e1,delta):
    base=np.mean(np.sum(e1**2,axis=1))
    cross=np.mean(2*np.sum(e1*delta,axis=1))
    square=np.mean(np.sum(delta**2,axis=1))
    changed=np.mean(np.sum((e1+delta)**2,axis=1))
    np.testing.assert_allclose(changed-base,cross+square,atol=1e-10,rtol=1e-11)
    return base,cross,square,changed


def evaluate(date,config):
    meta=read_json(EX96/f'{date}_inputs.json')
    sp3,nodes_path,driver=(ROOT/meta[key] for key in ('sp3','nodes','driver'))
    used={p:meta[key] for p,key in [(sp3,'sp3_sha256'),(sp3.with_suffix('.HDR'),'hdr_sha256'),
                                   (nodes_path,'nodes_SHA256'),(driver,'driver_sha256')]}
    tracks={}
    for name in ('E1R','E3'):
        stem=RAW96/date/f'full_{name}'
        used[stem.with_suffix('.npz')]=read_json(stem.with_suffix('.json'))['trajectory_SHA256']
        with np.load(stem.with_suffix('.npz'),allow_pickle=False) as d:
            tracks[name]=d['states']
            np.testing.assert_array_equal(d['seconds'],np.arange(0,21601,60))
    for path,digest in used.items():
        if sha(path)!=digest:
            raise ValueError(f'V96 asset hash mismatch: {path.name}')
    t=np.arange(0,21601,60,dtype=float)
    epoch=Time(meta['epoch'],scale='utc')
    epochs=epoch+TimeDelta(t,format='sec')
    reference=load_sp3_reference([sp3]).take_exact(epochs)
    pos,vel=transform_state(reference.positions_m,reference.velocities_m_s,reference.times,'ITRS','GCRS')
    earth=EarthFixedFrame(epoch)
    rotations=[]; relative=[]
    for s,p,v in zip(t,pos,vel):
        _,_,speed,q=earth.state_to_itrs(s,p,v)
        relative.append(speed)
        rotations.append(q)
    relative=np.array(relative)
    rotations=np.array(rotations)
    with np.load(nodes_path,allow_pickle=False) as nodes:
        labels=Time(nodes['utc'],scale='utc')
        cached={}
        for name,key in [('E1R','msise00'),('E3','obs')]:
            replay=AlongTrackDensityReplay(epoch,labels,nodes[key],nodes['valid'],nodes['ids'],None)
            cached[name]=np.array([replay.sample(s)['density_kg_m3'] for s in t])
    # Supplemental control evaluates MSISE-00 directly at native SP3 positions.
    location=EarthLocation.from_geocentric(*reference.positions_m.T,unit=u.m)
    lon,lat,height=location.to_geodetic('WGS84')
    msis=Msise00Provider(FrozenGfzDrivers(driver))
    direct=np.array([row.rho_kg_m3 for row in msis.query_batch(reference.times,lon.deg,lat.deg,height.to_value(u.m))])
    aero=config['aero']

    def force(rho,wind_parallel=0.):
        airflow=relative-wind_parallel*relative/np.linalg.norm(relative,axis=1)[:,None]
        g=np.array([drag_acceleration(d,aero['Cd'],aero['area_m2'],aero['mass_kg'],v) for d,v in zip(rho,airflow)])
        return np.einsum('nji,nj->ni',rotations,g)

    model,obs=force(cached['E1R']),force(cached['E3'])
    delta=obs-model
    basis=project(delta,pos,vel)
    direct_basis=project(obs-force(direct),pos,vel)
    dv,dr=integrate_vector(t,delta)
    free_v,free_r=project(dv,pos,vel),project(dr,pos,vel)
    n=float(np.sqrt(EARTH_MU/np.linalg.norm(pos,axis=1).mean()**3))
    hill_r,hill_v=hill_response(t,basis,n)
    direct_hill_r,_=hill_response(t,direct_basis,n)
    errors={name:project(track[:,:3]-pos,pos,vel) for name,track in tracks.items()}
    velocity={name:project(track[:,3:]-vel,pos,vel) for name,track in tracks.items()}
    actual_r=project(tracks['E3'][:,:3]-tracks['E1R'][:,:3],pos,vel)
    actual_v=project(tracks['E3'][:,3:]-tracks['E1R'][:,3:],pos,vel)
    np.testing.assert_allclose(errors['E3']-errors['E1R'],actual_r,atol=1e-12)
    rows=[]
    for i,seconds in enumerate(t):
        row=dict(date=date,seconds=seconds,UTC=reference.times[i].isot,obs_kg_m3=cached['E3'][i],
            E1R_kg_m3=cached['E1R'][i],direct_SP3_msis_kg_m3=direct[i],delta_acc_norm_m_s2=np.linalg.norm(delta[i]))
        for key,arr in [('acc',basis),('acc_against_direct_SP3_MSIS',direct_basis),('inertial_integral_dv',free_v),('inertial_double_integral_dr',free_r),
                        ('hill_dr',hill_r),('hill_dv',hill_v),('actual_dr',actual_r),('actual_dv',actual_v)]:
            row.update({f'{key}_{name}':arr[i,j] for j,name in enumerate('RAC')})
        for method in ('E1R','E3'):
            row.update({f'{method}_{name}_m':errors[method][i,j] for j,name in enumerate('RAC')})
            row[f'{method}_speed_error_m_s']=np.linalg.norm(velocity[method][i])
            row[f'{method}_position_error_m']=np.linalg.norm(errors[method][i])
        rows.append(row)
    by_window=[]
    for h in (1,3,6):
        limit=int(h*60)
        part=slice(0,limit+1)
        base,cross,square,changed=score_identity(errors['E1R'][part],actual_r[part])
        by_window.append(dict(date=date,hours=h,E1R_3D_MSE_m2=base,
            cross_MSE_m2=cross,pair_norm_MSE_m2=square,delta_MSE_m2=changed-base,
            actual_A_m=actual_r[limit,1],hill_A_m=hill_r[limit,1],hill_remainder_A_m=actual_r[limit,1]-hill_r[limit,1],
            actual_A_dv_m_s=actual_v[limit,1],hill_A_dv_m_s=hill_v[limit,1],
            free_A_m=free_r[limit,1],free_A_dv_m_s=free_v[limit,1]))
    period_forces=[]
    delay=t[-1]-t
    kernel_A=(-2*(1-np.cos(n*delay))*basis[:,0]+(4*np.sin(n*delay)-3*n*delay)*basis[:,1])/n
    for lo,hi in PERIODS:
        window=(t>=3600*lo)&(t<=3600*hi)
        k,l=int(lo*60),int(hi*60)
        period_forces.append(dict(date=date,start_h=lo,end_h=hi,mean_delta_A_m_s2=float(basis[window,1].mean()),
             projected_tangential_impulse_m_s=trapezoid(basis[window,1],t[window]),
             force_segment_contribution_to_6h_hill_A_m=trapezoid(kernel_A[window],t[window]),
             actual_A_change_m=actual_r[l,1]-actual_r[k,1],hill_A_change_m=hill_r[l,1]-hill_r[k,1]))
    np.testing.assert_allclose(sum(row['force_segment_contribution_to_6h_hill_A_m'] for row in period_forces),
                               hill_r[-1,1],rtol=1e-12,atol=1e-12)
    sensitivity=[]
    for scale in SCALES:
        for name,acc in [('E1R',model),('E3',obs),('E3_minus_E1R',delta)]:
            scaled=acc*scale
            racc=project(scaled,pos,vel)
            v,r=integrate_vector(t,scaled)
            hr,hv=hill_response(t,racc,n)
            sensitivity.append(dict(date=date,k_B=scale,source=name,mean_acc_norm_m_s2=float(np.linalg.norm(scaled,axis=1).mean()),
               mean_A_acc_m_s2=float(racc[:,1].mean()),end_dv_A_m_s=project(v,pos,vel)[-1,1],
               free_end_dr_A_m=project(r,pos,vel)[-1,1],hill_end_dr_A_m=hr[-1,1],hill_end_dv_A_m_s=hv[-1,1]))
    # Uncertainty scales only; 100 m/s is hypothetical, not a Swarm wind estimate.
    wind={}
    for speed in (-100,100):
        a=force(cached['E3'],speed)
        wind[str(speed)]=float(np.max(abs(np.linalg.norm(a,axis=1)/np.linalg.norm(obs,axis=1)-1)))
    gr=np.array([schwarzschild_monopole(p,v,EARTH_MU) for p,v in zip(pos,vel)])
    extras=dict(date=date,mean_angular_rate_rad_s=n,
        relative_speed_min_m_s=float(np.linalg.norm(relative,axis=1).min()),
        relative_speed_max_m_s=float(np.linalg.norm(relative,axis=1).max()),
        direct_vs_E1R_density_relative_RMS=rms((direct-cached['E1R'])/cached['E1R']),
        direct_vs_E1R_density_relative_max=float(np.max(abs((direct-cached['E1R'])/cached['E1R']))),
        common_state_mean_drag_E1R_m_s2=float(np.linalg.norm(model,axis=1).mean()),
        common_state_mean_drag_E3_m_s2=float(np.linalg.norm(obs,axis=1).mean()),
        direct_SP3_MSIS_control_hill_A_end_m=float(direct_hill_r[-1,1]),
        mean_delta_drag_norm_m_s2=float(np.linalg.norm(delta,axis=1).mean()),
        max_delta_drag_norm_m_s2=float(np.linalg.norm(delta,axis=1).max()),
        hill_A_RMSE_remaining_m=rms(actual_r[:,1]-hill_r[:,1]),actual_A_pair_RMS_m=rms(actual_r[:,1]),
        leading_GR_mean_acc_norm_m_s2=float(np.linalg.norm(gr,axis=1).mean()),hypothetical_wind_max_relative_drag_delta=wind,
        SP3_trajectory_is_fixed=True,new_nonlinear_propagations=0,
        assets_SHA256={str(p.relative_to(ROOT)):v for p,v in used.items()})
    return rows,growth(date,t,errors,velocity,(actual_r,actual_v)),by_window,period_forces,sensitivity,extras


def plots(rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    for date in DATES:
        r=[x for x in rows if x['date']==date]
        t=[x['seconds']/3600 for x in r]
        fig,ax=plt.subplots(3,1,sharex=True,figsize=(9,8),layout='constrained')
        for method in ('E1R','E3'):
            ax[0].plot(t,[x[f'{method}_A_m'] for x in r],label=method)
        ax[0].set_ylabel('Along-track error (m)')
        ax[1].plot(t,[1e8*x['acc_A'] for x in r],label='E3 − E1R, fixed SP3')
        ax[1].set_ylabel('Drag ΔA (10⁻⁸ m/s²)')
        for key,label in [('actual_dr_A','V96 trajectory difference'),('hill_dr_A','Circular linear response'),
                          ('inertial_double_integral_dr_A','Fixed-state double integral')]:
            ax[2].plot(t,[x[key] for x in r],label=label)
        ax[2].set_ylabel('Along-track difference (m)')
        ax[2].set_xlabel('Hours from the native SP3 epoch')
        for axis in ax:
            axis.grid(alpha=.25)
            axis.legend()
        fig.suptitle(date+' | PROVISIONAL / HINDCAST')
        fig.savefig(RES/f'{date}_attribution.png',dpi=140)
        plt.close(fig)


def main():
    started=time.perf_counter()
    for folder in (EX,RES):
        if folder.resolve()!=folder or not folder.is_dir():
            raise ValueError('Require fresh project-local output directories')
    configure_time_data()
    config=read_json(EX96/'experiment_config.json')
    output=list(zip(*(evaluate(day,config) for day in DATES)))
    for name,parts in zip(('common_state_timeseries','orbit_growth_by_segment','horizon_attribution',
                          'density_forcing_by_segment','ballistic_sensitivity'),output):
        table(RES/f'{name}.csv',[row for part in parts for row in part])
    dump(EX/'independent_diagnostics.json',dict(status='PASS',dates=list(DATES),native_reference_nodes=722,
        equations='piecewise linear impulse checks; exact vector MSE identity; fixed-state Hill approximation',
        cases=list(output[-1]),wall_s=time.perf_counter()-started,new_nonlinear_propagations=0))
    plots([row for part in output[0] for row in part])
    print('PASS: two historical dates, 722 common SP3 states; propagations=0')


if __name__=='__main__':
    main()
