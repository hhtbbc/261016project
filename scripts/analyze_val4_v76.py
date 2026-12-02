"""Reconcile the sampled spectral, background and auroral source assignments."""
import csv
from collections import Counter
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from itertools import groupby
import math
import re

from trace_val4_v76 import OUT, LOCAL, ELF, inputs, require, sha, load, save, v75

IONS=('qnp','qo2p','qn2p')
SCHEMA={
    'QRJ_INPUT':'sco2 sco1 scn2 tn o2 o1 n2 n4s xnmbari f107 f107a',
    'QRJ_ZERO':'qnp qo2p qn2p',
    'QRJ_BAND_CROSS':('qnp qo2p qn2p pre_qnp pre_qo2p pre_qn2p band sigin4s '
                      'sum1 ioniz_o2 ioniz_n2 electron_o2 electron_n2'),
    'QRJ_CONVERT_INPUT':'qnp qo2p qn2p mix_n mix_o2 mix_n2 xnmbari di_o2_freq di_n2_freq',
    'QRJ_CONVERT':'qnp qo2p qn2p density_n density_o2 density_n2 di_o2 di_n2',
    'QRJ_OUT':'qnp qo2p qn2p',
    'QIN_IN':'qnp qo2p qn2p o2 o1 n2 xnmbari vo2 vo1 vn2',
    'QIN_ADD':'qnp qo2p qn2p qbo2 qbn2 xnmbari o2i n2i add_qnp add_qo2p add_qn2p',
    'QIN_OUT':'qnp qo2p qn2p',
    'AUR_IN':('qnp qo2p qn2p tn o2 o1 n2 barm alfa1 alfa2 alfa3 '
              'eflux1 eflux2 eflux3 cusp drizl'),
    'AUR_LOCAL':'local_o2 local_n2 qsum denom o2 n2 o1 qia_o2 qia_n2 rmass_o2 rmass_n2',
    'AUR_INNER_IN':'qnp qo2p qn2p upper_o2 lower_o2 upper_n2 lower_n2',
    'AUR_INNER_OUT':'qnp qo2p qn2p',
    'AUR_TOP':('qnp qo2p qn2p upper_o2 lower_o2 upper_n2 lower_n2 '
               'weighted_upper_o2 weighted_lower_o2 weighted_upper_n2 '
               'weighted_lower_n2 add_qo2p add_qn2p add_qnp'),
    'AUR_TOP_OUT':'qnp qo2p qn2p',
}
LINE_MAP={
    'QRJ_BAND_CROSS':dict(zip(IONS,(274,277,275))),
    'QRJ_OUT':dict(zip(IONS,(328,326,327))),
    'QIN_OUT':dict(zip(IONS,(128,124,127))),
    'AUR_INNER_OUT':dict(zip(IONS,(1075,1069,1073))),
    'AUR_TOP_OUT':dict(zip(IONS,(1124,1118,1122))),
}
META='step UTC rank i j interface itp itc stage'.split()


def read_log(path):
    with path.open() as stream:
        for line in stream:
            if not line.lstrip().startswith('V76 '):
                continue
            parts=line.split()
            stage=parts[1]
            if stage=='STOP':
                continue
            step,rank,i,j,k,itp,itc,year,day=map(int,parts[2:11])
            utc=datetime(year,1,1,tzinfo=timezone.utc)+timedelta(days=day-1,seconds=float(parts[11]))
            require((rank,i,j)==(2,34,31) and 27<=k<=29 and 1<=step<=20541,'Probe scope')
            expected=datetime(2025,10,29,tzinfo=timezone.utc)+timedelta(minutes=step)
            require(utc==expected and itp==1+(step+1)%2 and itc==3-itp,'Step, UTC and slots')
            data=dict(zip(SCHEMA[stage].split(),map(float,parts[12:]),strict=True))
            yield dict(zip(META,(step,utc.isoformat(),rank,i,j,k,itp,itc,stage))),data


def trace_writers(scope):
    names={'QRJ':'qrj_production_trace.csv','QIN':'qinite_production_trace.csv',
           'AUR':'aurora_boundary_trace.csv'}
    writers={}
    for key,path in names.items():
        fields=dict.fromkeys(field for stage,items in SCHEMA.items() if stage.startswith(key)
                             for field in items.split())
        writer=csv.DictWriter(scope.enter_context((OUT/path).open('w',newline='')),
                              fieldnames=[*META,*fields],lineterminator='\n')
        writer.writeheader()
        writers[key]=writer
    return writers


class Audit:
    def __init__(self):
        self.errors=[]
        self.checks=Counter()
        self.max_scaled_error={}
        self.counts=Counter()
        self.first={}
        self.extrema={}
        self.boundary_cases=Counter()
        self.background_signs=Counter()
        self.crossings=Counter()
        self.steps=[]
        self.summaries={}
        self.anchors={}

    def compare(self,key,actual,expected,scale=None):
        self.checks[key]+=1
        if scale is None:
            scale=max(abs(actual),abs(expected),1e-300)
        error=abs(actual-expected)/max(scale,1e-300)
        self.max_scaled_error[key]=max(error,self.max_scaled_error.get(key,0.))
        if not math.isfinite(error) or error>3e-12:
            if len(self.errors)<20:
                self.errors.append(dict(step=self.steps[-1],check=key,actual=actual,expected=expected,
                                        scaled_difference=error))

    def transfer(self,key,left,right):
        for name in IONS:
            self.compare(key,right[name],left[name])

    def write(self,meta,old,new,inputs):
        stage=meta['stage']
        for name in IONS:
            a,b=old[name],new[name]
            key=f'{stage}/{meta["interface"]}/{name}'
            if b<0:
                self.counts[key]+=1
            if a>=0 and b<0:
                self.crossings[key]+=1
                self.first.setdefault(f'{meta["interface"]}/{name}',
                    dict(meta,species=name,line=LINE_MAP[stage][name],before=a,after=b,inputs=inputs))

    def analyze_step(self,batch,summary):
        kstep=batch[0][0]['step']
        require(kstep==(self.steps[-1]+1 if self.steps else 1),'Contiguous valid steps from cold start')
        self.steps.append(kstep)
        grouped={}
        for meta,data in batch:
            stage,k=meta['stage'],meta['interface']
            if stage=='QRJ_BAND_CROSS':
                before={name:data['pre_'+name] for name in IONS}
                increments=(data['sigin4s']*data['sum1'],
                            data['ioniz_o2']+data['ioniz_o2']*data['electron_o2'],
                            data['ioniz_n2']+data['ioniz_n2']*data['electron_n2'])
                for name,inc in zip(IONS,increments):
                    self.compare('spectral_negative_crossing',data[name],before[name]+inc,abs(before[name])+abs(inc))
                self.write(meta,before,data,data)
            else:
                require((stage,k) not in grouped,'Single record for each stage/interface')
                grouped[stage,k]=(meta,data)

        def get(stage,k):
            return grouped[stage,k][1]

        for j in (27,28):
            if ('AUR_LOCAL',j) not in grouped:
                continue
            val=get('AUR_LOCAL',j)
            self.compare('aurora_local_o2',val['local_o2'],val['qsum']*val['o2']/
                         (val['rmass_o2']*val['denom'])+val['qia_o2'])
            self.compare('aurora_local_n2',val['local_n2'],val['qsum']*.7*max(val['n2'],1e-8)/
                         (val['rmass_n2']*val['denom'])+val['qia_n2'])

        for k in (28,29):
            if ('QRJ_OUT',k) not in grouped:
                continue
            z=get('QRJ_ZERO',k)
            require(all(z[name]==0 for name in IONS),'qrj resets shared column')
            raw=get('QRJ_CONVERT_INPUT',k)
            conv=get('QRJ_CONVERT',k)
            out=get('QRJ_OUT',k)
            for name,dim in zip(IONS,('n','o2','n2')):
                self.compare('qrj_number_density',conv['density_'+dim],
                             raw['mix_'+dim]*raw['xnmbari'])
                correction=conv['di_o2'] if name=='qo2p' else conv['di_n2']
                sign=1 if name=='qnp' else -1
                base=conv[name]*conv['density_'+dim]
                self.compare('qrj_convert',out[name],base+sign*correction,abs(base)+abs(correction))
            for dim in ('o2','n2'):
                self.compare('qrj_dissociation',conv['di_'+dim],
                             raw['di_'+dim+'_freq']*conv['density_'+dim])
            self.transfer('qrj_preconvert_transfer',raw,conv)
            self.write(grouped['QRJ_OUT',k][0],conv,out,conv)
            if ('QIN_OUT',k) not in grouped:
                continue
            qi=get('QIN_IN',k)
            qadd=get('QIN_ADD',k)
            qout=get('QIN_OUT',k)
            self.transfer('qrj_to_qinite',out,qi)
            self.transfer('qinite_input_transfer',qi,qadd)
            for name, factor, source in zip(IONS,(.14,.67,.86),('qbn2','qbo2','qbn2')):
                increment=factor*qadd[source]*qadd['xnmbari']
                self.compare('qinite_increment',qadd['add_'+name],increment)
                self.compare('qinite_add',qout[name],qi[name]+increment,abs(qi[name])+abs(increment))
                if increment<0:
                    self.background_signs[f'{k}/{name}/negative_increment']+=1
            self.write(grouped['QIN_OUT',k][0],qi,qout,qadd)
            stage='AUR_INNER_OUT' if k==28 else 'AUR_TOP_OUT'
            if (stage,k) not in grouped:
                continue
            aur_in=get('AUR_IN',k)
            pre=get('AUR_INNER_IN' if k==28 else 'AUR_TOP',k)
            post=get(stage,k)
            self.transfer('qinite_to_aurora',qout,aur_in)
            self.transfer('aurora_entry_to_write',aur_in,pre)
            for dim in ('o2','n2'):
                self.compare('aurora_operand_from_local',pre['upper_'+dim],get('AUR_LOCAL',28)['local_'+dim])
                self.compare('aurora_operand_from_local',pre['lower_'+dim],get('AUR_LOCAL',27)['local_'+dim])
            for name,dim in zip(IONS,('n2','o2','n2')):
                u,l=pre['upper_'+dim],pre['lower_'+dim]
                factor=.22/.7 if name=='qnp' else 1.
                if k==29:
                    p,m=1.5*u,.5*l
                    self.compare('aurora_weight_upper',pre['weighted_upper_'+dim],p)
                    self.compare('aurora_weight_lower',pre['weighted_lower_'+dim],m)
                    d=factor*(p-m)
                    self.compare('aurora_diagnostic_delta',pre['add_'+name],d,factor*(abs(p)+abs(m)))
                    self.boundary_cases[(name,sign_name(u),sign_name(l),sign_name(d))]+=1
                    # The unparenthesized original O2+ and N2+ assignments sum first, then subtract.
                    expected=pre[name]+d if name=='qnp' else (pre[name]+p)-m
                    scale=abs(pre[name])+factor*(abs(p)+abs(m))
                else:
                    d=factor*math.sqrt(u*l)
                    expected=pre[name]+d
                    scale=abs(pre[name])+abs(d)
                self.compare('aurora_actual_write',post[name],expected,scale)
                key=f'{k}/{name}/{stage}'
                lo,hi=self.extrema.get(key,(math.inf,-math.inf))
                self.extrema[key]=(min(lo,post[name]),max(hi,post[name]))
            meta=grouped[stage,k][0]
            self.write(meta,pre,post,pre)
            row={key:meta[key] for key in META[:-1]}
            for suffix,entry in (('qrj',out),('qinite',qout),('aurora',post)):
                row.update({name+'_'+suffix:entry[name] for name in IONS})
            summary.writerow(row)
            for suffix,entry in (('qrj',out),('qinite',qout)):
                for name in IONS:
                    if entry[name]<0:
                        self.counts[f'{suffix}/{k}/{name}']+=1
            self.summaries[kstep,k]=row
            if k==29:
                self.anchors[kstep]=(pre,post)


def sign_name(x):
    return 'positive' if x>0 else 'negative' if x<0 else 'zero'


def v75_reference(audit,work):
    p=v75.OUT/'reaction_coefficients.csv'
    checks=[]
    with p.open() as stream:
        for row in csv.DictReader(stream):
            field=row['variable']
            if row['stage']!='REACTIONS' or field not in (*IONS,*(f'{n}_next' for n in IONS)):
                continue
            k=int(row['k'])+(field.endswith('_next'))
            step=int(row['step'])
            if (step,k) not in audit.summaries:
                continue
            value=audit.summaries[step,k][field.removesuffix('_next')+'_aurora']
            ref=float(row['value'])
            checks.append(dict(step=step,interface=k,variable=field,V75=ref,V76=value,
                               match=math.isclose(value,ref,rel_tol=2e-9,abs_tol=1e-15)))
    reference=load(v75.OUT/'first_nonfinite_evidence.json')
    fault=next((x['radicand'] for x in reference['real_sqrt_domain_checks']
                if x['step']==20541 and x['k']==28 and x['line']==308),None)
    final=witness(work)
    return dict(V75_evidence_SHA256=sha(v75.OUT/'first_nonfinite_evidence.json'),
                V75_independent_formula_checks=reference['formula_check_count'],
                production_rate_alignment=checks, expected_radicand=fault,
                radicand_matches=(fault is not None and final['radicand'] is not None and
                    math.isclose(fault,final['radicand'],rel_tol=1e-7)),V76_guard=final)


def witness(path):
    radicand=None
    stops=[]
    with path.open() as f:
        for line in f:
            if 'V75 Q_RAD ' in line and line.split()[2:7]==['20541','2','34','31','28']:
                radicand=float(line.split()[-1])
            if 'V75 STOP' in line or 'V76 STOP' in line:
                stops.append(line.strip())
    return dict(radicand=radicand,stops=stops)


def plots(audit):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    figures=OUT/'figures'
    require(figures.resolve()==figures,'Project output path')
    figures.mkdir(exist_ok=True)
    steps=[s for s,k in audit.summaries if k==29]
    if not steps:
        return
    labels=('N⁺','O₂⁺','N₂⁺')
    fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True,layout='constrained')
    for ax,name,label in zip(axes,IONS,labels):
        for k in (28,29):
            series=[(s,audit.summaries[s,k][name+'_aurora']) for s in steps if (s,k) in audit.summaries]
            if series:
                ax.plot(*zip(*series),linewidth=.75,label=f'interface {k}')
        ax.axhline(0,color='0.55',linewidth=.7)
        ax.set_ylabel(f'{label} (cm⁻³ s⁻¹)')
        ax.legend()
    axes[-1].set_xlabel('VAL4 step')
    fig.savefig(figures/'ion_rates_full_window.png',dpi=155)
    plt.close(fig)

    fig,axes=plt.subplots(2,1,figsize=(10,6),sharex=True,layout='constrained')
    for ax,dim,name in zip(axes,('o2','n2'),('qo2p','qn2p')):
        for field in ('upper_'+dim,'lower_'+dim,'add_'+name):
            ax.plot(steps,[audit.anchors[s][0][field] for s in steps],linewidth=.8,label=field)
        ax.plot(steps,[audit.anchors[s][1][name] for s in steps],linewidth=.8,label='actual output')
        ax.axhline(0,color='0.55',linewidth=.7)
        ax.set_ylabel(f'{name} (cm⁻³ s⁻¹)')
        ax.legend()
    axes[-1].set_xlabel('VAL4 step')
    fig.savefig(figures/'auroral_top_extrapolation.png',dpi=155)
    plt.close(fig)

    fig,axes=plt.subplots(3,1,figsize=(10,8),layout='constrained')
    for ax,name,label in zip(axes,IONS,labels):
        initial=audit.first.get(f'29/{name}',{}).get('step',steps[-1])
        ss=[s for s in steps if initial-3<=s<=initial+3]
        for stage in ('qrj','qinite','aurora'):
            ax.plot(ss,[audit.summaries[s,29][name+'_'+stage] for s in ss],'o-',label=stage)
        ax.axhline(0,color='0.55',linewidth=.7)
        ax.axvline(initial,color='0.55',linestyle=':')
        ax.set(xlabel='VAL4 step',ylabel=f'{label} (cm⁻³ s⁻¹)',xticks=ss)
        ax.legend()
    fig.savefig(figures/'first_negative_stage_comparison.png',dpi=155)
    plt.close(fig)


def main():
    inputs()
    work=LOCAL/'repro'
    receipt=load(OUT/'run_receipt.json')
    claim=load(OUT/'execution_claim.json')
    require(receipt['run_id']==claim['run_id'] and receipt['cleanup'] and
            load(work/'launch_once.json')['launch_count']==1 and
            sha(work/'status.json')==receipt['status_SHA256'],'Run identity and cleanup')
    rank=work/'rank_002.log'
    audit=Audit()
    with ExitStack() as scope:
        writers=trace_writers(scope)
        summary=csv.DictWriter(scope.enter_context((OUT/'ion_source_stage_comparison.csv').open('w',newline='')),
            fieldnames=META[:-1]+[f'{name}_{stage}' for stage in ('qrj','qinite','aurora') for name in IONS],
            lineterminator='\n')
        summary.writeheader()
        for _,group in groupby(read_log(rank),key=lambda x:x[0]['step']):
            batch=list(group)
            for meta,data in batch:
                writers[meta['stage'].split('_',1)[0]].writerow({**meta,**data})
            audit.analyze_step(batch,summary)
    cross=v75_reference(audit,rank)
    save(OUT/'first_negative_evidence.json',dict(run_id=receipt['run_id'],
        first_observed_step=audit.steps[0] if audit.steps else None,
        last_observed_step=audit.steps[-1] if audit.steps else None,
        full_stage_step_counts={str(k):sum(i==k for _,i in audit.summaries) for k in (28,29)},
        first_nonnegative_to_negative=audit.first,negative_stage_counts=dict(audit.counts),
        crossing_counts=dict(audit.crossings),qinite_sign_counts=dict(audit.background_signs),
        extrema=audit.extrema,boundary_sign_cases=[dict(species=n,upper=u,lower=l,increment=d,count=c)
            for (n,u,l,d),c in sorted(audit.boundary_cases.items())],
        checks=dict(audit.checks),max_scaled_errors=audit.max_scaled_error,discrepancies=audit.errors,
        V75_cross_check=cross,rank_log_SHA256={p.name:sha(p) for p in sorted(work.glob('rank_*.log'))},production_ELF_SHA256=sha(ELF)))
    require(not audit.errors,'Review any arithmetic discrepancies before claiming agreement')
    plots(audit)


if __name__=='__main__':
    main()
