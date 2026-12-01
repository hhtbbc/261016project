"""Parse V72 rank stdout and compare observed state transfers, without opening NetCDF."""
import csv
from datetime import datetime, timedelta, timezone
import json
import math
from functools import lru_cache
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from trace_val4_v72 import OUT, LOCAL, ELF, SRC, V71, sha, load, save, require, prior

FIELDS=('TN','O1','O2','HE')
AUX={
'DT_HEAT':('dt.F','total_heat(k,i) = total_heat(k,i)+qm(k,i)',
  ('qm','dudz','dvdz','qji_tn','TN','mbar','km','rkm12')),
'DT_CPTN':('dt.F','cptn(k,i) = cptn(k,i)-expz(k)*total_heat(k,i)',
  ('total_heat','advec_tn','tnsmooth','cp','expz','dtx2inv','TN','mbar')),
'DT_Q':('dt.F','q(k,i) = q(k,i)-expz(k)*qpart(k,i)',
  ('qpart','p','r','rhs','mbar','w_upd','cool_imp','cool_exp')),
'DT_LBC_RHS':('dt.F','rhs(lev0,i) = rhs(lev0,i)-2.*p(lev0,i)*tnlbc(i,lat)',
  ('p','q','r','tnlbc','TN','cptn','expz','dz')),
'DT_TRSOLV_RETURN':('dt.F','call trsolv(p,q,r,rhs,tn_upd',
  ('p','q','r','rhs','TN','tnsmooth','advec_tn','mbar')),
'TRI_DIV_PIVOT':('trsolv.F','w2(k-1,i) = c(k-1,i) / w1(k-1,i)',
  ('c_previous','pivot_previous','a','b','rhs')),
'TRI_SUB_PIVOT':('trsolv.F','w1(k,i) = b(k,i) - w1(k,i)',
  ('a','b','w2_previous','pivot_previous','rhs')),
'TRI_FORWARD_RHS':('trsolv.F','w3(k,i) = w3(k,i) / w1(k,i)',
  ('a','rhs','w3_previous','pivot','b')),
'TRI_BACKSUB':('trsolv.F','x(k,i) = w3(k,i) - x(k,i)',
  ('w3','w2','x_next','pivot','rhs')),
}


def numeric(token):
    token=re.sub(r'(?<=\d)([+-]\d{3})$',r'E\1',token) if 'E' not in token else token
    value=float(token)
    return value if math.isfinite(value) else str(value)


def finite(value):
    return isinstance(value,(float,int)) and math.isfinite(value)


def integer(keys,x):
    return dict(zip(keys,map(int,x),strict=True))


def timestamp(x):
    year,day=map(int,x[:2])
    return (datetime(year,1,1,tzinfo=timezone.utc)+timedelta(days=day-1,seconds=float(x[2]))).isoformat()


def values(keys,x):
    return dict(zip(keys,map(numeric,x),strict=True))


@lru_cache(maxsize=None)
def identify(stage):
    if stage not in AUX:
        return {}
    filename,statement,operands=AUX[stage]
    lines=(SRC/filename).read_text().splitlines()
    matching=[i for i,line in enumerate(lines,1) if line.lstrip().startswith(statement)]
    require(len(matching)==1,'Source statement identity '+stage)
    return dict(source=filename,line=matching[0],statement=statement)


def parse(work):
    stages,states,aux,stops,prior_stops=[],[],[],[],[]
    logs={}
    for rank in range(4):
        p=work/f'rank_{rank:03d}.log'
        logs[p.name]=sha(p)
        for line in p.read_text(errors='replace').splitlines():
            m=re.search(r'\bV72_(STAGE|STATE|AUX|STOP_STATE|STOP_AUX)\s+(.*)',line)
            if not m:
                if 'V71_STOP_' in line or 'V70_GEO_INPUT' in line:
                    prior_stops.append(line.strip())
                continue
            kind=m[1]
            phase,r,step,*x=m[2].split()
            require(int(r)==rank,'Rank log mismatch')
            row=dict(phase=phase,rank=rank,step=int(step))
            if kind=='STAGE':
                row.update(UTC=timestamp(x))
                row.update(integer(('itp','itc','guard_slot','mask','lon0','lon1','lat0','lat1'),x[3:]))
                stages.append(row)
            elif kind=='STATE':
                row.update(integer(('i','j','k','slot'),x[:4]))
                row['owned']=x[4]=='T'
                row.update(values((*FIELDS,'N2_closure',*(v+'_NM' for v in FIELDS)),x[5:14]))
                for name,test in zip(FIELDS,x[14:],strict=True):
                    require((test=='T')==finite(row[name]),'Independent finite flag')
                if all(finite(row[k]) for k in ('O1','O2','HE')):
                    require(math.isclose(row['N2_closure'],1-row['O2']-row['O1']-row['HE'],abs_tol=1e-15),
                            'Independent N2 closure')
                states.append(row)
            else:
                if kind.startswith('STOP'):
                    row.update(UTC=timestamp(x))
                    x=x[3:]
                if kind=='STOP_STATE':
                    row.update(integer(('i','j','k','slot','field_code'),x[:5]))
                    row.update(values(FIELDS,x[5:]))
                    row['field']=FIELDS[row['field_code']-1]
                    require(not finite(row[row['field']]),'Nonfinite target')
                else:
                    row.update(integer(('i','j','k','itp','itc'),x[:5]))
                    row['value']=numeric(x[5])
                    row.update(identify(phase))
                    _,_,operands=AUX[phase]
                    quantities=[numeric(v) for v in x[6:]]
                    require(len(quantities)==8,'Full operand record')
                    row['operands']=dict(zip(operands,quantities))
                    if kind=='STOP_AUX':
                        require(not finite(row['value']),'Nonfinite thermal quantity')
                if kind.startswith('STOP'):
                    stops.append(row|dict(kind=kind,raw=line.strip()))
                else:
                    aux.append(row)
    return stages,states,aux,stops,prior_stops,logs


def exchanges(states,stages):
    bystage={(r['phase'],r['rank'],r['step']):r for r in stages}
    at={(r['phase'],r['rank'],r['step'],r['i'],r['j'],r['k'],r['slot']):r for r in states}
    rows=[]
    for step in sorted({r['step'] for r in states}):
        for label,before,after,slot_key,owner,ghost,oi,gi in (
             ('longitude_halo','POST_LAT','POST_LON','itp',3,2,39,39),
             ('periodic','PRE_PERIODIC','POST_PERIODIC','itc',3,2,73,1)):
            a=bystage.get((after,owner,step))
            b=bystage.get((after,ghost,step))
            if not a or not b:
                continue
            s=a[slot_key]
            require(s==b[slot_key],'Same communicating slot')
            for k in range(1,30):
                old=at.get((before,owner,step,oi,31,k,s))
                prev=at.get((before,ghost,step,gi,31,k,s))
                new=at.get((after,ghost,step,gi,31,k,s))
                own_after=at.get((after,owner,step,oi,31,k,s))
                if not all((old,prev,new,own_after)):
                    continue
                for v in FIELDS:
                    vals=[r[v] for r in (old,own_after,prev,new)]
                    diff=vals[0]-vals[3] if finite(vals[0]) and finite(vals[3]) else None
                    rows.append(dict(step=step,exchange=label,j=31,k=k,slot=s,variable=v,owner_rank=owner,
                        owner_i=oi,ghost_rank=ghost,ghost_i=gi,owner_before=vals[0],owner_after=vals[1],
                        ghost_before=vals[2],ghost_after=vals[3],owner_send_minus_ghost_after=diff))
    return rows


def transitions(states,stages):
    at={(r['phase'],r['rank'],r['step'],r['i'],r['j'],r['k'],r['slot']):r for r in states}
    st={(r['phase'],r['rank'],r['step']):r for r in stages}
    modes={
        'POST_DT':('PRE_DT',('TN',),'itp','itc'),
        'POST_COMP':('PRE_COMP',('O1','O2','HE'),'itp','itc'),
        'POST_PERIODIC':('PRE_PERIODIC',FIELDS,'itc','itc'),
        'POST_ROTATION':('PRE_ROTATION',FIELDS,'itc','itp'),
    }
    rows=[]
    for row in states:
        if row['phase'] not in modes:
            continue
        start,fields,old_slot,new_slot=modes[row['phase']]
        phase,rank,step,i,j,k,s=(row[key] for key in ('phase','rank','step','i','j','k','slot'))
        pre=st.get((start,rank,step))
        post=st[phase,rank,step]
        if not pre or post[new_slot]!=s:
            continue
        before=at.get((start,rank,step,i,j,k,pre[old_slot]))
        if before is None:
            continue
        for field in fields:
            a,b=before[field],row[field]
            rows.append(dict(step=step,UTC=post['UTC'],rank=rank,i=i,j=j,k=k,variable=field,
                before_phase=start,after_phase=phase,before_slot=pre[old_slot],after_slot=s,
                before=a,after=b,difference=b-a if finite(a) and finite(b) else None))
    return rows


def table(name,rows):
    if not rows:
        return
    headers=list(dict.fromkeys(k for row in rows for k in row))
    with (OUT/name).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=headers,lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def figures(states,exchange,stages,hits):
    if not states:
        return
    directory=OUT/'figures'
    require(directory.resolve()==directory,'Figure path')
    directory.mkdir()
    labels=list(dict.fromkeys(r['phase'] for r in stages if r['rank']==3))
    bystage={(r['phase'],r['rank'],r['step']):r for r in stages}
    fig,axes=plt.subplots(2,2,figsize=(13,8))
    for field,ax in zip(FIELDS,axes.flat):
        for slot in (1,2):
            for rank,i in ((2,1),(3,39),(3,73)):
                rows=[r for r in states if r['rank']==rank and r['i']==i and r['j']==31
                      and r['k']==1 and r['slot']==slot and r['phase'] in labels]
                x=[r['step']+labels.index(r['phase'])/(len(labels)+1) for r in rows]
                y=[r[field] if finite(r[field]) else np.nan for r in rows]
                ax.plot(x,y,'.-',label=f'R{rank} i={i} slot {slot}')
        ax.ticklabel_format(useOffset=False,axis='x')
        ax.set(title=field+' at level 1',xlabel='Step plus phase order',ylabel='K' if field=='TN' else 'Mass mixing ratio')
    axes[0,0].legend(fontsize=7,ncol=2)
    fig.tight_layout()
    fig.savefig(directory/'state_and_slots.png',dpi=145)
    plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(11,7))
    for field,ax in zip(FIELDS,axes.flat):
        for stage,marker,slot in (('PRE_DYNAMICS','o','itp'),('POST_DYNAMICS','x','itc')):
            rows=[r for r in states if r['rank']==3 and r['i']==39 and r['j']==31 and
                    r['phase']==stage and finite(r[field]) and (field!='TN' or r['k']<29) and
                    r['slot']==bystage[stage,r['rank'],r['step']][slot]]
            for step in sorted({r['step'] for r in rows}):
                data=[r for r in rows if r['step']==step]
                ax.plot([r[field] for r in data],[r['k'] for r in data],marker=marker,
                        label=f'{stage} {step}',ms=3)
        ax.set(title=field,xlabel='K' if field=='TN' else 'Mass mixing ratio',ylabel='Level')
        if field=='TN':
            ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(directory/'dynamics_profiles.png',dpi=145)
    plt.close(fig)
    if exchange:
        fig,axes=plt.subplots(2,2,figsize=(11,7))
        for v,ax in zip(FIELDS,axes.flat):
            for kind in ('longitude_halo','periodic'):
                a=[r for r in exchange if r['variable']==v and r['exchange']==kind and r['k']<29
                   and finite(r['owner_before']) and finite(r['ghost_before']) and finite(r['ghost_after'])]
                if not a:
                    continue
                ax.scatter([r['owner_before']-r['ghost_before'] for r in a],
                           [r['owner_send_minus_ghost_after'] for r in a],s=9,label=kind)
            ax.set(title=v,xlabel='Owner before − ghost before',ylabel='Owner sent − ghost after')
            ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(directory/'communication.png',dpi=145)
        plt.close(fig)
    if hits:
        fig,ax=plt.subplots(figsize=(7,3.5))
        x=[r['i'] for r in hits]
        y=[r['j'] for r in hits]
        ax.scatter(x,y,color='crimson')
        for r in hits:
            ax.annotate(f"rank {r['rank']}, k={r['k']}, {r['phase']}",
                        (r['i'],r['j']),xytext=(7,5),textcoords='offset points')
        ax.set(xlim=(0,77),ylim=(0,37),xlabel='Global model i',ylabel='Global model j',
               title='Observed first-stop locations')
        fig.tight_layout()
        fig.savefig(directory/'first_nonfinite.png',dpi=145)
        plt.close(fig)


def main():
    work=LOCAL/'repro'
    receipt=load(OUT/'run_receipt.json')
    build=load(OUT/'build_manifest.json')
    claim=load(OUT/'execution_claim.json')
    require(receipt['run_id']==claim['run_id'] and receipt['cleanup'] and
        sha(ELF)==build['production_SHA256']==prior.old.ELF_SHA and
        sha(work/'status.json')==receipt['status_SHA256'],'Run provenance')
    require(load(work/'launch_once.json')['launch_count']==1 and
            sum(json.loads(line).get('event')=='launched' for line in
                (work/'events.jsonl').read_text().splitlines())==1,'One actual launch')
    stages,states,aux,hits,fallback,logs=parse(work)
    comparisons=exchanges(states,stages)
    table('stages.csv',stages)
    table('states.csv',states)
    table('communication.csv',comparisons)
    updates=transitions(states,stages)
    table('state_transitions.csv',updates)
    rotations=[r for r in updates if r['after_phase']=='POST_ROTATION']
    same_slot=sum(r['before_slot']==r['after_slot'] and r['difference']==0 for r in rotations)
    if aux:
        table('thermal_intermediates.csv',[r|{'operands':json.dumps(r['operands'])} for r in aux])
    x=[abs(r['owner_send_minus_ghost_after']) for r in comparisons if r['owner_send_minus_ghost_after'] is not None]
    fields_v71={'TN':'TN_K','O1':'O1_mmr','O2':'O2_mmr','HE':'HE_mmr'}
    with (V71/'inputs.csv').open() as f:
        reference={(int(r['rank']),int(r['step']),int(r['i']),int(r['j']),int(r['k'])):r
                   for r in csv.DictReader(f)}
    pre_slots={(r['rank'],r['step']):r['itp'] for r in stages if r['phase']=='PRE_ADDIAG'}
    ref_counts=dict(finite_comparisons=0,exact_matches=0,finite_max_abs_by_field=dict.fromkeys(FIELDS,0.))
    for row in states:
        if row['phase']!='PRE_ADDIAG' or row['slot']!=pre_slots[row['rank'],row['step']]:
            continue
        key=tuple(row[k] for k in ('rank','step','i','j','k'))
        if key not in reference:
            continue
        for field in FIELDS:
            actual=row[field]
            expected=numeric(reference[key][fields_v71[field]])
            if finite(actual) and finite(expected):
                diff=abs(actual-expected)
                ref_counts['finite_comparisons']+=1
                ref_counts['exact_matches']+=int(diff==0)
                m=ref_counts['finite_max_abs_by_field']
                m[field]=max(m[field],diff)
    first_step=min((r['step'] for r in hits),default=None)
    phase_table={(r['phase'],r['rank'],r['step']):r for r in stages}
    first_bad={}
    for row in states:
        phase=phase_table[row['phase'],row['rank'],row['step']]
        if not (row['slot']==phase['guard_slot'] and row['owned'] and
                (3<=row['i']<=74 or phase['mask']==7)):
            continue
        for index,field in enumerate(FIELDS):
            if (index==0 and phase['mask']==2) or (index>0 and phase['mask']==1):
                continue
            if not finite(row[field]):
                previous=first_bad.get(field)
                if previous is None or row['step']<previous['step']:
                    first_bad[field]=row|{'UTC':phase['UTC']}
    summary=dict(V71_comparable_PRE_ADDIAG=ref_counts,observed_invalid_target_active_slots=first_bad,run_id=receipt['run_id'],first_stop_step=first_step,stops=hits,V71_fallback=fallback,
        stages_by_rank={str(rank):[r for r in stages if r['rank']==rank][-1:] for rank in range(4)},
        state_rows=len(states),stage_rows=len(stages),aux_rows=len(aux),
        rotation_comparisons=len(rotations),rotation_same_value_and_physical_slot=same_slot,
        communication_pairs=len(comparisons),finite_comparison_max_error=max(x) if x else None,
        communication_by_kind={k:sum(r['exchange']==k for r in comparisons)
                               for k in ('longitude_halo','periodic')},
        rank_logs_SHA256=logs,production_sha256=sha(ELF),DEN_decodes=0)
    save(OUT/'first_nonfinite_evidence.json',summary)
    figures(states,comparisons,stages,hits)
    print(json.dumps(summary,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
