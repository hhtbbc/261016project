"""Plot V70 training, archive associations and any acquired validation evidence."""
import csv
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]/'experiments'
AI=ROOT/'thermosphere_trend_residual_v70'
FEATURE=ROOT/'thermosphere_historical_geomagnetic_features_v70'
TREND='LT-AlignedDampedTrend'
SEEDS=(42,43,44)


def rows(path):
    return list(csv.DictReader(path.open()))


def write(fig,folder,name):
    figures=folder/'figures'
    path=figures/name
    if path.resolve()!=path or path.exists():
        raise ValueError(f'Unexpected output {path}')
    figures.mkdir(exist_ok=True)
    fig.savefig(path,dpi=135,bbox_inches='tight')
    plt.close(fig)


def training():
    fig,axes=plt.subplots(1,2,figsize=(10,3.7))
    for seed in SEEDS:
        log=rows(AI/f'loss_TREND_{seed}.csv')
        steps=[int(r['step']) for r in log]
        loss=[float(r['log_MAE']) for r in log]
        axes[0].plot(steps,loss,alpha=.5,label=f'Seed {seed}')
        fixed=rows(AI/f'fixed_training_diagnostic_TREND_{seed}.csv')
        axes[1].plot([int(r['step']) for r in fixed],[float(r['log_RMSE']) for r in fixed],
                     marker='o',label=f'Seed {seed}')
    axes[0].set(ylabel='Area-weighted log MAE',title='Sampled training loss')
    axes[1].set(ylabel='Area-weighted log RMSE',title='Frozen TRAIN window 0')
    for ax in axes:
        ax.set_xlabel('Optimizer updates')
        ax.legend()
    write(fig,AI,'training.png')


def features():
    data=rows(FEATURE/'train_window_residuals.csv')
    fig,axes=plt.subplots(2,3,figsize=(11,6),sharey=True)
    for i,metric in enumerate(('Kp_mean_1','ap_mean_1')):
        for j,h in enumerate((1,3,6)):
            ax=axes[i,j]
            subset=[r for r in data if r['lead']==str(h) and r['domain']=='global']
            for event in sorted({r['event_id'] for r in subset}):
                event_rows=[r for r in subset if r['event_id']==event and r[metric]]
                ax.scatter([float(r[metric]) for r in event_rows],
                           [float(r['residual_RMS']) for r in event_rows],s=8,alpha=.55,label=event)
            ax.set_xlabel(f'{metric.split("_")[0]} in latest completed bin')
            ax.set_title(f'+{h}h')
            if j==0:
                ax.set_ylabel('Trend residual log RMS')
    handles,labels=axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='upper center',bbox_to_anchor=(.5,.99),ncol=3,fontsize=8)
    fig.suptitle('D5 TRAIN only | definitive archive, publication time unverified',y=1.06)
    fig.tight_layout()
    write(fig,FEATURE,'kp_ap_train_residuals.png')


def validation():
    global_rows=rows(AI/'global_metrics.csv')
    events=sorted({r['group'] for r in global_rows})
    methods=list(dict.fromkeys(r['method'] for r in global_rows))
    leads=(1,3,6)

    def read_index(filename,mask='common'):
        return {(r['group'],r['method'],int(r['lead']),r['domain']):r
                for r in rows(AI/filename) if r['group_key']=='event_id' and r['mask']==mask}

    data=read_index('global_metrics.csv')
    fig,axes=plt.subplots(1,len(events),figsize=(13,4),squeeze=False)
    for ax,event in zip(axes[0],events):
        for model in methods:
            ax.plot(leads,[float(data[event,model,h,'global']['log_rmse']) for h in leads],
                    marker='o',label=model)
        ax.set(title=event,xlabel='Lead (h)',ylabel='Area-weighted log RMSE')
    axes[0,-1].legend(loc='center left',bbox_to_anchor=(1.02,.5),fontsize=8)
    write(fig,AI,'all_lead_log_rmse.png')
    shown=(TREND,*(f'ALIGNED_{s}' for s in SEEDS),*(f'TREND_{s}' for s in SEEDS))
    fig,axes=plt.subplots(1,len(events),figsize=(11,4),squeeze=False)
    for ax,event in zip(axes[0],events):
        ax.bar(shown,[float(data[event,model,1,'global']['log_rmse']) for model in shown],
               color=['#666666']+['#2c7fb8']*3+['#31a354']*3)
        ax.set(title=event,ylabel='+1h area-weighted log RMSE')
        ax.tick_params(axis='x',rotation=45,labelsize=8)
    write(fig,AI,'primary_plus1_log_rmse.png')

    pairs=rows(AI/'paired_seed_comparison.csv')
    fig,axes=plt.subplots(1,len(events),figsize=(10,3.7),squeeze=False)
    for ax,event in zip(axes[0],events):
        for seed in SEEDS:
            x=[r for r in pairs if r['event']==event and int(r['seed'])==seed]
            ax.plot([int(r['lead']) for r in x],[float(r['pct_vs_physical']) for r in x],
                    marker='o',label=f'Seed {seed}')
        ax.axhline(0,color='black',lw=.7)
        ax.set(title=event,xlabel='Lead (h)',ylabel='Change vs trend (%)')
        ax.legend()
    write(fig,AI,'paired_trend_difference.png')
    for filename,domains,out in (
        ('layer_metrics.csv',[f'ilev_{l:02}' for l in range(29)],'layer_log_rmse.png'),
        ('regional_metrics.csv',['low_density','south_polar','north_polar'],'regional_log_rmse.png')):
        index=read_index(filename)
        fig,axes=plt.subplots(1,len(events),figsize=(12,4),squeeze=False)
        for ax,event in zip(axes[0],events):
            for model in (TREND,*(f'TREND_{s}' for s in SEEDS)):
                ax.plot(domains,[float(index[event,model,1,d]['log_rmse']) for d in domains],label=model)
            ax.set(title=event,ylabel='+1h log RMSE')
            ax.tick_params(axis='x',rotation=90,labelsize=7)
            ax.legend(fontsize=8)
        write(fig,AI,out)
    energy=[r for r in rows(AI/'residual_energy_decomposition.csv') if r['group_key']=='event_id'
            and r['domain']=='global' and r['method'].startswith('TREND_')]
    fig,axes=plt.subplots(1,len(events),figsize=(11,4),squeeze=False)
    for ax,event in zip(axes[0],events):
        for name in ('twice_cross','energy','gain'):
            values=[np.mean([float(r[name]) for r in energy if r['group']==event and int(r['lead'])==h])
                    for h in leads]
            ax.plot(leads,values,marker='o',label=name)
        ax.axhline(0,color='black',lw=.7)
        ax.set(title=event,xlabel='Lead (h)',ylabel='Mean log squared error term')
        ax.legend()
    write(fig,AI,'residual_energy.png')


def trace():
    root=ROOT/'thermosphere_val4_zpot_mag_trace_v70'
    evidence=json.loads((root/'first_nonfinite_evidence.json').read_text())
    first=evidence['earliest_observed']
    if not first:
        return
    steps=[('GEO_INPUT','Geographic Z\nat dynamo entry'),
           ('BEFORE_GEO_PACK','Vertical extension\nbefore packing'),
           ('GEO_PACK','ESMF source\narray'),
           ('AFTER_ESMF_SMM','ESMF magnetic\ndestination'),
           ('MAG_POINTER','Magnetic array\npointer'),
           ('INVALID_ACOS','Dipole ratio\nbefore acos')]
    fig,ax=plt.subplots(figsize=(12,3))
    ax.axis('off')
    observed=[k for k,(stage,_) in enumerate(steps) if stage==first['stage']]
    for i,(_,label) in enumerate(steps):
        color='#ae2929' if i in observed else '#565656'
        ax.text((i+.5)/len(steps),.5,label,ha='center',va='center',
                transform=ax.transAxes,color=color,fontsize=10,
                bbox={'boxstyle':'round','facecolor':'#f5f5f5','edgecolor':color})
        if i<len(steps)-1:
            ax.annotate('',xy=((i+1.15)/len(steps),.5),xytext=((i+.85)/len(steps),.5),
                        xycoords=ax.transAxes,arrowprops={'arrowstyle':'->','color':'#777'})
    title=f"VAL4 DEBUG_ONLY | {first['stage']} | rank {first['rank']} | step {first['step']}"
    if first.get('UTC'):
        title+=f" | {first['UTC']}"
    ax.set_title(title)
    write(fig,root,'first_observed_nonfinite.png')


if __name__=='__main__':
    {'training':training,'features':features,'validation':validation,'trace':trace}[sys.argv[1]]()
