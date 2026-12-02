"""Independently parse the single VAL4 Joule-heating diagnostic run."""
import csv
from datetime import datetime,timedelta,timezone
import json
import math
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from trace_val4_v73 import OUT,LOCAL,ELF,V72,sha,load,save,require,prior

INPUTS=('lam1_k','lam1_k1','ui_k','ui_k1','vi_k','vi_k1','wi_k','wi_k1',
        'un_k','vn_k','omega_k','omega_k1','barm_k','barm_k1','tn_k','grav','gask','joulefac')
OPERATIONS={'DENOM':(158,'diagnostic denominator for scale height'),'SCALE':(158,'scheight'),
    'ZONAL':(160,'vel_zonal'),'MERID':(161,'vel_merid'),'VERT':(162,'vel_vert'),
    'RAW':(168,'qji_tn initial write'),'FINAL':(173,'qji_tn multiplied by joulefac')}


def numeric(token):
    value=float(re.sub(r'(?<=\d)([+-]\d{3})$',r'E\1',token) if 'E' not in token else token)
    return value if math.isfinite(value) else str(value)


def is_finite(value):
    return isinstance(value,(float,int)) and math.isfinite(value)


def safe(value):
    return float(value) if np.isfinite(value) else str(float(value))


def offline(a):
    """Independent IEEE evaluation. Never presented as a stopped model's writes."""
    a={k:np.float64(v) for k,v in a.items()}
    with np.errstate(over='ignore',invalid='ignore',divide='ignore'):
        denom=.5*(a['barm_k']+a['barm_k1'])*a['grav']
        h=a['gask']*a['tn_k']/denom
        du=.5*(a['ui_k']+a['ui_k1'])-a['un_k']
        dv=.5*(a['vi_k']+a['vi_k1'])-a['vn_k']
        dw=.5*(a['wi_k']+a['wi_k1']-h*(a['omega_k']-a['omega_k1']))
        squares=du*du,dv*dv,dw*dw
        s=squares[0]+squares[1]+squares[2]
        coef=.5*(a['lam1_k']+a['lam1_k1'])
        raw=coef*s
        return {k:safe(v) for k,v in zip(
            ('denom','scale','zonal','merid','vert','zonal_sq','merid_sq','vert_sq','sum_sq','coef','raw','final'),
            (denom,h,du,dv,dw,*squares,s,coef,raw,raw*a['joulefac']),strict=True)}


def parse(work):
    frames={}
    order=[]
    stops=[]
    logs={}
    fallback=[]
    for rank in range(4):
        p=work/f'rank_{rank:03d}.log'
        logs[p.name]=sha(p)
        for line in p.read_text(errors='replace').splitlines():
            m=re.search(r'\bV73_([A-Z]+)\s+(.*)',line)
            if not m:
                if 'V72_STOP_' in line or 'V71_STOP_' in line:
                    fallback.append(line.strip())
                continue
            stage=m[1]
            parts=m[2].split()
            if stage=='INPUT':
                r,step,year,doy=map(int,parts[:4])
                t=datetime(year,1,1,tzinfo=timezone.utc)+timedelta(days=doy-1,seconds=float(parts[4]))
                i,j,k,p0,c0=map(int,parts[5:10])
                require(r==rank and len(parts)==46,'Raw input structure')
                a=dict(zip(INPUTS,map(numeric,parts[10:28]),strict=True))
                flags=dict(zip(INPUTS,(x=='T' for x in parts[28:]),strict=True))
                require(all(flags[n]==is_finite(a[n]) for n in INPUTS),'Independent finite classification')
                key=(step,r,i,j,k)
                require(key not in frames,'Unique input frame')
                frames[key]=dict(step=step,rank=r,i=i,j=j,k=k,UTC=t.isoformat(),itp=p0,itc=c0,
                    fields=a,finite_flags=flags,actual={},diagnostic_fortran={},offline=offline(a))
                order.append(key)
                continue
            reason=parts.pop(0) if stage=='STOP' else None
            r,step,i,j,k=map(int,parts[:5])
            require(r==rank and (step,r,i,j,k) in frames,'Observed stop/frame identity')
            key=(step,r,i,j,k)
            frame=frames[key]
            if stage=='STOP':
                stops.append(dict(reason=reason,step=step,rank=r,i=i,j=j,k=k,UTC=frame['UTC'],
                    itp=frame['itp'],itc=frame['itc'],raw=line.strip()))
            elif stage=='RECOMPUTE':
                frame['diagnostic_fortran'].update(zip(
                    ('zonal_sq','merid_sq','vert_sq','sum_sq','coef','raw'),map(numeric,parts[5:]),strict=True))
            else:
                require(stage in OPERATIONS and len(parts)==6,'Actual stage structure')
                frame['actual'][stage.lower()]=numeric(parts[5])
    return [frames[k] for k in order],stops,fallback,logs


def verify(frames,stops):
    verified=0
    delta={}
    for r in frames:
        for source in (r['actual'],r['diagnostic_fortran']):
            for name,value in source.items():
                expected=r['offline'][name]
                require(is_finite(value)==is_finite(expected),'Nonfinite evaluation parity '+name)
                if is_finite(value):
                    require(math.isclose(value,expected,rel_tol=2e-13,abs_tol=1e-14),
                            'Independent expression parity '+name)
                    delta[name]=max(delta.get(name,0),abs(value-expected))
                verified+=1
    for stop in stops:
        r=next(f for f in frames if all(f[k]==stop[k] for k in ('step','rank','i','j','k')))
        reason=stop['reason']
        if reason=='INPUT':
            require(not all(r['finite_flags'].values()) and not r['actual'],'Input guard before physical writes')
        elif reason=='FINITE_LIMIT':
            require(all(is_finite(x) for x in r['actual'].values()) and 'final' in r['actual'],'Finite limit')
        else:
            require(reason in OPERATIONS and not is_finite(r['actual'][reason.lower()]),'Abort at nonfinite write')
    return verified,delta


def table(name,rows):
    if not rows:
        return
    cols=list(dict.fromkeys(k for row in rows for k in row))
    with (OUT/name).open('x',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def plots(frames,stops):
    if not frames:
        return
    folder=OUT/'figures'
    require(folder.resolve()==folder,'Figure path')
    folder.mkdir()
    fig,axes=plt.subplots(2,3,figsize=(14,8),sharey=True)
    details=(
        ('qji_tn (erg/g/s)',('final',),'actual'),
        ('Magnetic drag coefficient (1/s)',('lam1_k','lam1_k1'),'fields'),
        ('Zonal and meridional winds (cm/s)',('ui_k','vi_k','un_k','vn_k'),'fields'),
        ('Vertical ion drift (cm/s)',('wi_k','wi_k1'),'fields'),
        ('Relative velocity (cm/s)',('zonal','merid','vert'),'actual'),
        ('Squared speed sum (cm²/s²)',('sum_sq',),'diagnostic_fortran'))
    for ax,(title,keys,kind) in zip(axes.flat,details):
        for step in sorted({r['step'] for r in frames}):
            for k in keys:
                rows=[r for r in frames if r['step']==step and is_finite(r[kind].get(k))]
                if rows:
                    ax.plot([r[kind][k] for r in rows],[r['k'] for r in rows],'.-',label=f'{step} {k}')
        ax.set(xlabel=title)
        if ax.has_data():
            ax.legend(fontsize=7)
    axes[0,0].set_ylabel('Sampled heating layer k')
    axes[1,0].set_ylabel('Sampled heating layer k')
    fig.suptitle('VAL4 measured diagnostics | missing output indicates the probe stopped before the write')
    fig.tight_layout()
    fig.savefig(folder/'joule_profiles.png',dpi=150)
    plt.close(fig)
    if not stops:
        return
    stop=stops[0]
    r=next(f for f in frames if all(f[k]==stop[k] for k in ('step','rank','i','j','k')))
    names=[name for name in INPUTS if not r['finite_flags'][name]]
    if names:
        detail='Nonfinite input: '+', '.join(names)
        status='Original qji_tn write not reached'
    elif stop['reason']=='FINITE_LIMIT':
        detail='Observed direct inputs and all writes finite'
        status='Stopped at the prescribed step and layer'
    else:
        detail=f"Probe stopped at {stop['reason']}"
        status='Later stages not reached'
    fig,ax=plt.subplots(figsize=(11,3))
    ax.axis('off')
    blocks=[f"Rank {stop['rank']} · step {stop['step']}\n(i,j,k)=({stop['i']},{stop['j']},{stop['k']})",detail,status]
    for q,label in enumerate(blocks):
        ax.text(.17+.33*q,.5,label,ha='center',va='center',transform=ax.transAxes,
                bbox=dict(boxstyle='round',facecolor='#fff4f4' if q==1 else '#f1f5fa'))
    fig.tight_layout()
    fig.savefig(folder/'first_nonfinite_path.png',dpi=145)
    plt.close(fig)


def main():
    work=LOCAL/'repro'
    receipt=load(OUT/'run_receipt.json')
    claim=load(OUT/'execution_claim.json')
    identity=load(OUT/'source_identity.json')
    manifest=load(OUT/'build_manifest.json')
    require(receipt['run_id']==claim['run_id'] and receipt['cleanup'] and
        sha(work/'status.json')==receipt['status_SHA256'] and
        sha(ELF)==manifest['production_SHA256']==prior.prior.old.ELF_SHA and
        sha(ELF.parent/'qjoule.o')==identity['production_object_SHA256']==identity['reproduced_SHA256'],
        'Cold run and production identities')
    require(all(sha(work/key)==digest for key,digest in claim['input_SHA256'].items()),'Runtime input bytes')
    require(load(work/'launch_once.json')['launch_count']==1 and
            sum(json.loads(line).get('event')=='launched' for line in
                (work/'events.jsonl').read_text().splitlines())==1,'One actual launch')
    records,stops,fallback,logs=parse(work)
    verified,delta=verify(records,stops)
    last_finite=[r for r in records if is_finite(r['actual'].get('final'))]
    first=stops[0] if stops else None
    field_names=[]
    if first:
        r=next(f for f in records if all(f[k]==first[k] for k in ('step','rank','i','j','k')))
        field_names=[key for key,ok in r['finite_flags'].items() if not ok]
    evidence=dict(run_id=receipt['run_id'],physical_scope=manifest['diagnostic_scope'],stops=stops,
        first_nonfinite_inputs=field_names,V72_fallback=fallback,
        validated_actual_and_recomputed_fields=verified,max_independent_difference=delta,
        raw_rank_sha256=logs,production_elf_sha256=sha(ELF),DEN_decodes=0,
        last_finite_final=last_finite[-1] if last_finite else None,
        reference_V72_first_stop=load(V72/'first_nonfinite_evidence.json')['stops'][0],
        records=records)
    save(OUT/'first_nonfinite_evidence.json',evidence)
    table('joule_profiles.csv',[{k:r[k] for k in ('step','rank','UTC','i','j','k','itp','itc')} | r['fields'] |
        {f'finite_{k}':v for k,v in r['finite_flags'].items()} |
        {f'actual_{k}':v for k,v in r['actual'].items()} |
        {f'fortran_diagnostic_{k}':v for k,v in r['diagnostic_fortran'].items()} |
        {f'offline_{k}':v for k,v in r['offline'].items()} for r in records])
    plots(records,stops)
    print(json.dumps({key:evidence[key] for key in ('run_id','stops','first_nonfinite_inputs',
                                      'validated_actual_and_recomputed_fields')},indent=2))


if __name__=='__main__':
    main()
