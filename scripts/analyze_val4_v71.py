"""Verify rank logs, reconstruct height algebra, and plot actual VAL4 probes."""
import csv
from datetime import datetime, timedelta, timezone
import math
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from trace_val4_v71 import OUT, LOCAL, ELF, sha, require, load, save, old

PEER_GROUPS=(('PRE_LAT','POST_LAT','lat'),('PRE_LON','POST_LON','lon'))


def scalar(s):
    if s in ('T','F'):
        return s=='T'
    x=float(s)
    return x if math.isfinite(x) else s


def table(filename,rows):
    with (OUT/filename).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def main():
    work=LOCAL/'repro'
    receipt=load(OUT/'run_receipt.json')
    build=load(OUT/'build_manifest.json')
    require(sha(ELF)==build['production_SHA256']==old.ELF_SHA and
            sha(work/'status.json')==receipt['status_SHA256'] and receipt['cleanup'],'Provenance')
    require(load(work/'launch_once.json')['launch_count']==1 and
            sum(load_line(line).get('event')=='launched' for line in
                (work/'events.jsonl').read_text().splitlines())==1,'One actual launch')
    layers,columns,grids,stages,inputs,hits=[],[],[],[],[],[]
    logs={}
    for rank in range(4):
        f=work/f'rank_{rank:03d}.log'
        logs[f.name]=sha(f)
        for line in f.read_text().splitlines():
            m=re.search(r'\bV71_([A-Z_]+)\s+(.*)',line)
            if not m:
                continue
            kind=m[1]
            xs=m[2].split()
            phase=xs.pop(0) if kind in ('STAGE','GRID','STOP_GRID') else ''
            r,step=map(int,xs[:2])
            require(r==rank,'Log rank')
            row=dict(rank=r,step=step)
            x=xs[2:]
            if kind in ('STAGE','COLUMN'):
                year,doy=map(int,x[:2])
                stamp=datetime(year,1,1,tzinfo=timezone.utc)+timedelta(days=doy-1,seconds=float(x[2]))
                row['UTC']=stamp.isoformat()
                x=x[3:]
            if kind=='COLUMN':
                row.update(zip(('i','j','lev0','lev1','first_bad_k'),map(int,x[:5])))
                row.update(zip(('z_lbc_cm','dz','dzgrav'),map(scalar,x[5:])))
                columns.append(row)
            elif kind=='LAYER':
                row.update(zip(('i','j','k'),map(int,x[:3])))
                row.update(zip(('TN_K','O2_mmr','O1_mmr','HE_mmr','N2_mmr','reciprocal_mass_recomputed',
                                'barm_k','barm_k1','barm_mean','increment_cm','Z_k_cm','Z_k1_cm',
                                'TN_finite','increment_finite','Z_k1_finite'),map(scalar,x[3:])))
                layers.append(row)
            elif kind=='INPUT':
                row.update(zip(('i','j','k'),map(int,x[:3])))
                row.update(zip(('TN_K','O2_mmr','O1_mmr','HE_mmr','N2_mmr','barm_interface'),map(scalar,x[3:])))
                inputs.append(row)
            elif kind=='GRID':
                row.update(phase=phase)
                row.update(zip(('i','j','k'),map(int,x[:3])))
                row.update(zip(('owned','Z_cm','finite'),map(scalar,x[3:])))
                grids.append(row)
            elif kind=='STAGE':
                row.update(phase=phase)
                row.update(zip(('itp','lon0','lon1','lat0','lat1'),map(int,x)))
                stages.append(row)
            elif kind.startswith('STOP'):
                hits.append(row|dict(kind=kind,phase=phase,raw=line.strip()))
    require(hits and layers and grids,'Actual diagnostic samples')
    failure=min(h['step'] for h in hits)
    bad=[r for r in layers if not r['Z_k1_finite']]
    require(bad and all(r['step']==failure for r in bad),'Observed height transition')
    cc={(r['rank'],r['step'],r['i'],r['j']):r for r in columns}
    max_step_error=0.
    for r in layers:
        if r['Z_k1_finite']:
            c=cc[r['rank'],r['step'],r['i'],r['j']]
            recomputed=(c['dz']/c['dzgrav'])*(r['TN_K']/r['barm_mean'])
            diff=abs(recomputed-r['increment_cm'])
            require(math.isclose(recomputed,r['increment_cm'],rel_tol=1e-13) and
                    math.isclose(r['Z_k_cm']+r['increment_cm'],r['Z_k1_cm'],rel_tol=1e-13),
                    'Height recurrence')
            max_step_error=max(max_step_error,diff)
    lookup={(r['step'],r['phase'],r['rank'],r['i'],r['j'],r['k']):r for r in grids}
    owners={(r['step'],r['phase'],r['i'],r['j'],r['k']):r for r in grids if r['owned']}
    bounds={(r['rank'],r['step']):r for r in stages if r['phase']=='PRE_ADDIAG'}
    pairs=[]
    for start,end,axis in PEER_GROUPS:
        for g in grids:
            if g['phase']!=end or g['owned'] or g['step']>=failure:
                continue
            step,r,i,j,k=(g[n] for n in ('step','rank','i','j','k'))
            box=bounds[r,step]
            if axis=='lat':
                if not (box['lon0']<=i<=box['lon1'] and not box['lat0']<=j<=box['lat1']):
                    continue
            elif not (box['lat0']<=j<=box['lat1'] and not box['lon0']<=i<=box['lon1']):
                continue
            before=lookup.get((step,start,r,i,j,k))
            own0=owners.get((step,start,i,j,k))
            own1=owners.get((step,end,i,j,k))
            if not (before and own0 and own1 and all(x['finite'] for x in (before,g,own0,own1))):
                continue
            pairs.append(dict(step=step,exchange=axis,i=i,j=j,k=k,owner=own1['rank'],ghost_rank=r,
                              owner_before_cm=own0['Z_cm'],owner_after_cm=own1['Z_cm'],
                              ghost_before_cm=before['Z_cm'],ghost_after_cm=g['Z_cm'],
                              owner_minus_ghost_after_cm=own1['Z_cm']-g['Z_cm']))
    require(pairs,'Explicit owner/ghost observations')
    polar=[]
    for g in grids:
        if g['phase']!='POST_POLE' or g['step']>=failure or g['j'] not in (0,37):
            continue
        key=tuple(g[n] for n in ('rank','i','j','k'))
        b=lookup.get((g['step'],'POST_ADDIAG',*key))
        if b and b['finite'] and g['finite']:
            polar.append(dict(step=g['step'],rank=g['rank'],i=g['i'],j=g['j'],k=g['k'],
                              before_cm=b['Z_cm'],after_cm=g['Z_cm'],delta_cm=g['Z_cm']-b['Z_cm']))
    require(polar,'Observed polar snapshots')
    table('polar.csv',polar)
    phases=[r for r in stages if r['step']==failure]
    pre=[r for r in layers if r['step']==failure-1]
    require(len(pre)==56 and len(bad)==2,'Two actual columns and preceding profiles')
    for filename,rows in [('layers.csv',layers),('columns.csv',columns),('inputs.csv',inputs),
                          ('stages.csv',stages),('grid.csv',grids),('owner_ghost.csv',pairs)]:
        table(filename,rows)
    maximum=max(abs(r['owner_minus_ghost_after_cm']) for r in pairs)
    evidence=dict(run_id=receipt['run_id'],failure_step=failure,first_bad_layers=bad,
        fault_columns=[c for c in columns if c['step']==failure],stops=hits,phases_on_failure=phases,
        checked_finite_increments=len(layers)-len(bad),max_recomputed_increment_error_cm=max_step_error,
        paired_owner_ghost_samples=len(pairs),matched_exchange_max_abs_cm=maximum,
        polar_sample_count=len(polar),polar_max_change_cm=max(abs(r['delta_cm']) for r in polar),
        exchange_by_axis={axis:dict(samples=sum(r['exchange']==axis for r in pairs),
            max_pre_difference_cm=max(abs(r['owner_before_cm']-r['ghost_before_cm'])
                                      for r in pairs if r['exchange']==axis))
            for axis in ('lat','lon')},
        previous_step=failure-1,rank_logs_SHA256=logs,production_SHA256=sha(ELF),DEN_decodes=0)
    save(OUT/'first_nan_evidence.json',evidence)
    figures(pre,bad,pairs,stages,failure)
    print('V71 verified',failure,len(layers),len(pairs),maximum)


def load_line(line):
    import json
    return json.loads(line)


def figures(pre,bad,pairs,stages,failure):
    directory=OUT/'figures'
    require(directory.resolve()==directory,'Figure path')
    directory.mkdir()
    fig,axes=plt.subplots(1,4,figsize=(12,4),sharey=True)
    for rank in (2,3):
        subset=[r for r in pre if r['rank']==rank]
        k=[r['k'] for r in subset]
        for ax,key,label in zip(axes,('TN_K','barm_mean','increment_cm','Z_k1_cm'),
                                   ('TN (K)','Layer-mean mass (g/mol)','Height increment (cm)','Z(k+1) (cm)')):
            ax.plot([r[key] for r in subset],k,label=f'rank {rank}')
            ax.set_xlabel(label)
        for ax in axes:
            ax.axhline(1,color='crimson',alpha=.4)
    axes[0].set_ylabel('Increment input layer k')
    axes[0].legend()
    fig.suptitle(f'Step {failure-1}: last finite profiles; first NaN at k=1 → Z(2) on step {failure}')
    fig.tight_layout()
    fig.savefig(directory/'vertical_profiles.png',dpi=145)
    plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    for name in ('lat','lon'):
        a=[r for r in pairs if r['exchange']==name]
        axes[0].scatter([r['step'] for r in a],[r['owner_before_cm']-r['ghost_before_cm'] for r in a],
                        s=8,label=name)
        axes[1].scatter([r['step'] for r in a],[r['owner_minus_ghost_after_cm'] for r in a],s=8,label=name)
    for ax,title in zip(axes,('Before relevant exchange','After relevant exchange')):
        ax.set(xlabel='Step',ylabel='Owner minus ghost Z (cm)',title=title)
        ax.legend()
    fig.tight_layout()
    fig.savefig(directory/'halo_exchange.png',dpi=145)
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4))
    for r in stages:
        if r['step']!=failure or r['phase']!='PRE_ADDIAG':
            continue
        a,b,c,d=[r[k] for k in ('lon0','lon1','lat0','lat1')]
        ax.add_patch(plt.Rectangle((a-.5,c-.5),b-a+1,d-c+1,fill=False))
        ax.text((a+b)/2,(c+d)/2,f"rank {r['rank']}",ha='center')
    ax.scatter([r['i'] for r in bad],[r['j'] for r in bad],color='crimson',label='First height NaN')
    ax.set(xlim=(0,77),ylim=(0,37),xlabel='Global model i',ylabel='Global model j')
    ax.legend()
    fig.tight_layout()
    fig.savefig(directory/'rank_fault_locations.png',dpi=145)
    plt.close(fig)


if __name__=='__main__':
    main()
