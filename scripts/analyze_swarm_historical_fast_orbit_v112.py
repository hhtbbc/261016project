"""Score V112 completed tracks and plot only executed groups."""
import time

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from astropy.time import Time, TimeDelta

from analyze_swarm_density_orbit_replay_v96 import metrics
from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from evaluation.orbit_metrics import rac_errors
from run_swarm_historical_fast_orbit_v112 import EX, RAW, RES, ROOT, SECONDS, core


def gain(baseline, candidate):
    return 100 * (baseline-candidate) / baseline if baseline else None


def plots(series, scores, resources):
    colors={'B0':'#09678c','B3':'#bb4f28'}
    hours=SECONDS/3600
    def save(fig, name):
        fig.savefig(RES/(name+'.png'), dpi=130, bbox_inches='tight')
        plt.close(fig)

    for name, channels, labels in [('position_error',(0,),('3D position error (m)',)),
                                    ('rac_error',(2,3,4),('Radial (m)','Along-track (m)','Cross-track (m)'))]:
        fig, axes=plt.subplots(len(channels),1,figsize=(8,2+1.4*len(channels)),sharex=True,squeeze=False)
        for ax, channel, label in zip(axes[:,0],channels,labels):
            for method, data in series.items():
                ax.plot(hours,data[:,channel],label=method,color=colors[method])
            ax.set_ylabel(label)
            ax.grid(alpha=.2)
        axes[0,0].legend()
        axes[-1,0].set_xlabel('Prediction horizon (h)')
        save(fig, name)

    fig,ax=plt.subplots(figsize=(7,3.4))
    for method in series:
        rows=[r for r in scores if r['method']==method]
        ax.plot([r['hours'] for r in rows],[r['RMS_m'] for r in rows],'-o',label=method,color=colors[method])
    ax.set(xlabel='Prediction horizon (h)',ylabel='Cumulative position RMS (m)',xticks=[1,3,6])
    ax.grid(alpha=.2)
    ax.legend()
    save(fig,'horizon_rms')

    fig,axes=plt.subplots(1,2,figsize=(8,3.4))
    for method,row in resources.items():
        six=next(r['RMS_m'] for r in scores if r['method']==method and r['hours']==6)
        axes[0].scatter(row['compute_propagation_s'],six,label=method,color=colors[method])
        axes[1].bar(method,row['method_preparation_s'],color=colors[method])
    axes[0].set(xscale='log',xlabel='Propagation compute (s, log scale)',ylabel='6 h RMS (m)')
    axes[0].legend()
    axes[1].set(ylabel='Method preparation (s)',title='State continuation: none')
    save(fig,'accuracy_cost')

    fig,axes=plt.subplots(1,3,figsize=(10,3.5))
    for method,data in series.items():
        axes[0].bar(method,data[0,0],color=colors[method])
        axes[1].bar(method,1000*data[0,1],color=colors[method])
        axes[2].plot(hours,data[:,0]-data[0,0],label=method,color=colors[method])
    axes[0].set_ylabel('Initial position error (m)')
    axes[1].set_ylabel('Initial speed-vector error (mm/s)')
    axes[2].set(xlabel='Prediction horizon (h)',ylabel='Change in 3D error from t0 (m)')
    axes[2].legend()
    save(fig,'initial_error_growth')


def analyze():
    start=time.perf_counter()
    conf=core.read_json(EX/'experiment_config.json')
    budgets={m:core.read_json(EX/f'{m}_run.json') for m in ('B0','B3')}
    path=ROOT/conf['reference']
    for asset in (path,path.with_suffix('.HDR')):
        if core.sha(asset)!=conf['assets'][str(asset.relative_to(ROOT))]:
            raise ValueError('Frozen reference identity changed')
    epoch=Time(conf['t0'],scale='utc')
    times=epoch+TimeDelta(SECONDS,format='sec')
    ref=core.load_sp3_reference([path]).take_exact(times)
    if ref.frame!='IGc20':
        raise ValueError('Unexpected scoring frame')
    p,v=core.transform_state(ref.positions_m,ref.velocities_m_s,ref.times,'ITRS','GCRS')
    all_scores,rows,series,resources=[],[],{},{}
    for method, receipt in budgets.items():
        file=RAW/f'full_{method}.npz'
        if receipt['trajectory_SHA256']!=core.sha(file):
            raise ValueError('Frozen trajectory changed')
        with np.load(file,allow_pickle=False) as data:
            state=data['states']
            np.testing.assert_array_equal(data['seconds'],SECONDS)
        np.testing.assert_allclose(state[0],conf['GCRS_si'],rtol=0,atol=1e-8)
        error, velocity, rac=residuals(state,p,v)
        np.testing.assert_allclose(rac,rac_errors(state[:,:3]-p,p,v),atol=1e-9,rtol=0)
        series[method]=np.column_stack((error,velocity,rac))
        scores=metrics(epoch.isot[:10],method,'RK45' if method=='B0' else 'SGP4',SECONDS,error,velocity,rac)
        for row in scores:
            n=row['n']
            rms=np.sqrt(np.sum((state[:n,:3]-p[:n])**2)/n)
            np.testing.assert_allclose(rms,row['RMS_m'],rtol=1e-14)
            row.update(initial_position_m=float(error[0]),initial_velocity_m_s=float(velocity[0]),
                       terminal_signed_A_m=float(rac[n-1,1]),
                       terminal_error_change_from_t0_m=float(error[n-1]-error[0]))
        all_scores.extend(scores)
        rows.extend(dict(method=method,seconds=int(t),position_error_m=e[0],velocity_error_m_s=e[1],
                         radial_m=e[2],along_m=e[3],cross_m=e[4]) for t,e in zip(SECONDS,series[method]))
        resources[method]=dict(method=method,compute_propagation_s=receipt.get('integration_s',receipt.get('sgp4_only_s')),
           propagation_and_method_outputs_s=receipt['wall_s'],method_preparation_s=receipt['method_preparation_s'],
           method_total_wall_s=receipt['worker_wall_s'],shared_input_preparation_s=conf['preparation_s'],
           continuation_s=0,RHS=receipt['nfev'],rhs_density_queries=receipt['successful_rhs_density_queries'],
           output_density_queries=receipt['output_density_queries'],peak_RSS_MiB=receipt['peak_RSS_MiB'])
    lookup={(r['method'],r['hours']):r['RMS_m'] for r in all_scores}
    for row in all_scores:
        row['gain_vs_SGP4_pct']=gain(lookup['B3',row['hours']],row['RMS_m'])
        row['gain_vs_B0_pct']=gain(lookup['B0',row['hours']],row['RMS_m'])
    core.table(RES/'metrics.csv',all_scores)
    core.table(RES/'orbit_and_rac_errors.csv',rows)
    core.table(RES/'resources.csv',list(resources.values()))
    plots(series,all_scores,resources)
    core.dump(EX/'scoring_verification.json',dict(matched_epochs=len(times),reference_frame=ref.frame,
        initial_pv_consistency=True,rac_independent_check=True,rms_independent_check=True,
        scoring_wall_s=time.perf_counter()-start,methods=list(budgets)))
    print(all_scores)


if __name__=='__main__':
    core.configure_time_data()
    analyze()
