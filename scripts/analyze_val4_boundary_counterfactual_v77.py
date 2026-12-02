"""Evaluate V77 boundary reconstructions on the frozen V76 single-column record."""
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from functools import partial

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = 'b3f57717f11cdb64b7b4fcd77802e097012836b4'
V76 = ROOT / 'experiments/thermosphere_val4_ion_production_first_negative_v76'
OUT = ROOT / 'experiments/thermosphere_val4_boundary_counterfactual_v77'
ELF = ROOT / 'experiments/tiegcm2_apex2023_v1/tiegcm2.0'
ELF_SHA = 'f60832a66caf7f95d5de8e7aafa44f0b6981ae38d130fe237b9df28fdf896776'
N, DT = 20541, 60
START = datetime(2025, 10, 29, tzinfo=timezone.utc)
IONS = ('qnp', 'qo2p', 'qn2p')
LABELS = (r'$N^+$', r'$O_2^+$', r'$N_2^+$')
METHODS = ('A', 'B', 'C', 'D')
SCALE = np.array([.22/.7, 1., 1.])
N_PRE_CUTOFF = .01


def require(test, message):
    if not test:
        raise ValueError(message)


def sha(path):
    with path.open('rb') as stream:
        digest = hashlib.sha256()
        for block in iter(partial(stream.read, 1048576), b''):
            digest.update(block)
        return digest.hexdigest()


def save(name, value):
    (OUT/name).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+'\n')


def load(name):
    return json.loads(Path(name).read_text())


def csv_table(name, rows):
    with (OUT/name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def meta(step):
    return (START+timedelta(seconds=DT*step)).isoformat(), 1+(step+1)%2, 1+step%2


def number(row, *names):
    values = [float(row[n]) for n in names]
    require(all(np.isfinite(values)), f'Nonfinite source values at step {row["step"]}')
    return values


def verify_inputs():
    require(OUT.resolve()==OUT, 'Project output path')
    require(sha(ELF)==ELF_SHA, 'Production ELF')
    hashes = {}
    for line in (V76/'artifact_sha256.txt').read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        path = ROOT/name
        require(path.resolve().is_relative_to(V76) and sha(path)==digest, f'Frozen V76 asset {name}')
        hashes[name] = digest
    evidence = load(V76/'first_negative_evidence.json')
    claim = load(V76/'execution_claim.json')
    receipt = load(V76/'run_receipt.json')
    require(evidence['run_id']==claim['run_id']==receipt['run_id'] and
            evidence['full_stage_step_counts']=={'28':N,'29':N} and receipt['cleanup'],
            'V76 identity and completed trace')
    for name, digest in evidence['rank_log_SHA256'].items():
        raw = V76/'data_local/repro'/name
        require(raw.resolve().is_relative_to(V76) and sha(raw)==digest, f'Frozen rank log {name}')
        hashes[str(raw.relative_to(ROOT))] = digest
    return hashes


def read_series(filename, schemas):
    records = {tag:np.empty((N,len(fields))) for tag,fields in schemas.items()}
    seen_all = set()
    seen = {key:np.zeros(N,dtype=bool) for key in schemas}
    last = 0
    with (V76/filename).open() as stream:
        for row in csv.DictReader(stream):
            step,k,itp,itc = (int(row[key]) for key in ('step','interface','itp','itc'))
            stage = row.get('stage','SUMMARY')
            stamp, past, current = meta(step)
            require(1<=step<=N and step>=last and row['UTC']==stamp and (itp,itc)==(past,current)
                    and (row['rank'],row['i'],row['j'])==('2','34','31'), 'Invalid row identity')
            last = step
            key = (stage,k)
            unique = (stage,k,step,row.get('band',''))
            require(unique not in seen_all, 'Duplicated trace row')
            seen_all.add(unique)
            if key not in schemas:
                continue
            require(not seen[key][step-1], 'Duplicated requested sample')
            seen[key][step-1] = True
            records[key][step-1] = number(row,*schemas[key])
    require(all(x.all() for x in seen.values()), 'Missing sampled times, no imputation')
    return records, len(seen_all)


def dataset():
    summary_fields = [f'{s}_{tag}' for tag in ('qrj','qinite','aurora') for s in IONS]
    summary,r1 = read_series('ion_source_stage_comparison.csv',
                             {('SUMMARY',k):summary_fields for k in (28,29)})
    top_fields = [*IONS,'upper_o2','lower_o2','upper_n2','lower_n2',*(f'add_{s}' for s in IONS)]
    ar,r2 = read_series('aurora_boundary_trace.csv',{
        ('AUR_TOP',29):top_fields,
        ('AUR_TOP_OUT',29):list(IONS),
        ('AUR_INNER_OUT',28):list(IONS),
        ('AUR_LOCAL',27):['local_o2','local_n2'],
        ('AUR_LOCAL',28):['local_o2','local_n2']})
    qr,r3 = read_series('qrj_production_trace.csv',
                        {('QRJ_OUT',k):list(IONS) for k in (28,29)})
    qi,r4 = read_series('qinite_production_trace.csv',
                        {(tag,k):list(IONS) for tag in ('QIN_IN','QIN_OUT') for k in (28,29)})
    require([r1,r2,r3,r4]==[2*N,8*N,10*N,6*N],'Frozen V76 row counts')
    for k,tag in ((28,'AUR_INNER_OUT'),(29,'AUR_TOP_OUT')):
        qj,qb,qa = np.split(summary['SUMMARY',k],3,axis=1)
        require(np.array_equal(qj,qr['QRJ_OUT',k]) and np.array_equal(qj,qi['QIN_IN',k])
                and np.array_equal(qb,qi['QIN_OUT',k]) and np.array_equal(qa,ar[tag,k]),
                f'Cross-file stage values at interface {k}')
    d = ar['AUR_TOP',29]
    pre, upper, lower, old = d[:,:3],d[:,[5,3,5]],d[:,[6,4,6]],d[:,7:10]
    require(np.array_equal(pre,qi['QIN_OUT',29]), 'Top pre-rate equals qinite output')
    for name,expected in (('upper',upper),('lower',lower)):
        k = 28 if name=='upper' else 27
        require(np.array_equal(expected,ar['AUR_LOCAL',k][:,[1,0,1]]), 'Verified midpoint mapping')
    return pre,upper,lower,old,ar['AUR_TOP_OUT',29],ar['AUR_INNER_OUT',28],dict(
        zip(('stage_comparison','aurora_boundary','qrj','qinite'),(r1,r2,r3,r4)))


def build_candidates(pre, upper, lower, observed_inc, observed_a):
    # Construct the N+ channel from the N2+ reconstruction for each scheme.
    linear = 1.5*upper-.5*lower
    require(np.array_equal(observed_inc,linear*SCALE), 'Original forcing operands')
    original = ((pre+1.5*upper)-.5*lower)
    original[:,0] = pre[:,0]+linear[:,0]*SCALE[0]
    require(np.array_equal(observed_a,original), 'Original Fortran assignment order')
    domain = (upper>0)&(lower>0)&np.isfinite(upper)&np.isfinite(lower)
    c = np.full_like(upper,np.nan)
    with np.errstate(over='ignore', under='ignore', invalid='ignore'):
        c[domain] = np.exp(1.5*np.log(upper[domain])-.5*np.log(lower[domain]))
    bad_over = domain&np.isinf(c)
    bad_under = domain&(c<np.finfo(float).tiny)
    c[bad_over|bad_under] = np.nan
    ds = dict(A=observed_inc,B=upper*SCALE,C=c*SCALE,D=np.maximum(0.,linear)*SCALE)
    outputs = {name:pre+inc for name,inc in ds.items()}
    outputs['A'] = observed_a
    return ds, outputs, dict(
        nonpositive_or_nonfinite_operands=int((~domain).sum()),
        overflow=int(bad_over.sum()), underflow_or_subnormal=int(bad_under.sum()),
        invalid_sample_species=int((~np.isfinite(outputs['C'])).sum()))


def descr(values):
    a = values[np.isfinite(values)]
    if not len(a):
        return dict.fromkeys(('mean','median','p90','p95','p99','min','max'))
    q = np.quantile(a,[.5,.9,.95,.99])
    return dict(mean=float(a.mean()),median=float(q[0]),p90=float(q[1]),p95=float(q[2]),
                p99=float(q[3]),min=float(a.min()),max=float(a.max()))


def sign_metrics(values):
    negative = np.flatnonzero(values<0)
    valid = np.isfinite(values)
    finite_ids = np.flatnonzero(valid)
    peak = int(finite_ids[np.argmax(values[valid])])+1 if len(finite_ids) else None
    return dict(negative=int(len(negative)),zero=int(np.count_nonzero(values==0)),
        positive=int(np.count_nonzero(values>0)),nonfinite=int(np.count_nonzero(~valid)),
        first_negative_step=int(negative[0])+1 if len(negative) else None,
        first_negative_UTC=meta(int(negative[0])+1)[0] if len(negative) else None,
        negative_sampled_seconds=int(len(negative))*DT,max_step=peak,
        max_UTC=meta(peak)[0] if peak else None,
        time_sum_rate_times_dt=float(values.sum()*DT) if valid.all() else None)


def compared(y,a,tol):
    delta = y-a
    finite = np.isfinite(delta)
    relative = np.full_like(delta,np.nan)
    np.divide(delta,np.abs(a),out=relative,where=a!=0)
    out = dict(n=int(len(a)), valid=int(finite.sum()),
        lower_share=float(np.mean(delta[finite]<0)) if finite.any() else None,
        higher_share=float(np.mean(delta[finite]>0)) if finite.any() else None,
        lower_beyond_ulp_share=float(np.mean(delta[finite]<-tol[finite])) if finite.any() else None,
        higher_beyond_ulp_share=float(np.mean(delta[finite]>tol[finite])) if finite.any() else None)
    for name, val in (('signed',delta),('absolute',abs(delta)),
                      ('relative',relative),('abs_relative',abs(relative))):
        out.update({f'{name}_{key}':x for key,x in descr(val).items()})
    return out


def summarize(ds, outputs, adjacent, pre, upper, lower):
    metrics, changes, derived = [], [], []
    cutoffs = {s:float(np.quantile(np.abs(outputs['A'][:,j]),N_PRE_CUTOFF))
               for j,s in enumerate(IONS)}
    for scheme,top in outputs.items():
        for j,ion in enumerate(IONS):
            y28,y29 = adjacent[:,j],top[:,j]
            a = outputs['A'][:,j]
            cut = cutoffs[ion]
            tol = 8*np.finfo(float).eps*(np.abs(pre[:,j])+1.5*upper[:,j]+.5*lower[:,j]+abs(y29))
            common_positive = np.all(outputs['A']>0,axis=1) & np.all(top>0,axis=1)
            frac = np.full(N,np.nan)
            frac[common_positive]=y29[common_positive]/top[common_positive].sum(axis=1)
            base_frac=outputs['A'][common_positive,j]/outputs['A'][common_positive].sum(axis=1)
            fraction_change=np.full(N,np.nan)
            fraction_change[common_positive]=frac[common_positive]-base_frac
            for scope,y in (('28',y28),('29',y29),('28+29_index_sum',y28+y29)):
                metrics.append(dict(scheme=scheme,species=ion,scope=scope,
                                    **sign_metrics(y),**descr(y)))
            for group,mask in (('A_positive',a>0),('A_negative',a<0),
                               ('A_near_zero',abs(a)<=cut),('all',np.ones(N,dtype=bool))):
                changes.append(dict(scheme=scheme,species=ion,stratum=group,**compared(y29[mask],a[mask],tol[mask])))
            near = y28+y29
            original_near = y28+a
            native_gradient = y29-y28
            force = ds[scheme][:,j]
            def ratio(num, den):
                r = np.full_like(num,np.nan)
                np.divide(num,den,out=r,where=den>0)
                return r
            series = {
                'native_interface_difference_q29_minus_q28':native_gradient,
                'gradient_change_from_A':native_gradient-(a-y28),
                'absolute_gradient_change_from_A':abs(native_gradient-(a-y28)),
                'top_over_adjacent':ratio(y29,y28),
                'zero_auroral_increment_flag':(force==0).astype(float),
                'top_species_fraction_given_all_species_positive':ratio(
                    y29,np.where(np.all(top>0,axis=1),top.sum(axis=1),np.nan)),
                'top_species_fraction_matched_all_positive':frac,
                'top_species_fraction_change_matched_all_positive':fraction_change,
                'two_interface_sum_fractional_change':ratio(near-original_near,original_near),
                'increment_jump_from_upper_midpoint':force-upper[:,j]*SCALE[j],
                'top_step_change':np.diff(y29),
                'top_step_change_delta_from_A':np.diff(y29-a),
            }
            for quantity,vec in series.items():
                derived.append(dict(scheme=scheme,species=ion,metric=quantity,
                                    finite=int(np.isfinite(vec).sum()),**descr(vec)))
    return metrics, changes, derived, cutoffs


def write_replay(pre, upper, lower, ds, outputs, adjacent):
    fields = ['step','UTC','itp','itc','species','U_aur','L_aur','q_pre29','q28_unchanged']
    fields += [f'{which}_{mode}' for mode in METHODS for which in ('delta','q29')]
    with (OUT/'candidate_comparison.csv').open('w',newline='') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow(fields)
        for i in range(N):
            info = [i+1,*meta(i+1)]
            for j,s in enumerate(IONS):
                writer.writerow([*info,s,upper[i,j],lower[i,j],pre[i,j],adjacent[i,j],
                                 *(x for m in METHODS for x in (ds[m][i,j],outputs[m][i,j]))])


def plots(outputs, adjacent):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    font = ROOT/'data/presentation_assets/noto_sans_sc/NotoSansSC-400.ttf'
    require(font.resolve().is_relative_to(ROOT) and font.is_file(),'Chinese font')
    font_manager.fontManager.addfont(font)
    plt.rcParams['font.family'] = font_manager.FontProperties(fname=font).get_name()
    plt.rcParams['axes.unicode_minus'] = False
    figures = OUT/'figures'
    require(figures.resolve()==figures,'Project figures path')
    figures.mkdir(exist_ok=True)
    colors = ['#56616b','#ce512c','#087e82','#436ad3']
    day=np.arange(1,N+1)*DT/86400
    for kind,title in (
        ('top_time','最高界面 29 的生产率时间序列'),
        ('positive_distribution','原方案为正时，四种方案的条件分布'),
        ('near_top','界面 28 与 29 的生产率分布'),
        ('index_gradient','界面差值：29 减 28（无几何厚度权重）')):
        fig,axes=plt.subplots(3,1,figsize=(10,8),layout='constrained')
        for j,ax in enumerate(axes):
            ax.set_title(LABELS[j],loc='left')
            a=outputs['A'][:,j]
            for n,m in enumerate(METHODS):
                y=outputs[m][:,j]
                if kind=='top_time':
                    ax.plot(day,y,color=colors[n],lw=.75,label=m,rasterized=True)
                    ax.set_xlabel('距冷启动的模型时间（天）')
                elif kind=='positive_distribution':
                    pred=np.sort(y[(a>0)&(y>0)&np.isfinite(y)])
                    ax.plot(pred,np.arange(1,len(pred)+1)/len(pred),color=colors[n],label=m)
                    ax.set_xscale('log')
                    ax.set_xlabel('生产率（$\mathrm{cm}^{-3}\,\mathrm{s}^{-1}$）')
                    ax.set_ylabel('经验累计比例')
                elif kind=='near_top':
                    profiles=np.stack((adjacent[:,j],y))
                    lo,mid,hi=np.nanquantile(profiles,[.05,.5,.95],axis=1)
                    x=np.array([28,29])+(n-1.5)*.045
                    ax.errorbar(x,mid,yerr=[mid-lo,hi-mid],fmt='o-',capsize=2,
                                color=colors[n],label=m)
                    ax.set_xticks([28,29])
                    ax.set_xlabel('原生界面（点为中位数，线为 P5–P95）')
                else:
                    ax.plot(day,y-adjacent[:,j],color=colors[n],lw=.75,label=m)
                    ax.set_xlabel('距冷启动的模型时间（天）')
            if kind!='positive_distribution':
                ax.axhline(0,color='.6',lw=.7)
                ax.set_ylabel(r'$\mathrm{cm}^{-3}\,\mathrm{s}^{-1}$')
            ax.legend(ncols=4,loc='best')
        fig.suptitle(title)
        fig.savefig(figures/f'{kind}.png',dpi=160)
        plt.close(fig)


def main():
    hashes = verify_inputs()
    OUT.mkdir(exist_ok=True)
    pre,upper,lower,old,a,adjacent,counts = dataset()
    ds,outputs,domain = build_candidates(pre,upper,lower,old,a)
    for scheme in ('B','C','D'):
        require(np.all(np.isfinite(outputs[scheme])) and np.all(outputs[scheme]>=0),
                f'Unexpected invalid or negative output {scheme}')
    metrics,changes,derived,cutoffs = summarize(ds,outputs,adjacent,pre,upper,lower)
    csv_table('metrics.csv',metrics)
    csv_table('positive_negative_changes.csv',changes)
    csv_table('near_top_diagnostics.csv',derived)
    write_replay(pre,upper,lower,ds,outputs,adjacent)
    plots(outputs,adjacent)
    from val4_boundary_column_v77 import evaluate
    evaluate(ROOT,V76,OUT,outputs,adjacent,meta,sha,save,csv_table,require)
    save('source_identity.json',dict(base=BASE,V76_run_id=load(V76/'run_receipt.json')['run_id'],
        production_ELF_SHA256_before_after=[ELF_SHA,sha(ELF)],
        source_SHA256={name:sha(ROOT/'third_party/TIEGCM2.0/src'/name)
                       for name in ('aurora.F','qrj.F','qinite.F','elden.F','params.F','addiag.F')},
        defs_SHA256=sha(ELF.parent/'defs.h'),model_launches=0,MPI_launches=0,DEN_reads=0))
    save('input_manifest.json',dict(hashes=hashes,CSV_rows=counts,samples=N,seconds_per_step=DT,
        first_UTC=meta(1)[0],last_UTC=meta(N)[0],interfaces=[28,29],rank=2,i=34,j=31,
        missing=0,duplicate=0,imputed=0,weighting='minute interface records are unweighted; hourly ZG subanalysis is separate'))
    save('analysis_manifest.json',dict(
        definitions=dict(A='recorded V76 assignment; diagnostic (1.5*U-0.5*L)*scale',
                         B='U*scale',C='exp(1.5*ln(U)-0.5*ln(L))*scale',
                         D='max(0,1.5*U-0.5*L)*scale',scale=[.22/.7,1,1]),
        near_zero=dict(rule='absolute A at or below each species P1 of |A|, overlaps sign strata',
                       cutoffs_cm3_s=cutoffs),relative_rule='(candidate-A)/abs(A), omitted for A=0',
        beyond_ulp='8 times binary64 eps times sum of operand magnitudes; diagnostic roundoff scale',
        quantiles='linear interpolation',negative_duration='number of sampled steps times 60 seconds',
        C_domain=domain,comparison_scope='frozen same-state data, no model feedback',
        analyzer_SHA256=sha(Path(__file__))))


if __name__=='__main__':
    main()
