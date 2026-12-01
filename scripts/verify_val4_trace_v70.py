"""Independently interpret the raw diagnostic rank logs without opening NetCDF."""
from datetime import datetime, timedelta, timezone
import re

from trace_val4_v70 import OUT, previous

STAGES=('GEO_INPUT','BEFORE_GEO_PACK','GEO_PACK','AFTER_ESMF_SMM','MAG_POINTER')
DESCRIPTION={
    'GEO_INPUT':'Geographic geopotential already nonfinite at entry to dynamo_inputs',
    'BEFORE_GEO_PACK':'Geographic dynamo geopotential nonfinite after vertical extension',
    'GEO_PACK':'ESMF geographic source array nonfinite before sparse remapping',
    'AFTER_ESMF_SMM':'Magnetic destination nonfinite immediately after ESMF remapping',
    'MAG_POINTER':'Magnetic field pointer nonfinite after subsequent field operations',
}


def main():
    root=OUT/'data_local/repro'
    receipt=previous.load(OUT/'debug_run_receipt.json')
    build=previous.load(OUT/'debug_build_manifest.json')
    claim=previous.load(OUT/'debug_execution_claim.json')
    previous.require(receipt['run_id']==claim['run_id'] and claim['launches']==1 and
        receipt['cleanup'] and previous.sha(root/'status.json')==receipt['status_SHA256'],
        'Exactly one completed debug attempt')
    previous.require(previous.sha(previous.ELF)==build['production_SHA256']==previous.ELF_SHA and
        previous.sha(OUT/'diagnostic_source.diff')==build['diff_SHA256'],'Frozen production model')
    logs={}
    hits=[]
    for rank in range(4):
        path=root/f'rank_{rank:03d}.log'
        logs[path.name]=previous.sha(path)
        for line in path.read_text(errors='replace').splitlines():
            found=re.search(r'\bV(70|69)_([A-Z0-9_]+)\s+(.+)',line)
            if not found:
                continue
            version,stage,payload=found.groups()
            fields=payload.split()
            if version=='69' and stage=='DEBUG_OBSERVATION_LIMIT':
                hits.append(dict(stage=stage,rank=int(fields[0]),step=int(fields[1]),raw=line.strip()))
                continue
            owner,step,year,doy=map(int,fields[:4])
            clock=datetime(year,1,1,tzinfo=timezone.utc)+timedelta(days=doy-1,seconds=float(fields[4]))
            previous.require(rank==owner,'Rank log attribution')
            hit=dict(stage=stage,rank=rank,step=step,UTC=clock.isoformat(),raw=line.strip())
            if len(fields)>=8:
                hit['model_indices']=list(map(int,fields[5:8]))
            if version=='70' and len(fields)==15:
                hit['height_cm']=fields[8]
                hit['below_above_cm']=fields[9:11]
                hit['owned_lon_lat_bounds']=list(map(int,fields[11:15]))
            hits.append(hit)
    lookup={name:i for i,name in enumerate(STAGES)}
    hits.sort(key=lambda r:(r['step'],lookup.get(r['stage'],len(STAGES)),r['rank']))
    first=hits[0] if hits else None
    result=dict(run_id=receipt['run_id'],earliest_observed=first,diagnostic_hits=hits,rank_logs_SHA256=logs,
        observed_stage=DESCRIPTION.get(first['stage'],'Earlier stage not established') if first else None,
        only_height_diagnostics=True,DEN_decodes=0,production_unchanged=True)
    previous.write_once(OUT/'first_nonfinite_evidence.json',result)
    print(result['observed_stage'],first,flush=True)


if __name__=='__main__':
    main()
