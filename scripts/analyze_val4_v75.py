"""Verify the V75 solver stages and chemistry using the sampled rank log."""
import csv
from datetime import datetime, timedelta, timezone
from decimal import Decimal, localcontext
from enum import Enum
import math
import re

import numpy as np

from trace_val4_v75 import OUT, LOCAL, ELF, inputs, sha, load, save, require, v74

SCHEMA = {
    'CHEM_INPUT': 'tn barm barm_next op op_upd o2 o1 n2 n2d no n4s xiop2p xiop2d',
    'REACTIONS': ('xnmbarm nplus rk1 rk2 rk3 rk4 rk5 rk6 rk7 rk8 rk9 rk10 rk16 rk23 rk26 '
                  'beta9 beta9_next ra1 ra2 ra3 qnp qnp_next qnop qnop_next qo2p qo2p_next qn2p qn2p_next'),
    'TERMS': 'a b c d e fg h',
    'CALL': 'a0 a1 a2 a3 a4',
    'COEFF': 'a0 a1 a2 a3 a4',
    'CUBIC_INPUT': 'ch cg csqrt_argument',
    'RESOLVENT': 'rlam',
    'P_RAW': 'p_argument_raw',
    'Q_RAD': 'p q_argument',
    'Q': 'q',
    'PQ': 'sign_quantity sign_product',
    'FINAL_RAD': 'signed_p numerator_base rlam final_argument a4',
    'SOLVER_ROOT': 'ne_raw',
    'RETURN': 'ne_raw',
    'DENOMS': 'ne_used d_n2p d_o2p d_nop',
    'NOP_TERMS': 'n2p o2p a_direct n2p_to_nop o2p_numerator o2p_to_nop nop_numerator',
    'DIVIDE': 'nop_recomputed',
    'IONS': 'nop o2p n2p op_upd op',
}
LINES = dict(CHEM_INPUT=86, REACTIONS=99, TERMS=162, CALL=191, COEFF=285,
             CUBIC_INPUT=296, RESOLVENT=296, P_RAW=302, Q_RAD=308, Q=308,
             PQ=312, FINAL_RAD=325, SOLVER_ROOT=325, RETURN=191,
             DENOMS=212, NOP_TERMS=218, DIVIDE=218, IONS=218)


class Units(str, Enum):
    DENSITY = 'cm^-3'
    SOURCE = 'cm^-3 s^-1'
    RATE = 's^-1'
    BIMOLECULAR = 'cm^3 s^-1'


def unit(field):
    if re.fullmatch(r'a[0-4]', field):
        return f'cm^{3*int(field[1])-3} s^-3'
    if field.startswith(('rk','ra')):
        return Units.BIMOLECULAR.value
    if field in 'barm barm_next'.split():
        return 'g mol^-1'
    if field == 'tn':
        return 'K'
    if field == 'xnmbarm':
        return '(g/mol)/cm^3'
    if field in ('xiop2p','xiop2d'):
        return Units.DENSITY.value
    if field in 'op op_upd nplus fg ne_raw ne_used nop nop_recomputed n2p o2p'.split():
        return Units.DENSITY.value
    if field.startswith('d_') or field.startswith('beta9') or field in ('c','e','h'):
        return Units.RATE.value
    if field.startswith('q') and field not in ('q','q_argument') or field in (
        'a','b','d','a_direct','n2p_to_nop','o2p_to_nop','o2p_numerator','nop_numerator'):
        return Units.SOURCE.value
    return '1' if field in 'o1 o2 n2 n2d no n4s'.split() else 'solver algebra'


def decode(path):
    records, stops = [], []
    for line in path.read_text(errors='replace').splitlines():
        match = re.search(r'\bV75 (\w+)\s+(.*)', line)
        if not match:
            continue
        stage, payload = match.groups()
        parts = payload.split()
        if stage == 'STOP':
            reason, step, rank, i, j, k = parts
            stops.append(dict(reason=reason, step=int(step), rank=int(rank),
                              i=int(i), j=int(j), k=int(k), line=LINES.get(reason)))
            continue
        step, rank, i, j, k, itp, itc, year, day = map(int, parts[:9])
        keys = SCHEMA[stage].split()
        require(rank == 2 and (i,j) == (34,31) and k in (27,28) and 20538 <= step <= 20541, 'Trace scope')
        require(len(parts) == 10+len(keys), f'Actual field count: {stage}')
        utc = datetime(year,1,1,tzinfo=timezone.utc)+timedelta(days=day-1,seconds=float(parts[9]))
        require(utc == datetime(2025,11,12,6,20,tzinfo=timezone.utc)
                +timedelta(minutes=step-20540), 'Model UTC and step')
        records.append(dict(stage=stage, step=step, rank=rank, i=i, j=j, k=k,
                            itp=itp,itc=itc,UTC=utc.isoformat(),line=LINES[stage],
                            values=dict(zip(keys,map(float,parts[10:]),strict=True))))
    index={(r['step'],r['k'],r['stage']):r for r in records}
    require(len(records)==len(index),'Unique trace stages')
    return records, stops, index


def check(index):
    stages = sorted({(step,k) for step,k,_ in index})
    comparisons = []
    root_diagnostics = []
    chemistry = []
    domain_checks = []
    for step,k in stages:
        data={tag:rec['values'] for (st,kl,tag),rec in index.items() if (st,kl)==(step,k)}

        def compare(name, actual, recomputed):
            require(actual==recomputed or (math.isnan(actual) and math.isnan(recomputed)) or
                    math.isclose(actual,recomputed,rel_tol=2e-11,abs_tol=1e-280),
                    f'{step}/{k} {name}: {actual} vs {recomputed}')
            comparisons.append(dict(step=step,k=k,variable=name,actual=actual,recomputed=recomputed))

        if 'TERMS' in data:
            q=data['CHEM_INPUT']
            r=data['REACTIONS']
            xn=r['xnmbarm']
            species={name:q[name]*xn/mass for name,mass in
                     dict(o2=32,o1=16,n2=28,n2d=14,no=30,n4s=14).items()}
            source={name:.5*(r[name]+r[name+'_next'])
                    for name in ('qnp','qnop','qo2p','qn2p')}
            contributions=dict(
                a=[source['qnop'],r['rk2']*q['op_upd']*species['n2'],
                   r['rk7']*r['nplus']*species['o2'],
                   .5*(r['beta9']+r['beta9_next'])*species['no']],
                b=[source['qo2p'],r['rk1']*q['op_upd']*species['o2'],
                   r['rk6']*r['nplus']*species['o2'],
                   r['rk26']*q['xiop2d']*q['o2']/32],
                c=[r['rk4']*species['n4s'],r['rk5']*species['no']],
                d=[source['qn2p'],r['rk16']*q['xiop2p']*q['n2']/28,
                   r['rk23']*q['xiop2d']*q['n2']/28],
                e=[r['rk3']*species['o1'],r['rk9']*species['o2']],
                fg=[q['op_upd'],r['nplus']], h=[r['rk9']*species['o2']])
            for name,values in contributions.items():
                actual=data['TERMS'][name]
                calc=sum(values)
                require(abs(actual-calc)<=2e-13*sum(map(abs,values))+1e-280,
                        f'Chemical term {step}/{k}/{name}')
                comparisons.append(dict(step=step,k=k,variable=name,actual=actual,recomputed=calc))
            chemistry.append(dict(step=step,k=k, terms=data['TERMS'],
                                  concentrations_cm3=species, source_contributions=contributions))
        if 'COEFF' in data:
            require(data['COEFF']==data['CALL'], 'Same a0:a4 at caller and solver')
        if 'CALL' in data:
            a,b,c,d,e,fg,h = data['TERMS'].values()
            r=data['REACTIONS']
            ra1,ra2,ra3=(r[n] for n in ('ra1','ra2','ra3'))
            expected=[
                -e*c*(a+b+d),
                -(ra1*(e*(c*fg+b)+d*(c+h))+ra2*(e*(a+d)-h*d)+ra3*c*(a+b))/4,
                (ra1*(e*c-(ra2*e+ra3*c)*fg-ra2*d-ra3*b)-ra2*ra3*a)/6,
                ra1*(ra2*e+ra3*c-ra2*ra3*fg)/4,
                ra1*ra2*ra3]
            for j,calc in enumerate(expected):
                compare(f'a{j}',data['CALL'][f'a{j}'],calc)
            coefficients=[data['CALL'][f'a{j}']*weight for j,weight in zip(range(4,-1,-1),(1,4,6,4,1))]
            if all(math.isfinite(x) for x in coefficients) and coefficients[0]:
                # Conditioning diagnostic only. No roots are fed back to the model.
                scale=max((abs(x/coefficients[0])**(1/p) for p,x in enumerate(coefficients[1:],1)),default=1) or 1
                normalized=[x/coefficients[0]/scale**p for p,x in enumerate(coefficients)]
                all_roots=np.roots(normalized)*scale
                v=data.get('SOLVER_ROOT',{}).get('ne_raw')
                residual=None
                if v is not None and math.isfinite(v):
                    x=v/scale
                    terms=[y*x**(4-p) for p,y in enumerate(normalized)]
                    residual=abs(sum(terms))/max(sum(map(abs,terms)),np.finfo(float).tiny)
                root_diagnostics.append(dict(step=step,k=k,production_root=v,
                    independent_roots=[[float(z.real),float(z.imag)] for z in all_roots],
                    positive_near_real_roots=sum(int(z.real>0 and abs(z.imag)<1e-10*max(1.,abs(z.real))) for z in all_roots),
                    polynomial_relative_residual=residual))
        if 'CUBIC_INPUT' in data:
            a0,a1,a2,a3,a4=data['COEFF'].values()
            ch,cg,discriminant=data['CUBIC_INPUT'].values()
            compare('ch',ch,-(a4*a0-4*a3*a1+3*a2*a2)/12)
            compare('cg',cg,(a4*(a2*a0-a1*a1)-a3*(a3*a0-a1*a2)+a2*(a3*a1-a2*a2))/4)
            compare('complex_sqrt_argument',discriminant,cg*cg+4*ch**3+1e-300)
        if 'Q_RAD' in data:
            qarg=data['Q_RAD']['q_argument']
            rlam=data['RESOLVENT']['rlam']
            compare('q_sqrt_argument',qarg,(2*rlam+a2)**2-a4*a0+1e-300)
            domain_checks.append(dict(step=step,k=k,line=308,radicand=qarg,
                                      domain_legal=math.isfinite(qarg) and qarg>=0))
        if 'FINAL_RAD' in data:
            _,w3,rlam,rad,a4=data['FINAL_RAD'].values()
            q=data['Q']['q']
            compare('final_sqrt_argument',rad,w3*w3-a4*(a2+2*rlam-q))
            if all(math.isfinite(v) for v in (w3,rlam,a4,a2,q)):
                with localcontext() as ctx:
                    ctx.prec=75
                    x,y,z,c2,t=map(Decimal.from_float,(w3,rlam,a4,a2,q))
                    lhs=x*x
                    rhs=z*(c2+2*y-t)
                    magnitude=abs(lhs)+abs(rhs)
                    domain_checks.append(dict(step=step,k=k,line=325,radicand=rad,
                        domain_legal=math.isfinite(rad) and rad>=0,
                        high_precision_from_sampled_operands=str(lhs-rhs),
                        signed_margin=float((lhs-rhs)/magnitude) if magnitude else None))
            if 'SOLVER_ROOT' in data:
                compare('solver_root',data['SOLVER_ROOT']['ne_raw'],(w3+math.sqrt(rad))/a4)
        if 'RETURN' in data:
            compare('returned_root',data['RETURN']['ne_raw'],data['SOLVER_ROOT']['ne_raw'])
        if 'DENOMS' in data:
            root,d1,d2,d3=data['DENOMS'].values()
            raw=data['RETURN']['ne_raw']
            compare('ne_used',root,max(1.,raw))
            compare('d_n2p',d1,e+ra3*root)
            compare('d_o2p',d2,c+ra2*root)
            compare('d_nop',d3,ra1*root)
        if 'IONS' in data:
            if d1==0 or d2==0 or d3==0:
                raise ValueError('Original ion write observed despite zero denominator')
            o2p=(b+h*d/d1)/d2
            nop=(a+d*(e-h)/d1+c*(b+h*d/d1)/d2)/d3
            compare('nop',data['IONS']['nop'],nop)
            compare('o2p',data['IONS']['o2p'],o2p)
            compare('n2p',data['IONS']['n2p'],d/d1)
            compare('nop_diagnostic',data['DIVIDE']['nop_recomputed'],nop)
    return comparisons,root_diagnostics,chemistry,domain_checks


def safe(obj):
    if isinstance(obj,dict):
        return {k:safe(v) for k,v in obj.items()}
    if isinstance(obj,list):
        return [safe(v) for v in obj]
    if isinstance(obj,float) and not math.isfinite(obj):
        return str(obj)
    return obj


def table(filename, records, stages):
    key_fields='stage step UTC rank i j k itp itc line'.split()
    fieldnames=key_fields+'variable value units finite is_nan is_inf sign zero'.split()
    with (OUT/filename).open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fieldnames,lineterminator='\n')
        writer.writeheader()
        for r in records:
            if r['stage'] not in stages:
                continue
            for name,val in r['values'].items():
                writer.writerow(dict({k:r[k] for k in key_fields},variable=name,value=val,units=unit(name),
                    finite=math.isfinite(val),is_nan=math.isnan(val),is_inf=math.isinf(val),zero=val==0,
                    sign='unordered' if math.isnan(val) else 'negative' if math.copysign(1,val)<0 else 'positive'))


def plots(records):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    figures=OUT/'figures'
    require(figures.resolve()==figures,'Project output path')
    figures.mkdir(exist_ok=True)
    for name,groups,labels in (
        ('ion_densities',[('IONS',('nop','o2p','op_upd'))],['Model ion outputs (cm⁻³)']),
        ('quartic_solver',[('CALL',('a0','a1','a2','a3','a4')),
                          ('SOLVER_ROOT',('ne_raw',)),('FINAL_RAD',('final_argument',))],
                         ['Signed coefficients (native units)','Returned root (cm⁻³)','Final radicand']),
        ('nop_formula',[('NOP_TERMS',('a_direct','n2p_to_nop','o2p_to_nop')),
                        ('DENOMS',('d_n2p','d_o2p','d_nop'))],
                       ['Numerator contributions (cm⁻³ s⁻¹)','Three denominators (s⁻¹)']),
    ):
        if not any(r['stage'] in {stage for stage,_ in groups} for r in records):
            continue
        fig,axes=plt.subplots(len(groups),2,figsize=(10,3*len(groups)),squeeze=False,layout='constrained')
        for row,((stage,fields),label) in enumerate(zip(groups,labels)):
            for col,k in enumerate((27,28)):
                ax=axes[row,col]
                selected=[r for r in records if r['stage']==stage and r['k']==k]
                for field in fields:
                    ax.plot([r['step'] for r in selected],[r['values'][field] for r in selected],'o-',label=field)
                if stage=='CALL' and selected:
                    positive=[abs(v) for r in selected for v in r['values'].values() if v!=0 and math.isfinite(v)]
                    if positive:
                        ax.set_yscale('symlog',linthresh=min(positive)*.1)
                ax.axhline(0,color='0.75',linewidth=.8)
                ax.set(xlabel='VAL4 step',ylabel=label,title=f'k={k}',xticks=range(20538,20542))
                ax.legend(fontsize='small')
        fig.suptitle('VAL4 DEBUG ONLY | rank 2 | i=34, j=31')
        fig.savefig(figures/f'{name}.png',dpi=155)
        plt.close(fig)


def main():
    inputs()
    work=LOCAL/'repro'
    receipt=load(OUT/'run_receipt.json')
    claim=load(OUT/'execution_claim.json')
    launch=load(work/'launch_once.json')
    require(receipt['run_id']==claim['run_id'] and launch['launch_count']==1 and
            receipt['cleanup'] and sha(work/'status.json')==receipt['status_SHA256'],'Single launch and cleanup')
    rank_logs=[work/f'rank_{rank:03d}.log' for rank in range(4)]
    records,stops,index=decode(rank_logs[2])
    comparisons,roots,chemistry,domain_checks=check(index)
    for filename,stages in (
        ('vquart_inputs.csv',{'CALL','COEFF','TERMS'}),
        ('vquart_intermediates.csv',{'CUBIC_INPUT','RESOLVENT','P_RAW','Q_RAD','Q','PQ','FINAL_RAD','SOLVER_ROOT','RETURN'}),
        ('nop_formula_trace.csv',{'DENOMS','NOP_TERMS','DIVIDE','IONS'}),
        ('reaction_coefficients.csv',{'CHEM_INPUT','REACTIONS'}),
    ):
        table(filename,records,stages)
    first_negative={name:next((r for r in records if r['stage']=='IONS' and r['k']==28 and
                              math.isfinite(r['values'][name]) and r['values'][name]<0),None)
                    for name in ('nop','o2p')}
    first_bad=next((r for r in records if any(not math.isfinite(x) for x in r['values'].values())),None)
    rank_exit=work/'rank_002_exit.json'
    prior_alignment=[]
    with (v74.OUT/'upstream_variables.csv').open() as stream:
        for row in csv.DictReader(stream):
            name=row['variable']
            step=int(row['step'])
            if row['stage']!='INPUT' or name not in ('nop','o2p') or row['finite']!='True':
                continue
            k=int(row['k'])
            # elden writes O2+ to the new slot; lamdas reads the old slot.
            key=(step-(name=='o2p'),k,'IONS')
            if key not in index:
                continue
            current=index[key]['values'][name]
            previous=float(row['value'])
            prior_alignment.append(dict(field=name, k=k, elden_step=key[0], lamdas_step=step,
                V75=current,V74=previous,approximate_match=math.isclose(current,previous,rel_tol=1e-10)))
    save(OUT/'first_nonfinite_evidence.json',safe(dict(run_id=receipt['run_id'],stop=stops,
        first_nonfinite_probe=first_bad, first_observed_finite_negative_k28=first_negative,
        real_sqrt_domain_checks=domain_checks, chemical_source_recalculations=chemistry, V74_alignment=prior_alignment,
        last_sample=records[-1] if records else None, quartic_diagnostics=roots, formula_check_count=len(comparisons),
        max_absolute_recalculation_difference=max((abs(c['actual']-c['recomputed']) for c in comparisons
            if math.isfinite(c['actual']) and math.isfinite(c['recomputed'])),default=None),
        rank_2_returncode=load(rank_exit)['returncode'] if rank_exit.exists() else None,
        rank_log_SHA256={p.name:sha(p) for p in rank_logs if p.exists()},production_ELF_SHA256=sha(ELF))))
    plots(records)


if __name__=='__main__':
    main()
