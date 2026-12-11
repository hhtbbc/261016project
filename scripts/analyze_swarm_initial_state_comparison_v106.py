"""Post-run SP3 scoring and offline initial error response diagnostics."""
import math

from astropy.time import Time, TimeDelta
import numpy as np

from analyze_swarm_density_orbit_replay_v96 import metrics
from analyze_swarm_orbit_initial_adaptation_v104 import csvread, elements
from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from evaluation.orbit_metrics import rac_errors
from orbit.hill_initial_state import hill_initial_transition
from orbit.spherical_harmonics_gravity import GM
import run_swarm_initial_state_comparison_v106 as run
from analyze_swarm_high_degree_gravity_v105 import load

prior=run.prior
PAIR=('B1/B0','D1/D0','B2/B0','D2/D0','D0/B0','D1/B1','D2/B2','B0/A','D0/A','B1/A','D1/A','B2/A','D2/A')


def available_initials(receipt):
    return {k:np.array(v['state']) for k,v in receipt.items() if k in ('I0','I1','I2')}


def inputs(date, receipt):
    origin,B0,B0_receipt=run.gravity.baseline(date)
    source,raw=run.history.sources(date)
    epoch=Time(origin['t0'],scale='utc')
    times=epoch+TimeDelta(run.core.OUTPUT,format='sec')
    reference,meta=run.reference(date)
    reference=reference.take_exact(times)
    p,v=prior.transform_state(reference.positions_m,reference.velocities_m_s,reference.times,'ITRS','GCRS')
    exact=np.column_stack((p,v))
    tracks={'A':load(run.ROOT/origin['A_path'],origin['A_receipt'],origin['initial']),'B0':B0,
            'D0':load(raw/'full_D.npz',prior.read_json(raw/'full_D.json'),origin['initial'])}
    verification={'SP3_sha256':meta['sp3_sha256'],'exact_grid_points':len(times),'new':{}}
    cost=[]
    old=csvread(run.ROOT/f'results/swarm_ai_density_orbit_v{run.history.DATES[date]}'/'resource_usage.csv')
    for row in old:
        label={'A':'A','B':'B0','D':'D0'}.get(row['method'])
        if label:
            cost.append(dict(date=date,method=label,scope='historical',propagation_s=row['propagation_including_write_s'],
                  worker_s=row['end_to_end_worker_s'] or row['propagation_including_write_s'],peak_RSS_MiB=row['peak_RSS_MiB'],
                  RHS=row['RHS'],density_init_s=row['field_load_and_init_s'],gravity_mean_s=None,gravity_p95_s=None,
                  frame_mean_s=None,frame_p95_s=None,density_mean_s=row['query_avg_s'],density_p95_s=row['query_p95_s'],
                  initial_read_s=None,initial_conversion_s=None,earlier_propagation_s=None))
    for m in ('B1','D1','B2','D2'):
        saved=run.EX/f'{date}_{m}_run.json'
        if not saved.is_file():
            continue
        run_data=prior.read_json(saved)
        path=run.RAW/date/f'full_{m}.npz'
        source_receipt=receipt[f'I{m[-1]}']
        tracks[m]=load(path,run_data,source_receipt['state'])
        log=path.with_suffix('.jsonl')
        run.history.v98.v96.verify(log,run_data['query_log_SHA256'])
        import json
        with log.open() as handle:
            rho=[json.loads(line)['density_kg_m3'] for line in handle if '"event": "RHS_drag"' in line]
        if len(rho)!=run_data['nfev'] or not np.isfinite(rho).all() or not all(x>0 for x in rho):
            raise ValueError('RHS density query audit failed')
        verification['new'][m]=dict(initial_sha256=run_data['initial_sha256'],trajectory_sha256=run_data['trajectory_SHA256'],
                                     valid_rhs=len(rho),kernel=run_data['kernel'])
        cost.append(dict(date=date,method=m,scope='V106 concurrent',propagation_s=run_data['wall_s'],
            worker_s=run_data['wall_s_full_worker'],peak_RSS_MiB=run_data['peak_RSS_MiB'],RHS=run_data['nfev'],
            density_init_s=run_data['density_init_s'],gravity_mean_s=run_data['gravity']['mean_s'],
            gravity_p95_s=run_data['gravity']['P95_s'],frame_mean_s=run_data['transform']['mean_s'],
            frame_p95_s=run_data['transform']['P95_s'],density_mean_s=run_data['density']['mean_s'],
            density_p95_s=run_data['density']['P95_s'],initial_read_s=source_receipt.get('read_and_extract_s'),
            initial_conversion_s=source_receipt.get('coordinate_transform_s'),
            earlier_propagation_s=source_receipt.get('earlier_propagation_s',0.)))
    return tracks,exact,verification,cost


def initial_error(date,name,state,ref):
    delta=state-ref
    p,v= (rac_errors(x[None,:],ref[None,:3],ref[None,3:])[0] for x in (delta[:3],delta[3:]))
    energy,axis,_=elements(np.array([state,ref]))
    return dict(date=date,initial=name,position_m=np.linalg.norm(delta[:3]),velocity_m_s=np.linalg.norm(delta[3:]),
                R_m=p[0],A_m=p[1],C_m=p[2],vR_m_s=v[0],vA_m_s=v[1],vC_m_s=v[2],
                semimajor_axis_delta_m=axis[0]-axis[1],energy_delta_m2_s2=energy[0]-energy[1])


def summarize(date,tracks,exact):
    rows,series,gains,core=[],[],[],[]
    for label,pv in tracks.items():
        e,s,rac=residuals(pv,exact[:,:3],exact[:,3:])
        for row in metrics(date,label,'SGP4' if label=='A' else 'RK45',run.core.OUTPUT,e,s,rac):
            n=row['n']
            np.testing.assert_allclose(math.sqrt(math.fsum(float(z)**2 for z in e[:n])/n),row['RMS_m'],rtol=1e-14)
            rows.append(dict(row,terminal_A_m=rac[n-1,1],terminal_velocity_m_s=s[n-1]))
        for i,t in enumerate(run.core.OUTPUT):
            series.append(dict(date=date,method=label,seconds=t,position_m=e[i],R_m=rac[i,0],A_m=rac[i,1],C_m=rac[i,2]))
    for h in (1,3,6):
        lookup={r['method']:r for r in rows if r['hours']==h}
        for pair in PAIR:
            a,b=pair.split('/')
            if a not in lookup or b not in lookup:
                continue
            x,y=lookup[a],lookup[b]
            delta=y['RMS_m']-x['RMS_m']
            comparison='different information levels, diagnostic only' if b=='A' and a[-1]!='0' else 'paired engineering comparison'
            gains.append(dict(date=date,hours=h,candidate=a,baseline=b,RMS_gain_m=delta,gain_pct=100*delta/y['RMS_m'],
                    along_RMS_gain_m=y['A_RMS_m']-x['A_RMS_m'],terminal_gain_m=y['terminal_m']-x['terminal_m'],
                    interpretation=comparison))
        if h==6:
            for i in (0,1,2):
                if f'B{i}' in lookup and f'D{i}' in lookup:
                    b,d=(lookup[f'{m}{i}']['RMS_m'] for m in ('B','D'))
                    core.append(dict(date=date,initial=f'I{i}',NRLMSISE00_RMS_m=b,Direct_RMS_m=d,Direct_gain_pct=100*(b-d)/b))
    return rows,series,gains,core


def sensitivity(date,tracks):
    reference=tracks['B2']
    n=float(np.sqrt(GM/np.mean(np.linalg.norm(reference[:,:3],axis=1))**3))
    relative=tracks['B0']-reference
    delta=np.column_stack((rac_errors(relative[:,:3],reference[:,:3],reference[:,3:]),
                            rac_errors(relative[:,3:],reference[:,:3],reference[:,3:])))
    rows, matrices, adequacy=[],[],[]
    units=('m','m','m','m/s','m/s','m/s')
    names=('R','A','C','vR','vA','vC')
    for hours in (1,3,6):
        phi=hill_initial_transition(hours*3600,n)
        for i,name in enumerate(names):
            for j,target in enumerate(names):
                matrices.append(dict(date=date,hours=hours,input=name,output=target,coefficient=phi[j,i],
                    input_unit=units[i],output_unit=units[j],mean_motion_rad_s=n))
            offsets=run.CONFIG['position_perturbations_m' if i<3 else 'velocity_perturbations_m_s']
            for value in offsets:
                for sign in (-1,1):
                    moved=sign*value*phi[:,i]
                    rows.append(dict(date=date,hours=hours,component=name,initial_delta=sign*value,initial_unit=units[i],
                        final_R_m=moved[0],final_A_m=moved[1],final_C_m=moved[2],final_norm_m=np.linalg.norm(moved[:3])))
        approximated=phi@delta[0]
        direct=delta[hours*60]
        adequacy.append(dict(date=date,hours=hours,Hill_R_m=approximated[0],Hill_A_m=approximated[1],Hill_C_m=approximated[2],
            actual_R_m=direct[0],actual_A_m=direct[1],actual_C_m=direct[2],
            Hill_reconstruction_error_m=np.linalg.norm(approximated[:3]-direct[:3]),
            actual_3D_delta_m=np.linalg.norm(direct[:3])))
    return rows,matrices,adequacy


def figures(tables):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    def save(figure,name):
        figure.tight_layout()
        with (run.RES/f'{name}.png').open('xb') as handle:
            figure.savefig(handle,dpi=140)
        plt.close(figure)

    fig,axs=plt.subplots(1,2,figsize=(10,3.8))
    axes=[('R_m','A_m','C_m'),('vR_m_s','vA_m_s','vC_m_s')]
    data=tables['initial_state_errors']
    ids=[x['date'][5:]+' '+x['initial'] for x in data]
    for ax,keys,unit in zip(axs,axes,('m','m/s')):
        for j,key in enumerate(keys):
            ax.bar(np.arange(len(ids))+(j-1)*.23,[x[key] for x in data],.23,label='RAC'[j])
        ax.set(xticks=np.arange(len(ids)),xticklabels=ids,ylabel=f'Initial residual ({unit})')
        ax.legend()
    save(fig,'initial_state_components')
    fig,axs=plt.subplots(1,2,figsize=(10,3.7))
    for ax,date in zip(axs,run.DATES):
        for m in dict.fromkeys(x['method'] for x in tables['orbit_timeseries'] if x['date']==date):
            group=[x for x in tables['orbit_timeseries'] if x['date']==date and x['method']==m]
            ax.plot([x['seconds']/3600 for x in group],[x['position_m'] for x in group],label=m)
        ax.set(title=date,xlabel='Hours since t0',ylabel='3D SP3 residual (m)')
        ax.legend()
    save(fig,'orbit_residuals')
    fig,axs=plt.subplots(1,2,figsize=(10,3.7))
    for ax,date in zip(axs,run.DATES):
        rows=[x for x in tables['initial_state_sensitivity'] if x['date']==date and x['hours']==6
              and x['initial_delta'] in (10,.01)]
        for j,k in enumerate(('final_R_m','final_A_m','final_C_m')):
            ax.bar(np.arange(len(rows))+(j-1)*.23,[x[k] for x in rows],.23,label='RAC'[j])
        ax.set(title=date,xticks=np.arange(len(rows)),xticklabels=[x['component'] for x in rows],
               ylabel='Six-hour displacement (m)')
        ax.legend()
    save(fig,'hill_sensitivity')
    fig,ax=plt.subplots(figsize=(8,3.6))
    core=tables['density_contribution']
    ax.bar([x['date'][5:]+' '+x['initial'] for x in core],[x['Direct_gain_pct'] for x in core])
    ax.axhline(0,color='black',lw=.7)
    ax.set_ylabel('Direct vs NRLMSISE-00, six-hour RMS gain (%)')
    save(fig,'direct_gain')


if __name__=='__main__':
    prior.configure_time_data()
    receipts=prior.read_json(run.EX/'initial_state_receipts.json')
    candidate=prior.read_json(run.EX/'independent_candidate_states.json')
    tables={}
    verification={}
    for date in run.DATES:
        receipt=receipts[date]
        if date in candidate:
            receipt['I1']=candidate[date]
        tracks,exact,verification[date],cost=inputs(date,receipt)
        rows,series,gains,core=summarize(date,tracks,exact)
        keys=dict(orbit_horizon_metrics=rows,orbit_timeseries=series,paired_comparison=gains,
                  density_contribution=core,resource_usage=cost,
                  initial_state_errors=[initial_error(date,k,state,exact[0]) for k,state in available_initials(receipt).items()])
        if 'B2' in tracks:
            keys['initial_state_sensitivity'],keys['initial_state_transition_matrix'],keys['hill_vs_observed_trajectory_delta']=sensitivity(date,tracks)
        for key,entries in keys.items():
            tables.setdefault(key,[]).extend(entries)
    for key,rows in tables.items():
        prior.table(run.RES/f'{key}.csv',rows)
    prior.dump(run.EX/'verification.json',verification)
    figures(tables)
