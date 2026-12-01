"""Historic three-hour Kp/ap bins with retrospective availability explicitly marked."""
import csv
from datetime import datetime, timedelta, timezone
import sys

import numpy as np

from train_trend_v70 import ROOT, V68, OLD_TRAIN, HASHES, LEADS, trend, sha, require, write_once
from prepare_independent_events_v62 import SOURCE, OUT as V62
from produce_events_v70 import EVENTS, load, pinned, read_csv

OUT=ROOT/'experiments/thermosphere_historical_geomagnetic_features_v70'
H=timedelta(hours=1)
STATE='RETROSPECTIVE_ONLY_AVAILABILITY_UNVERIFIED'


def feature_rows(samples,bins,source):
    for sample in samples:
        cutoff=datetime.fromisoformat(sample['cutoff_UTC'].replace('Z','+00:00'))
        deadline=cutoff-H
        boundary=deadline.replace(hour=deadline.hour//3*3,minute=0,second=0)
        row=dict(sample,information_cutoff=deadline.isoformat(),availability=STATE,
                 source_path=source['stored_path'],source_SHA256=source['source_sha256'],
                 observed_publication_time='',daily_Ap='EXCLUDED_FULL_UTC_DAY_AGGREGATE')
        for count in (1,2,4,8):
            starts=[boundary-3*H*k for k in range(count,0,-1)]
            values=[bins.get(t) for t in starts]
            row[f'bin_start_{count}']=starts[0].isoformat()
            row[f'bin_end_exclusive_{count}']=boundary.isoformat()
            require(boundary<=deadline,'Completed time bins only')
            row[f'missing_bins_{count}']=sum(v is None for v in values)
            for col,name in enumerate(('Kp','ap')):
                valid=all(v is not None for v in values)
                v=[a[col] for a in values] if valid else []
                row[f'{name}_mean_{count}']=float(np.mean(v)) if valid else None
                row[f'{name}_max_{count}']=max(v) if valid else None
        yield row


def table(path,rows):
    with path.open('x',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def build():
    require(OUT.resolve()==OUT and not OUT.exists(),'Fresh output directory')
    source=load(pinned(V62/'gfz_source_manifest.json'))
    require(SOURCE.resolve()==SOURCE and sha(SOURCE)==source['source_sha256'],'Frozen GFZ snapshot')
    bins={}
    for line in SOURCE.read_text().splitlines():
        if line.startswith('#') or not line.strip():
            continue
        s=line.split()
        if not 2021<=int(s[0])<=2025 or int(s[27]) not in (1,2):
            continue
        day=datetime(*map(int,s[:3]),tzinfo=timezone.utc)
        for i,(kp,ap) in enumerate(zip(map(float,s[7:15]),map(int,s[15:23]))):
            if 0<=kp<=9 and ap>=0:
                bins[day+3*i*H]=(kp,ap)
    train=read_csv(pinned(V68/'expanded_train_sample_manifest.csv'))
    require(len(train)==285 and all(r['role']=='TRAIN' for r in train),'D5 roles')
    candidates={r['event_id']:r for r in read_csv(pinned(V62/'geomagnetic_event_candidates.csv'))}
    val=[dict(event_id=event,cutoff_UTC=cut,role='VALIDATION_METADATA_ONLY')
         for event,*_ in EVENTS.values() for cut in candidates[event]['prediction_cutoffs'].split(';')]
    tr=list(feature_rows(train,bins,source))
    va=list(feature_rows(val,bins,source))
    require(len(va)==15,'Validation metadata count')
    OUT.mkdir()
    table(OUT/'train_feature_availability.csv',tr)
    table(OUT/'validation_feature_availability.csv',va)
    folder=OLD_TRAIN/'D5'
    for name,digest in HASHES.items():
        p=folder/name
        require(p.resolve()==p and sha(p)==digest,'D5 '+name)
    density=np.load(folder/'density_kg_m3.npy',mmap_mode='r')
    indices=np.load(folder/'sample_field_indices.npy')
    lat=np.asarray(load(pinned(ROOT/'experiments/thermosphere_multi_event_training_dataset_v65/data_quality_report.json'))['coordinates']['lat'])
    w=np.cos(np.deg2rad(lat))
    zones={'global':np.ones(len(lat),bool),'north_polar':lat>=60,
           'south_polar':lat<=-60,'middle_latitudes':abs(lat)<60}
    fields=[]
    for row,ix in zip(tr,indices):
        z=np.log(density[ix].astype('f8'))
        residual=z[3:]-trend(z[:3])
        for i,h in enumerate(LEADS):
            domains={k:(residual[i][:,mask],w[mask]) for k,mask in zones.items()}
            domains.update({f'ilev_{l:02}':(residual[i,l:l+1],w) for l in range(29)})
            for domain,(x,weight) in domains.items():
                weighted=lambda a:float(np.average(a.mean(axis=(0,2)),weights=weight))
                fields.append(dict(event_id=row['event_id'],sample_id=row['sample_id'],lead=h,domain=domain,
                                   residual_RMS=weighted(x*x)**.5,residual_mean=weighted(x),
                                   **{k:v for k,v in row.items() if k.startswith(('Kp_','ap_'))}))
    table(OUT/'train_window_residuals.csv',fields)
    return source,tr,va,fields


def main():
    if sys.argv[1:]==['--resume-associations']:
        source=load(pinned(V62/'gfz_source_manifest.json'))
        require(OUT.resolve()==OUT and not (OUT/'train_event_associations.csv').exists(),
                'Association stage already exists or wrong scope')
        tr=read_csv(OUT/'train_feature_availability.csv')
        va=read_csv(OUT/'validation_feature_availability.csv')
        fields=read_csv(OUT/'train_window_residuals.csv')
        for row in tr+va:
            require(row['source_SHA256']==source['source_sha256'],'Cached source identity')
            row['missing_bins_8']=int(row['missing_bins_8'])
        require(len(tr)==285 and len(va)==15 and len(fields)==285*3*33,'Cached data shape')
        for row in fields:
            row['lead']=int(row['lead'])
            for name in row:
                if name.startswith(('Kp_','ap_','residual_')):
                    row[name]=float(row[name]) if row[name] else None
    else:
        source,tr,va,fields=build()
    lat_domains=('global','north_polar','south_polar','middle_latitudes')
    out=[]
    events=sorted({r['event_id'] for r in tr})
    for design in ('within_event','leave_one_event_out'):
        for event in events:
            for h in LEADS:
                for domain in (*lat_domains,*(f'ilev_{l:02}' for l in range(29))):
                    selected=[r for r in fields if r['lead']==h and r['domain']==domain
                              and ((r['event_id']==event)==(design=='within_event'))]
                    for name in (k for k in selected[0] if k.startswith(('Kp_','ap_'))):
                        good=[r for r in selected if r[name] is not None]
                        x=np.array([r[name] for r in good],dtype=float)
                        groups=np.array([r['event_id'] for r in good])
                        for metric in ('residual_RMS','residual_mean'):
                            y=np.array([r[metric] for r in good])
                            # Remove event means so the pooled result is not driven by event offsets.
                            x0=x.copy()
                            for group in np.unique(groups):
                                mask=groups==group
                                x0[mask]-=x0[mask].mean()
                                y[mask]-=y[mask].mean()
                            denom=np.linalg.norm(x0)*np.linalg.norm(y)
                            out.append(dict(design=design,event=event,lead=h,domain=domain,feature=name,
                                            metric=metric,windows=len(good),events=len(set(groups)),
                                            centered_pearson=float(np.dot(x0,y)/denom) if denom>1e-15 else None))
    table(OUT/'train_event_associations.csv',out)
    write_once(OUT/'availability_receipt.json',dict(source=source['source_sha256'],
        availability=STATE,train=len(tr),validation_metadata=len(va),validation_DEN_read=0,
        complete_train_24h=sum(r['missing_bins_8']==0 for r in tr),
        complete_validation_24h=sum(r['missing_bins_8']==0 for r in va),
        evidence='Archive bins and finality flags, without vintage publication timestamps',
        publication_delay_verified=False,association='event-centered descriptive Pearson only'))


if __name__=='__main__':
    main()
