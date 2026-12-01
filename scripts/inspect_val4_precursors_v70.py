"""Inspect lower-column snapshots from the sealed DEBUG_ONLY run, excluding DEN."""
from datetime import datetime,timedelta,timezone
import math

import numpy as np
from netCDF4 import Dataset,num2date

from trace_val4_v70 import OUT,previous

FIELDS=('Z','TN','O1','O2','HE','N2')


def main():
    evidence=previous.load(OUT/'first_nonfinite_evidence.json')
    first=evidence['earliest_observed']
    previous.require(first['stage']=='GEO_INPUT','Requires a geographic fault location')
    ending=datetime.fromisoformat(first['UTC'])
    after=ending-timedelta(hours=6,minutes=22)
    run=OUT/'data_local/repro'
    rows=[]
    for path in sorted(run.glob('secondary_*.nc'))[-2:]:
        previous.require(path.resolve()==path and path.stat().st_mode&0o777==0o400,'Diagnostic-only sealed file')
        with Dataset(path) as ds:
            times=ds['time']
            times=num2date(times[:],times.units,only_use_cftime_datetimes=False)
            scale={}
            for hit in evidence['diagnostic_hits']:
                i,j,_=hit['model_indices']
                # esmf.F packs physical geographic longitude from model i+2; 1 and 2 are cyclic.
                y,x=j-1,(i-3)%72
                scale[hit['rank']]=(i,j,y,x)
            for tid,t in enumerate(times):
                if not isinstance(t,datetime):
                    t=datetime.fromisoformat(t.isoformat())
                t=t.replace(tzinfo=timezone.utc)
                if not after<=t<ending:
                    continue
                for rank,(i,j,y,x) in scale.items():
                    row=dict(rank=rank,geographic_model_ij=[i,j],source_volume=path.name,
                             UTC=t.isoformat(),record=tid,lat=float(ds['lat'][y]),lon=float(ds['lon'][x]))
                    for name in FIELDS:
                        v=ds[name]
                        previous.require(v.dimensions[0]=='time' and v.dimensions[-2:]==('lat','lon'),
                                         'Expected coordinate order')
                        previous.require(not {'scale_factor','add_offset'}&set(v.ncattrs()),
                                         'Unpacked diagnostic variables')
                        v.set_auto_maskandscale(False)
                        val=v[tid,0:3,y,x]
                        valid=np.isfinite(val)
                        for attr in ('_FillValue','missing_value'):
                            if attr in v.ncattrs():
                                for q in np.asarray(v.getncattr(attr)).ravel():
                                    if math.isfinite(float(q)) and abs(float(q))<=np.finfo(val.dtype).max:
                                        valid &= val!=np.asarray(q,dtype=val.dtype)
                        row[name]=[float(q) if good else None for q,good in zip(val,valid)]
                    rows.append(row)
    previous.require(len(rows)==14,'Seven snapshots for each of the two locations')
    result=dict(
        role='DEBUG_ONLY',source_run=evidence['run_id'],snapshots=rows,DEN_decodes=0,
        time_scope='00:00–06:00 UTC; output times precede 06:22 stop and do not capture exact substep inputs')
    target=OUT/'geographic_precursors.json'
    if target.exists():
        previous.require(previous.load(target)==result,'Independent fill-mask comparison')
    else:
        previous.write_once(target,result)


if __name__=='__main__':
    main()
