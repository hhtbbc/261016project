"""Check V78 provenance, source invariants and the V77 evidence reused in the audit."""
import csv
import hashlib
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT/'experiments'
V77 = EXP/'thermosphere_val4_boundary_counterfactual_v77'
V76 = EXP/'thermosphere_val4_ion_production_first_negative_v76'
OUT = EXP/'thermosphere_val4_physical_basis_audit_v78'
SRC = ROOT/'third_party/TIEGCM2.0/src'
BUILD = EXP/'tiegcm2_apex2023_v1'


def sha(p):
    digest = hashlib.sha256()
    with p.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            digest.update(chunk)
    return digest.hexdigest()


def require(condition, context):
    if not condition:
        raise ValueError(context)


def rows(p):
    with p.open() as stream:
        yield from csv.DictReader(stream)


def load(p):
    return json.loads(p.read_text())


def verify():
    require(OUT.resolve()==OUT, 'Project audit directory')
    manifests = {}
    for exp in (V76,V77):
        lines = (exp/'artifact_sha256.txt').read_text().splitlines()
        for line in lines:
            expected,path = line.split(maxsplit=1)
            require(sha(ROOT/path)==expected,path)
        manifests[exp.name] = {'entries':len(lines), 'sha256':sha(exp/'artifact_sha256.txt')}
    external = {v['path']:v['sha256'] for v in load(ROOT/'configs/external-assets.json')['assets']
                if 'sha256' in v}
    identities = {}
    for name in ('aurora','qrj','qinite','dynamics','elden','addiag','cons','params','esmf'):
        p=SRC/f'{name}.F'
        digest=sha(p)
        require(digest==external[str(p.relative_to(ROOT))],str(p))
        identities[name]=digest
    v76 = load(V76/'source_identity.json')
    for name in ('aurora','qrj','qinite'):
        require(sha(BUILD/f'{name}.o')==v76[name]['production_object_SHA256']
                and identities[name]==v76[name]['source_SHA256'],f'V76 object {name}')
    apex = load(BUILD/'apex_provenance.json')
    require(sha(BUILD/'apex.F90')==apex['source_sha256'],'Official pinned apex overlay')
    elf = sha(BUILD/'tiegcm2.0')
    require(elf=='f60832a66caf7f95d5de8e7aafa44f0b6981ae38d130fe237b9df28fdf896776','ELF')
    compiled_sources=(BUILD/'Srcfiles').read_text().splitlines()
    require(all(k+'.F' in compiled_sources for k in ('aurora','qrj','qinite','dynamics','elden')),'Compile membership')
    calls=(SRC/'dynamics.F').read_text().lower()
    require([calls.index('call '+name+'(') for name in ('qrj','qinite','aurora','elden')]
            ==sorted(calls.index('call '+name+'(') for name in ('qrj','qinite','aurora','elden')),
            'Actual producer/consumer order')
    aur=(SRC/'aurora.F').read_text().splitlines()
    require('.22/.7' in aur[1123] and 'qn2p_aur(lev1-1,i)' in aur[1124]
            and '0.7*xn2' in aur[1027] and 'qtef' in aur[1125] and 'qop ' in aur[1119],
            'Increment scaling and adjacent O+ and heating writes')
    defs=(BUILD/'defs.h').read_text()
    require(all(re.search(r'#define\s+'+key+r'\s+\('+val+r'\)',defs)
                for key,val in dict(NLEV='28',ZIBOT='-7[.]0',ZITOP='7[.]0',ZMBOT='-6[.]75').items()),
            'Pressure grid definitions')
    zs=[(float(r['ZG28_cm'])/100000,float(r['ZG29_cm'])/100000)
        for r in rows(V77/'hourly_native_interval_column.csv') if r['species']=='qnp']
    require(len(zs)==342 and all(0<a<b for a,b in zs),'Native geometry')
    count=0
    max_error=0.
    for r in rows(V77/'candidate_comparison.csv'):
        u,l,p=(float(r[key]) for key in ('U_aur','L_aur','q_pre29'))
        scale=.22/.7 if r['species']=='qnp' else 1.
        c=scale*u*math.sqrt(u/l)
        d=scale*max(0.,(3*u-l)/2)
        b=scale*u
        require(l>=u>0 and p>=0 and 0<=d<=c<=b,'Same-state ordering on V77 support')
        for val,m in ((c,'C'),(d,'D'),(b,'B')):
            actual=float(r['delta_'+m])
            error=abs(actual-val)/max(abs(actual),abs(val),1e-300)
            max_error=max(max_error,error)
            require(error<=6e-13 and math.isfinite(float(r['q29_'+m])),'Recomputed increment')
        count+=1
    require(count==61623,'Candidate row count')
    refs=list(rows(OUT/'evidence_matrix.csv'))
    require(len({r['id'] for r in refs})==len(refs) and len(refs)==12,'Unique evidence IDs')
    require(all(r['support_limit'] and r['locator'] and r['version'] for r in refs),'Scoped evidence')
    for r in refs:
        require(r['url'].startswith('https://') or (ROOT/r['url']).is_file(),r['id'])
        if r['DOI']:
            require(re.fullmatch(r'10\.\d{4,9}/\S+',r['DOI']),r['id'])
    frozen=load(V77/'paired_run_acceptance_preregistration.json')
    audit=list(rows(OUT/'threshold_feasibility.csv'))
    decision=load(OUT/'admission_decision.json')
    require(len(frozen['physical_metrics'])==7 and all(x['threshold'] is None for x in frozen['physical_metrics'])
            and len(audit)==8 and all(not x['numeric_physical_limit'] for x in audit[1:])
            and audit[0]['numeric_physical_limit']=='0' and not decision['paired_integration_authorized']
            and decision['outcome']=='C' and decision['physical_error_tolerances_frozen']==0,'Gate alignment')
    result=dict(status='PASS_EVIDENCE_CONSISTENCY_NOT_PHYSICAL_VALIDATION',
        historical_manifests=manifests,local_sources_sha256=identities,
        apex_SHA256=apex['source_sha256'],apex_commit=apex['commit'],
        production_ELF_SHA256=elf,source_membership_verified=True,
        candidate_rows_checked=count,max_relative_recomputed_increment_error=max_error,
        geometry=dict(hours=len(zs),ZG28_km=[min(a for a,b in zs),max(a for a,b in zs)],
                      ZG29_km=[min(b for a,b in zs),max(b for a,b in zs)],
                      dz_km=[min(b-a for a,b in zs),max(b-a for a,b in zs)],last_hour_km=zs[-1]),
        literature_matrix_rows=len(refs),physical_error_thresholds_established=0,
        model_launches=0,DEN_label_reads=0,verifier_SHA256=sha(Path(__file__)))
    (OUT/'independent_verification.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    verify()
