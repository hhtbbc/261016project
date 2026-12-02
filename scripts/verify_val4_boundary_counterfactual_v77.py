"""Independently verify V77 from the source CSV with scalar standard-library math."""
import csv
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean, quantiles

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT/'experiments/thermosphere_val4_ion_production_first_negative_v76'
OUT = ROOT/'experiments/thermosphere_val4_boundary_counterfactual_v77'
SPECIES = ('qnp','qo2p','qn2p')
START = datetime(2025,10,29,tzinfo=timezone.utc)


def rows(path):
    with path.open() as f:
        yield from csv.DictReader(f)


def verify():
    maxima = defaultdict(float)
    counts = defaultdict(int)

    def compare(group,a,b,scale=None):
        scale = max(abs(a),abs(b),1e-300) if scale is None else max(scale,1e-300)
        diff = abs(a-b)/scale
        if not math.isfinite(diff) or diff>6e-13:
            raise ValueError(f'{group}: {a!r} vs {b!r} (scaled difference {diff})')
        maxima[group] = max(maxima[group],diff)
        counts[group] += 1

    top = {}
    native = {}
    for r in rows(UP/'aurora_boundary_trace.csv'):
        step = int(r['step'])
        if r['stage']=='AUR_TOP':
            top[step] = r
        elif r['stage'] in ('AUR_TOP_OUT','AUR_INNER_OUT'):
            native[step,int(r['interface'])] = tuple(float(r[s]) for s in SPECIES)

    rate_series = defaultdict(list)
    delta_inputs = {}
    tolerance_data = defaultdict(list)
    increments = defaultdict(list)
    for index,r in enumerate(rows(OUT/'candidate_comparison.csv')):
        step,j = index//3+1,index%3
        species = SPECIES[j]
        time = (START+timedelta(minutes=step)).isoformat()
        if (r['step'],r['UTC'],r['species'],r['itp'],r['itc']) != (
                str(step),time,species,str(1+(step+1)%2),str(1+step%2)):
            raise ValueError(f'Unexpected sample {index}')
        state = top[step]
        scale = .22/.7 if j==0 else 1.
        suffix = 'o2' if j==1 else 'n2'
        u,l,b = (float(state[n]) for n in ('upper_'+suffix,'lower_'+suffix,species))
        adj,ref = native[step,28][j],native[step,29][j]
        for key,exact in (('U_aur',u),('L_aur',l),('q_pre29',b),('q28_unchanged',adj)):
            if float(r[key])!=exact:
                raise ValueError(f'Mismatched raw value in {key}')
        original_increment = (3*u-l)/2
        for scheme,reconstruction in zip('ABCD',(original_increment,u,u*math.sqrt(u/l),
                                                    max(0.,original_increment))):
            inc = float(r[f'delta_{scheme}'])
            output = float(r[f'q29_{scheme}'])
            compare('four_formulas',inc,reconstruction*scale)
            compare('four_formula_totals',output,ref if scheme=='A' else b+reconstruction*scale)
            if not (math.isfinite(output) and (scheme=='A' or output>=0)):
                raise ValueError('Unexpected invalid candidate rate')
            if j==0:
                delta_inputs[scheme] = inc
            if j==2:
                compare('N_plus_to_N2_plus',delta_inputs[scheme],inc*.22/.7)
            increments[scheme,species].append((inc,u*scale))
            tolerance_data[scheme,species].append(8*math.ulp(1.)*(abs(b)+1.5*u+.5*l+abs(output)))
            for scope,value in (('28',adj),('29',output),('28+29_index_sum',adj+output)):
                rate_series[scheme,species,scope].append(value)
    if index+1 != 20541*3 or len(top)!=20541 or len(native)!=41082:
        raise ValueError('Incomplete reference or candidate records')

    def attrs(name,raw,record):
        sq = quantiles(raw,n=100,method='inclusive')
        for key,value in (('mean',fmean(raw)),('median',sq[49]),('p90',sq[89]),
                          ('p95',sq[94]),('p99',sq[98]),('min',min(raw)),('max',max(raw))):
            compare('independent_statistics',float(record[name+key]),value,max(abs(value),max(map(abs,raw)),1e-300))

    for r in rows(OUT/'metrics.csv'):
        y = rate_series[r['scheme'],r['species'],r['scope']]
        for key,v in (('positive',sum(x>0 for x in y)),('negative',sum(x<0 for x in y)),
                      ('zero',sum(x==0 for x in y)),('nonfinite',0),
                      ('negative_sampled_seconds',60*sum(x<0 for x in y)),
                      ('max_step',1+y.index(max(y)))):
            if int(r[key])!=v:
                raise ValueError(f'Invalid metric {key}')
            counts['independent_counts']+=1
        if r['first_negative_step'] != str(next((i for i,x in enumerate(y,1) if x<0),'')):
            raise ValueError('Invalid first negative step')
        compare('independent_time_sum',float(r['time_sum_rate_times_dt']),60*math.fsum(y),60*math.fsum(map(abs,y)))
        attrs('',y,r)
    for r in rows(OUT/'positive_negative_changes.csv'):
        species,scheme,stratum = r['species'],r['scheme'],r['stratum']
        a = rate_series['A',species,'29']
        y = rate_series[scheme,species,'29']
        near = quantiles([abs(x) for x in a],n=100,method='inclusive')[0]
        predicates = dict(A_positive=lambda x:x>0,A_negative=lambda x:x<0,
                          A_near_zero=lambda x:abs(x)<=near,all=lambda x:True)
        selected = [(p,q,t) for p,q,t in zip(a,y,tolerance_data[scheme,species]) if predicates[stratum](p)]
        actual = [q-p for p,q,_ in selected]
        relative = [(q-p)/abs(p) for p,q,_ in selected if p]
        if len(actual)!=int(r['n']) or len(actual)!=int(r['valid']):
            raise ValueError('Invalid stratum')
        for key,vec in (('signed',actual),('absolute',list(map(abs,actual))),
                        ('relative',relative),('abs_relative',list(map(abs,relative)))):
            attrs(key+'_',vec,r)
        for key,op in (('lower_share',lambda x:x<0),('higher_share',lambda x:x>0)):
            compare('independent_sign_fraction',float(r[key]),sum(op(x) for x in actual)/len(actual))
        for key,sign in (('lower_beyond_ulp_share',-1),('higher_beyond_ulp_share',1)):
            val = sum(sign*(q-p)>t for p,q,t in selected)/len(actual)
            compare('independent_sign_fraction',float(r[key]),val)
    for r in rows(OUT/'near_top_diagnostics.csv'):
        scheme,species,kind = r['scheme'],r['species'],r['metric']
        adjacent = rate_series[scheme,species,'28']
        y = rate_series[scheme,species,'29']
        a = rate_series['A',species,'29']
        grad = [v-w for v,w in zip(y,adjacent)]
        basegrad = [v-w for v,w in zip(a,adjacent)]
        shift = [g-h for g,h in zip(grad,basegrad)]
        species_vectors = [rate_series[scheme,s,'29'] for s in SPECIES]
        base_vectors = [rate_series['A',s,'29'] for s in SPECIES]
        fraction = [val/math.fsum(qs) for val,qs in zip(y,zip(*species_vectors)) if min(qs)>0]
        matched = [(v/math.fsum(qs),b/math.fsum(old)) for v,b,qs,old in
                   zip(y,a,zip(*species_vectors),zip(*base_vectors)) if min(qs)>0 and min(old)>0]
        changes = {
            'native_interface_difference_q29_minus_q28':grad,
            'gradient_change_from_A':shift,
            'absolute_gradient_change_from_A':list(map(abs,shift)),
            'top_over_adjacent':[v/w for v,w in zip(y,adjacent) if w>0],
            'two_interface_sum_fractional_change':[(v+w-(w+b))/(w+b)
                                                    for v,w,b in zip(y,adjacent,a) if w+b>0],
            'top_step_change':[y[i+1]-y[i] for i in range(len(a)-1)],
            'top_species_fraction_given_all_species_positive':fraction,
            'top_species_fraction_matched_all_positive':[v for v,_ in matched],
            'top_species_fraction_change_matched_all_positive':[v-b for v,b in matched],
            'zero_auroral_increment_flag':[float(d==0) for d,_ in increments[scheme,species]],
            'increment_jump_from_upper_midpoint':[d-u for d,u in increments[scheme,species]],
            'top_step_change_delta_from_A':[(y[i+1]-a[i+1])-(y[i]-a[i]) for i in range(len(a)-1)],
        }
        vals = changes[kind]
        if len(vals)!=int(r['finite']):
            raise ValueError(f'Incorrect finite count for {kind}')
        if kind=='top_species_fraction_change_matched_all_positive':
            # Differences of nearly identical fractions are normalized by the unit fraction.
            sq = quantiles(vals,n=100,method='inclusive')
            for key,value in zip(('mean','median','p90','p95','p99','min','max'),
                                (fmean(vals),sq[49],sq[89],sq[94],sq[98],min(vals),max(vals))):
                compare('independent_difference_of_fractions',float(r[key]),value,1.)
        else:
            attrs('',vals,r)
    from netCDF4 import Dataset
    history={}
    for p in sorted((UP/'data_local/repro').glob('secondary_*.nc')):
        with Dataset(p) as handle:
            handle.set_auto_mask(False)
            j=list(handle['lat'][:]).index(62.5)
            i=list(handle['lon'][:]).index(-25.0)
            k0=list(handle['ilev'][:]).index(6.5)
            k1=list(handle['ilev'][:]).index(7.0)
            for step,x,y in zip(handle['time'][:],handle['ZG'][:,k0,j,i],handle['ZG'][:,k1,j,i]):
                history[int(step)]=float(x),float(y)
    column=defaultdict(list)
    cols=list(rows(OUT/'hourly_native_interval_column.csv'))
    if len(cols)!=342*3 or list(history)!=list(range(60,20541,60)):
        raise ValueError('Unexpected hourly count')
    for r in cols:
        n,ion=int(r['step']),r['species']
        x,y=history[n]
        h=y-x
        if (float(r['ZG28_cm']),float(r['ZG29_cm']),float(r['dz_cm']))!=(x,y,h):
            raise ValueError('Hourly ZG mismatch')
        for m in 'ABCD':
            v,w=(rate_series[m,ion,k][n-1] for k in ('28','29'))
            result=math.fsum((v*h/2,w*h/2))
            compare('hourly_native_column',float(r[f'Q_{m}_cm2_s']),result,h*(abs(v)+abs(w)))
            column[m,ion].append(result)
    for r in rows(OUT/'hourly_native_interval_column_metrics.csv'):
        k=r['scheme'],r['species']
        series=column[k]
        dt=3600
        total=dt*math.fsum([series[0]/2,*series[1:-1],series[-1]/2])
        compare('hourly_accumulated_column',float(r['accumulated_hourly_trapezoid_cm2']),total)
        compare('hourly_column_mean',float(r['mean_cm2_s']),fmean(series))
    path = OUT/'independent_verification.json'
    path.write_text(json.dumps(dict(status='PASS',checked_candidate_rows=index+1,
        implementation='stdlib scalar CSV, math.sqrt form C, statistics inclusive quantiles',
        checks=dict(counts),max_scaled_difference=dict(maxima),column_integral='342 hourly paired native ZG intervals, no minute imputation and no DEN reads',
        verifier_SHA256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),indent=2)+'\n')


if __name__=='__main__':
    verify()
