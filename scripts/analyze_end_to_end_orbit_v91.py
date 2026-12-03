"""Independent post-processing of the completed V91 arcs, with no fit or propagation."""
from csv import DictReader
from pathlib import Path
from hashlib import sha256
from statistics import median
from math import exp, log, fsum, sqrt
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from astropy.time import Time, TimeDelta
from evaluation.orbit_data import load_sp3_reference
from orbit.frames import configure_time_data, transform_state

from prepare_fourcastden_swarm_observation_v1 import dump, sha
from analyze_fourcastden_swarm_observation_v1 import table

ROOT = Path(__file__).resolve().parents[1]
TAG = 'end_to_end_orbit_prediction_v91'
RES = ROOT/'results'/TAG
EX = ROOT/'experiments'/TAG
RAW = ROOT/'data/raw'/TAG
NAMES = {'A':'SGP4','B':'NRLMSIS 2.1','C':'TIE-GCM','D':'TIE-GCM + history',
         'E':'Direct','F':'Direct + history'}
COLORS = dict(zip(NAMES,['#6b7280','#167249','#2462a6','#11a2b1','#d36528','#9e287e']))
SCOPE = '2023-01-04 06:59:52 UTC | 6 h PROVISIONAL / HINDCAST | Map A | CdA/m 0.0055 m²/kg'


def csv(path):
    with path.open(newline='') as f:
        return list(DictReader(f))


def load(path):
    return json.loads(path.read_text())


def group(rows, key):
    return {k:[r for r in rows if r[key]==k] for k in dict.fromkeys(r[key] for r in rows)}


def close(a,b):
    return np.isclose(float(a),float(b),rtol=1e-12,atol=1e-24)


def verify(arc_rows,density_rows,orbits,density_metrics):
    receipt=load(EX/'frozen_calibration_parameters.json')
    assert sha(RES/'observation_calibration_history.csv')==receipt['calibration_csv_SHA256']
    history=group(csv(RES/'observation_calibration_history.csv'),'method')
    ledger=csv(EX/'data_access_ledger.csv')
    assert [r['stage'] for r in ledger]==['history','evaluation']
    assert int(ledger[0]['last_record'])<int(ledger[1]['first_record'])
    assert ledger[0]['last_UTC']<receipt['cutoff_UTC']<ledger[1]['first_UTC']
    fit_delta={}
    for k,fit in receipt['coefficients'].items():
        selected=[r for r in history[k] if r['used']=='True']
        assert [int(r['id']) for r in selected]==fit['selected_record_ids']
        assert all(r['UTC']<receipt['cutoff_UTC'] and r['quality_flag']=='0' for r in selected)
        b=median(log(float(r['observed_kg_m3']))-log(float(r['background_kg_m3'])) for r in selected)
        fit_delta[k]=abs(exp(.5*b)-fit['applied_multiplier'])
        assert fit_delta[k]<1e-14
    density_delta,orbit_delta={},{}
    check=load(EX/'common_initial_state_receipt.json')
    assert sha(ROOT/'scripts/run_end_to_end_orbit_v91.py')==receipt['code_SHA256']
    configure_time_data()
    path, = (ROOT/'data/raw/swarm_coordinate_orbit_readiness_v1/extracted').glob(
        '*20230104T235942_0203.sp3')
    assert sha(path)==check['sp3_SHA256']
    sp3 = load_sp3_reference([path])
    for k,a in arc_rows.items():
        raw=RAW/f'{k}_trajectory_local.npz'
        if k!='A':
            with np.load(raw,allow_pickle=False) as track:
                initial=track['states'][0].astype('<f8')
                assert sha256(initial.tobytes()).hexdigest()==check['initial_vector_SHA256']
                np.testing.assert_array_equal(track['seconds'],[int(r['seconds']) for r in a])
                epoch = Time(check['UTC'],scale='utc')
                ref = sp3.take_exact(epoch+TimeDelta(track['seconds'],format='sec'))
                xr,vr = transform_state(ref.positions_m,ref.velocities_m_s,ref.times,'ITRS','GCRS')
                delta_r = track['states'][:,:3]-xr
                delta_v = track['states'][:,3:]-vr
                er = xr/np.linalg.norm(xr,axis=1)[:,None]
                ec = np.cross(xr,vr)
                ec /= np.linalg.norm(ec,axis=1)[:,None]
                ea = np.cross(ec,er)
                for label, computed in [
                    ('position_m',np.linalg.norm(delta_r,axis=1)),
                    ('velocity_m_s',np.linalg.norm(delta_v,axis=1)),
                    *((name+'_m',np.sum(delta_r*vector,axis=1))
                       for name,vector in zip('RAC',(er,ea,ec))),
                ]:
                    np.testing.assert_allclose(computed,[float(r[label]) for r in a],
                                               rtol=1e-12,atol=2e-9)
        reconstructed=[sqrt(fsum(float(r[n])**2 for n in ('R_m','A_m','C_m'))) for r in a]
        np.testing.assert_allclose(reconstructed,[float(r['position_m']) for r in a],
                                   rtol=1e-12,atol=1e-12)
        p=sqrt(fsum(v*v for v in reconstructed)/len(a))
        orbit_delta[k]=abs(p-float(orbits[k]['RMS_m']))
        assert close(p,orbits[k]['RMS_m'])
    for k,m in density_metrics.items():
        selected=[r for r in density_rows if r['common']=='True']
        error=[float(r[k+'_kg_m3'])-float(r['observed_kg_m3']) for r in selected]
        rel=[e/float(r['observed_kg_m3']) for e,r in zip(error,selected)]
        rms=sqrt(fsum(q*q for q in error)/len(error))
        relative=sqrt(fsum(q*q for q in rel)/len(rel))
        assert len(selected)==int(m['n'])
        assert close(rms,m['RMSE']) and close(relative,m['relative_RMS'])
        density_delta[k]=abs(rms-float(m['RMSE']))
    return dict(status='PASS',coefficients_multiplier_abs_difference=fit_delta,
                orbit_RMS_abs_difference_m=orbit_delta,density_RMSE_abs_difference_kg_m3=density_delta,
                initial_hash_each_controlled_group=True,independent_raw_SP3_RAC_recheck=True,
                history_future_record_disjoint=True,
                protected_date_arrays_read=0,rank_scope='EXPOSED_SINGLE_DAY_ONLY')


def plot_all(density,arc_rows,dm,om,horizons,resources):
    figdir=RES/'figures'
    figdir.mkdir(exist_ok=False)
    anchor='2023-01-04 01:00–06:59:52 UTC history, 06:59:52–12:59:52 UTC evaluation'
    hour=np.array([float(r['hours']) for r in density])
    obs=np.array([float(r['observed_kg_m3']) for r in density])
    def line(k):
        return np.array([float(r[k+'_kg_m3']) for r in density])
    def box(title,y,x='Hours from orbit start'):
        fig,ax=plt.subplots(figsize=(9,4.4),layout='constrained')
        fig.suptitle(title,fontsize=13)
        ax.set_xlabel(x)
        ax.set_ylabel(y)
        ax.grid(alpha=.25)
        fig.supxlabel(SCOPE,fontsize=8)
        return fig,ax
    def end(fig,name):
        fig.savefig(figdir/(name+'.png'),dpi=145)
        plt.close(fig)
    fig,ax=box('Swarm-A observed and queried density','Density (kg/m³)')
    ax.plot(hour,obs,color='black',lw=.85,label='DNSAPOD product')
    for k in dm:
        ax.plot(hour,line(k),label=NAMES[k],lw=.85,c=COLORS[k])
    ax.legend(ncol=3,fontsize=8)
    ax.set_yscale('log')
    end(fig,'01_density_series')
    fig,ax=box('Causal calibration and evaluation','', 'UTC hour on 2023-01-04')
    cut=6+59/60+52/3600
    ax.hlines(1,1,cut,color='#2462a6',linewidth=12,label='Past only: fit and freeze')
    ax.hlines(1,cut,cut+6,color='#d36528',linewidth=12,label='Propagation and held-back comparison')
    ax.scatter([cut],[1],c='black',zorder=8)
    ax.set_yticks([])
    ax.set_ylim(.85,1.3)
    ax.legend(loc='upper left')
    ax.text(1,.915,anchor,fontsize=8)
    end(fig,'02_temporal_isolation')
    for raw,cor,number in [('C','D','03'),('E','F','04')]:
        if cor not in dm:
            continue
        fig,ax=box(NAMES[raw]+' density error before and after scaling','Signed relative error (%)')
        for k in (raw,cor):
            ax.plot(hour,100*(line(k)/obs-1),label=NAMES[k],c=COLORS[k])
        ax.axhline(0,color='black',lw=.6)
        ax.legend()
        end(fig,number+'_correction')
    fig,ax=box('3D residual relative to SP3ACOM','Position residual (m)')
    for k,a in arc_rows.items():
        ax.plot([int(r['seconds'])/3600 for r in a],[float(r['position_m']) for r in a],label=NAMES[k],c=COLORS[k])
    ax.legend()
    end(fig,'05_orbit_residual')
    fig,axes=plt.subplots(3,1,figsize=(9,7),sharex=True,layout='constrained')
    fig.suptitle('SP3-defined radial / along-track / cross-track residuals')
    for ax,n in zip(axes,'RAC'):
        for k,a in arc_rows.items():
            ax.plot([int(r['seconds'])/3600 for r in a],[float(r[n+'_m']) for r in a],
                    label=NAMES[k],c=COLORS[k])
        ax.set_ylabel(n+' (m)')
        ax.grid(alpha=.25)
    axes[0].legend(ncol=3,fontsize=8)
    axes[-1].set_xlabel('Hours from orbit start')
    fig.supxlabel(SCOPE,fontsize=8)
    end(fig,'06_rac_residual')
    fig,ax=box('Residual at common forecast horizons','3D position residual (m)','Forecast horizon (h)')
    width=.15
    for i,(k,a) in enumerate(horizons.items()):
        items=[r for r in a if int(r['hours']) and r['position_m']]
        ax.bar(np.arange(len(items))+width*(i-len(horizons)/2),
               [float(r['position_m']) for r in items],width,color=COLORS[k],label=NAMES[k])
    ax.set_xticks([0,1,2],['1','3','6'])
    ax.legend(ncol=3,fontsize=8)
    end(fig,'07_horizons')
    fig,ax=box('Density error vs. orbit residual','Whole-window orbit RMS (m)','Density relative RMS (%)')
    for k in dm.keys() & om.keys():
        x,y=100*float(dm[k]['relative_RMS']),float(om[k]['RMS_m'])
        ax.scatter(x,y,c=COLORS[k],label=NAMES[k])
    ax.legend()
    end(fig,'08_density_vs_orbit')
    fig,ax=box('Actual integration wall time','Time (s)','Controlled numeric method')
    ax.bar([NAMES[k] for k in resources],[float(resources[k]['wall_s']) for k in resources],
           color=[COLORS[k] for k in resources])
    ax.tick_params(axis='x',labelrotation=12)
    end(fig,'09_online_cost')
    fig,ax=plt.subplots(figsize=(10,3.1),layout='constrained')
    ax.set_xlim(0,1);ax.set_ylim(0,1);ax.axis('off')
    labels=['TIE-GCM / Direct\nNative density + geometry','Past DNSAPOD\nFixed log-scale correction',
            'H6 + RK45 / drag\nOnline density at arc state','Future DNSAPOD + SP3\nError / cost comparison']
    for i,label in enumerate(labels):
        x=.13+.245*i
        ax.text(x,.50,label,ha='center',va='center',fontsize=9,bbox=dict(boxstyle='round,pad=.45',
                  facecolor='#eff5fd',edgecolor='#2462a6'))
        if i<3:ax.annotate('',xy=(x+.14,.5),xytext=(x+.108,.5),
                          arrowprops=dict(arrowstyle='->',color='#2462a6'))
    ax.set_title('V91 conditional end-to-end prototype')
    fig.supxlabel(SCOPE,fontsize=8)
    end(fig,'10_pipeline')


def main():
    arc_rows=group(csv(RES/'orbit_residual_timeseries.csv'),'method')
    density=csv(RES/'density_timeseries.csv')
    dmetrics={r['method']:r for r in csv(RES/'density_comparison_metrics.csv')
              if r['window']=='prefix_6h' and r['mask']=='common'}
    orbits={r['method']:r for r in csv(RES/'orbit_error_metrics.csv')}
    horizons=group(csv(RES/'orbit_error_by_horizon.csv'),'method')
    resources={r['method']:r for r in csv(RES/'propagation_resource_usage.csv')}
    rac={r['method']:r for r in csv(RES/'rac_error_metrics.csv') if r['component']=='A'}
    dump(EX/'independent_verification.json',verify(arc_rows,density,orbits,dmetrics))
    matrix, effects = [], []
    for k,label in NAMES.items():
        d,o,t=dmetrics.get(k,{}),orbits.get(k,{}),resources.get(k,{})
        h={int(r['hours']):r['position_m'] for r in horizons.get(k,[])}
        matrix.append(dict(method=k,name=label,density_RMSE_kg_m3=d.get('RMSE'),
            density_relative_RMS=d.get('relative_RMS'),density_log_RMS=d.get('log_RMS'),
            h1_m=h.get(1),h3_m=h.get(3),h6_m=h.get(6),orbit_RMS_m=o.get('RMS_m'),
            along_track_RMS_m=rac.get(k,{}).get('RMS_m'),wall_s=t.get('wall_s'),
            status='COMPLETE' if k in orbits else 'NOT_AVAILABLE'))
    for raw,corr in [('C','D'),('E','F')]:
        if not all(k in dmetrics and k in orbits for k in (raw,corr)):
            continue
        sources=[(dmetrics,'RMSE'),(dmetrics,'relative_RMS'),(dmetrics,'log_RMS'),
                 (orbits,'RMS_m'),(orbits,'terminal_m'),(rac,'RMS_m'),
                 (resources,'sampled_drag_mean_m_s2'),(resources,'wall_s')]
        names=['density_RMSE','density_relative_RMS','density_log_RMS','orbit_RMS',
               'terminal_residual','along_track_RMS','mean_sampled_drag','integration_wall']
        for name,(source,metric) in zip(names,sources):
            a,b=(float(source[k][metric]) for k in (raw,corr))
            effects.append(dict(pair=raw+'->'+corr,metric=name,raw=a,corrected=b,
                                change=b-a,improvement_percent=100*(a-b)/a if a!=0 else None))
    table(EX/'method_matrix.csv',matrix)
    if effects:
        table(RES/'paired_calibration_effects.csv',effects)
    plot_all(density,arc_rows,dmetrics,orbits,horizons,resources)
    print(json.dumps(matrix,indent=2))


if __name__=='__main__':
    main()
