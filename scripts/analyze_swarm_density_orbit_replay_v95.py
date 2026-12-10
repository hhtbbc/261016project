"""Score saved V95 trajectories against SP3 and independently audit replay provenance."""
import json
from math import fsum,sqrt

import numpy as np
from astropy.time import Time,TimeDelta

from evaluation.orbit_data import load_sp3_reference
from evaluation.orbit_metrics import rac_errors,summarize_errors
from evaluation.swarm_density_comparison import compare_density
from orbit.frames import configure_time_data,transform_state
from run_swarm_density_orbit_replay_v95 import EX,RES,RAW,SP3,APPROVED,METHODS,read_json,dump,table,sha


def rms(values):
    return sqrt(fsum(float(x)**2 for x in values)/len(values))


def audit_queries(method, phase, receipt, nodes, valid, index, outputs):
    rhs,replayed=0,0
    maximum=0.
    series=nodes['obs' if method=='E3' else 'msise00']
    t=nodes['seconds']
    with (RAW/f'{phase}_{method}.jsonl').open() as handle:
        for line in handle:
            q=json.loads(line)
            if q.get('event')=='RHS_drag':
                rhs+=1
                velocity=np.array(q['relative_velocity_itrs_m_s'])
                expected=.5*q['density_kg_m3']*2.2/400*np.dot(velocity,velocity)
                np.testing.assert_allclose(np.linalg.norm(q['acceleration_gcrs_m_s2']),expected,rtol=1e-12,atol=0)
            else:
                assert method in ('E1R','E3') and 'failure' not in q
                a,b=(index[q[k]] for k in ('left_id','right_id'))
                assert valid[a] and valid[b] and b-a in (0,1)
                w=0. if a==b else (q['seconds']-t[a])/(t[b]-t[a])
                np.testing.assert_allclose(w,q['weight_right'],rtol=0,atol=1e-12)
                assert 0<=w<=1
                maximum=max(maximum,abs(q['density_kg_m3']-((1-w)*series[a]+w*series[b])))
                replayed+=1
    assert rhs==receipt['successful_rhs_density_queries']
    if method!='E0':
        assert rhs==receipt['nfev']
    if method in ('E1R','E3'):
        assert replayed==rhs+outputs and maximum<1e-25
    return dict(method=method,RHS=receipt['nfev'],RHS_density_queries=rhs,
                audited_replay_queries_including_outputs=replayed,failed_queries=0,
                max_replay_recalculation_difference_kg_m3=maximum)


def main():
    configure_time_data()
    validation=read_json(EX/'numerical_validation.json')
    full=(EX/'run_summary.json').is_file()
    if full:
        summary=read_json(EX/'run_summary.json')
        assert validation['passed'] and summary['completed']==list(METHODS)
        phase, duration='full',summary['duration_s']
    else:
        assert not validation['passed']
        assert read_json(EX/'failure.json')['stage']=='600 s numerical preflight'
        assert not list(RAW.glob('full_*'))
        phase, duration='short_rk45',600
    initial=read_json(EX/'common_initial_state_receipt.json')
    sec=np.arange(0,duration+1,60)
    assert sha(SP3)==APPROVED[SP3]
    ref=load_sp3_reference([SP3]).take_exact(Time(initial['epoch'],scale='utc')+TimeDelta(sec,format='sec'))
    rp,rv=transform_state(ref.positions_m,ref.velocities_m_s,ref.times,'ITRS','GCRS')
    with np.load(RAW/'density_nodes.npz',allow_pickle=False) as saved:
        nodes={k:saved[k] for k in saved.files}
    valid=nodes['valid']
    # Density-node comparison spans the requested 720-node window independently of propagation.
    eligible=(nodes['seconds']>=0)&(nodes['seconds']<=21600)&valid
    valid_ids={int(record):i for i,record in enumerate(nodes['ids'])}
    error_rows,metrics,rac,horizons,timing,qa,force_rows=[],[],[],[],[],[],[]
    for method in METHODS:
        receipt=read_json(RAW/f'{phase}_{method}.json')
        path=RAW/f'{phase}_{method}.npz'
        assert sha(path)==receipt['trajectory_SHA256']
        assert sha(RAW/f'{phase}_{method}.jsonl')==receipt['query_log_SHA256']
        with np.load(path,allow_pickle=False) as data:
            states,drags=data['states'],data['drag']
            np.testing.assert_array_equal(sec,data['seconds'])
            assert len(data['internal'])-1==receipt['accepted_steps']
        np.testing.assert_array_equal(states[0],initial['GCRS'])
        delta=states[:,:3]-rp
        basis=rac_errors(delta,rp,rv)
        vp=np.linalg.norm(states[:,3:]-rv,axis=1)
        p=np.linalg.norm(delta,axis=1)
        stats=summarize_errors(delta,basis)
        # Independent RMS and a scalar RAC projection, not derived from summary_errors.
        er=rp/np.linalg.norm(rp,axis=1)[:,None]
        ec=np.cross(rp,rv)
        ec/=np.linalg.norm(ec,axis=1)[:,None]
        plain=np.column_stack([(delta*axis).sum(axis=1) for axis in (er,np.cross(ec,er),ec)])
        np.testing.assert_allclose(plain,basis,rtol=1e-12,atol=2e-10)
        np.testing.assert_allclose(rms(p),stats['rmse_3d_m'],rtol=1e-13)
        metrics.append(dict(method=method,phase=phase,span_s=duration,n=len(p),MAE_m=stats['mean_norm_m'],RMSE_m=rms(p),
            P95_m=stats['p95_norm_m'],max_m=stats['max_norm_m'],terminal_m=p[-1],velocity_RMS_m_s=rms(vp)))
        timing.append(receipt)
        qa.append(audit_queries(method,phase,receipt,nodes,valid,valid_ids,len(sec)))
        for j,component in enumerate('RAC'):
            rac.append(dict(method=method,component=component,RMS_m=rms(basis[:,j]),
                            bias_m=basis[:,j].mean(),terminal_m=basis[-1,j]))
        previous_end=0.
        for h in (1,3,6):
            if sec[-1]<3600*h:
                horizons.append(dict(method=method,hours=h,prefix_RMS_m=None,terminal_m=None,
                    terminal_growth_m=None,velocity_terminal_m_s=None,
                    R_terminal_m=None,A_terminal_m=None,C_terminal_m=None))
                continue
            cut=sec<=3600*h
            endpoint=p[cut][-1]
            horizons.append(dict(method=method,hours=h,prefix_RMS_m=rms(p[cut]),terminal_m=endpoint,
                terminal_growth_m=endpoint-previous_end,velocity_terminal_m_s=vp[cut][-1],
                R_terminal_m=basis[cut][-1,0],A_terminal_m=basis[cut][-1,1],C_terminal_m=basis[cut][-1,2]))
            previous_end=endpoint
        for i,s in enumerate(sec):
            error_rows.append(dict(method=method,seconds=s,error_m=p[i],velocity_error_m_s=vp[i],
                                   R_m=basis[i,0],A_m=basis[i,1],C_m=basis[i,2]))
        for s,rho,acc,v in drags:
            force_rows.append(dict(method=method,seconds=s,density_kg_m3=rho,drag_m_s2=acc,relative_speed_m_s=v))
    for name,rows in [('orbit_metrics',metrics),('orbit_horizon_metrics',horizons),('rac_metrics',rac),
                      ('orbit_error_timeseries',error_rows),('density_query_performance',qa),
                      ('propagation_resource_usage',timing),('drag_output_samples',force_rows)]:
        table(RES/f'{name}.csv',rows)
    rel={m['method']:m['RMSE_m'] for m in metrics}
    effects=[dict(baseline=a,method=b,phase=phase,span_s=duration,delta_RMSE_m=rel[b]-rel[a],improvement_pct=100*(1-rel[b]/rel[a]))
             for a,b in [('E1R','E3'),('E1','E3'),('E0','E1')]]
    table(RES/'orbit_improvement.csv',effects)
    density=compare_density(nodes['msise00'][eligible],nodes['obs'][eligible])
    dump(RES/'density_node_metrics.json',dict(scope='720 DNSAPOD nodes in requested six-hour window',E1R_vs_DNSAPOD=density,
        E3_at_DNSAPOD_nodes='zero residual by construction; not an independent accuracy test'))
    table(RES/'density_timeseries.csv',[dict(UTC=t,seconds=s,DNSAPOD_kg_m3=o,MSISE00_kg_m3=m)
        for t,s,o,m in zip(nodes['utc'],nodes['seconds'],nodes['obs'],nodes['msise00'])])
    table(EX/'density_replay_audit.csv',[dict(record=i,UTC=t,seconds=s,valid=bool(ok),role='evaluation' if keep else 'endpoint_support')
        for i,t,s,ok,keep in zip(nodes['ids'],nodes['utc'],nodes['seconds'],valid,eligible)])
    short={}
    for solver in ('rk45','dop853'):
        for method in METHODS:
            prefix=RAW/f'short_{solver}_{method}'
            receipt=read_json(prefix.with_suffix('.json'))
            assert sha(prefix.with_suffix('.npz'))==receipt['trajectory_SHA256']
            assert sha(prefix.with_suffix('.jsonl'))==receipt['query_log_SHA256']
            with np.load(prefix.with_suffix('.npz'),allow_pickle=False) as track:
                short[solver,method]=track['states'][:,:3]
    norm_peak=lambda a:max(np.linalg.norm(a,axis=1))
    for name,value in validation['single_max_difference_m'].items():
        np.testing.assert_allclose(norm_peak(short['rk45',name]-short['dop853',name]),value)
    for pair,item in validation['pairs'].items():
        a,b=pair.split('-')
        hi=short['dop853',a]-short['dop853',b]
        lo=short['rk45',a]-short['rk45',b]
        response,difference=norm_peak(hi),norm_peak(lo-hi)
        np.testing.assert_allclose([response,difference],[item['response_m'],item['difference_m']],rtol=1e-12)
        assert bool(difference<=.01*response)==item['pass_gate']
    dump(EX/'independent_verification.json',dict(status='PASS',scope=phase,tracks=len(metrics),epochs_per_track=len(sec),
        verified_drag_and_replay=True,verified_initial_state=True,verified_pointwise_SP3_RAC=True,
        numerical_gate_independently_recalculated=True,numerical_gate_passed=validation['passed'],
        six_hour_propagation_completed=full,forecast_validation=False))
    plots(error_rows,force_rows)
    print(json.dumps(dict(metrics=metrics,effects=effects,density=density),indent=2))


def plots(errors,force):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    def make(filename, rows, panels):
        fig,axes=plt.subplots(len(panels),1,figsize=(9,2.8*len(panels)+1),squeeze=False,sharex=True)
        for ax,(field,label) in zip(axes[:,0],panels):
            for name in METHODS:
                rows_m=[r for r in rows if r['method']==name]
                if rows_m:
                    ax.plot([r['seconds']/3600 for r in rows_m],[r[field] for r in rows_m],label=name)
            ax.set_ylabel(label)
            ax.grid(alpha=.25)
        axes[0,0].legend(ncol=4)
        axes[-1,0].set_xlabel('Hours from 06:59:52 UTC')
        fig.suptitle('Swarm-A 2023-03-24 | PROVISIONAL / HINDCAST')
        fig.tight_layout()
        fig.savefig(RES/f'{filename}.png',dpi=145)
        plt.close(fig)

    make('position_error',errors,[('error_m','3D SP3 residual (m)')])
    make('rac_error',errors,[(f'{k}_m',f'{k} (m)') for k in 'RAC'])
    make('density_and_drag',force,[('density_kg_m3','Density (kg/m³)'),('drag_m_s2','Drag norm (m/s²)')])


if __name__=='__main__':
    main()
