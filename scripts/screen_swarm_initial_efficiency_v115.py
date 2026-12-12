"""Metadata-only preregistration and historical TLE collection audit."""
from datetime import date,timedelta
from pathlib import Path

from astropy.time import Time,TimeDelta
from run_swarm_initial_efficiency_v115 import EX,RAW,ROOT,core,v112,Window


def tle_rows(path):
    data=core.read_json(path)
    if data['count']!=len(data['data']):
        raise ValueError('Incomplete SatChecker response')
    for row in data['data']:
        if row['satellite_id']!=39452 or row['data_source'] not in ('spacetrack','celestrak'):
            raise ValueError('Unexpected TLE identity')
        rec=v112.parse_tle(row['tle_line1'],row['tle_line2'])
        if abs((rec.epoch-Time(row['epoch'].removesuffix(' UTC'))).sec)>1:
            raise ValueError('Archive epoch mismatch')
        yield rec,row


def metadata(records,t):
    ordered=sorted((x for x in records if 0<=(t-x[0].epoch).sec<=3*86400),
                   key=lambda x:(-x[0].epoch.jd,x[1].get('date_collected',''),x[0].line1,x[0].line2))
    def info(pair):
        rec,row=pair
        collected=row.get('date_collected')
        return dict(epoch=rec.epoch.utc.isot,age_hours=(t-rec.epoch).sec/3600,
                    archive_collection=collected,source=row.get('data_source'),official_publication_utc=None,
                    lines=[rec.line1,rec.line2],
                    archive_precedes_origin=bool(collected and Time(collected.removesuffix(' UTC'))<=t),
                    availability='AVAILABILITY_UNVERIFIED')
    return [info(x) for x in ordered]


def main():
    table,_=core.configure_time_data()
    old=list((a,b) for a,b,_ in v112.archive_records())
    audit={}
    for day in ('20260621','20260622','20260623'):
        cfg=core.read_json(v112.EX/'experiment_config.json') if day=='20260621' else core.read_json(Window(day).ex/'config.json')
        text=cfg['t0'] if day=='20260621' else cfg['window']['t0'][:19]
        t=Time(text)
        candidates=metadata(old,t)
        chosen=cfg['TLE']['archive_metadata'] if day=='20260621' else cfg['TLE']['archive_record']
        selected=next(x for x in candidates if x['lines']==cfg['TLE']['lines'] and x['archive_collection']==chosen['date_collected'])
        alternate=next((x for x in candidates if x['archive_precedes_origin'] and x['lines']!=selected['lines']),None)
        audit[day]=dict(t0=t.isot,selected=selected,archive_pre_origin_distinct_candidate=alternate)
    core.dump(EX/'tle_availability.json',audit)
    history=ROOT/'data/raw/swarm_operational_initial_state_v107/swarm_Level2daily_Latest_baselines_POD_RD_Sat_A.json'
    dns_path=RAW/'dns_catalog.json'
    sp3=core.read_json(history)
    dns=core.read_json(dns_path)
    for inventory in (sp3,dns):
        if not inventory['success'] or inventory.get('more'):
            raise ValueError('Incomplete product catalogue')
    products=[{r['name']:dict(name=r['name'],path=r['path'],mtime=r['mtime'],size=r['size']) for r in inv['results']}
              for inv in (sp3,dns)]
    paths={k:RAW/(k+'.json') for k in ('Fobs','Ap','ap')}
    arrays={}
    for kind,path in paths.items():
        p=core.read_json(path)
        t,v=p['datetime'],p[kind]
        if len(t)!=len(v) or len(set(t))!=len(t):
            raise ValueError('Invalid GFZ metadata')
        status=p.get('Apstatus' if kind=='Ap' else 'status')
        if kind!='Fobs' and status!=['def']*len(t):
            raise ValueError('Missing definitive flags')
        arrays[kind]={name if kind=='ap' else name[:10]:value for name,value in zip(t,v)
                      if value is not None and (value>0 if kind=='Fobs' else value>=0)}
    normalized=RAW/'candidate_gfz_normalized.json'
    core.dump(normalized,dict(solar_observed_sfu=arrays['Fobs'],ap_3hour=arrays['ap'],Ap_daily=arrays['Ap']))
    records=list(tle_rows(RAW/'tle_candidate.json'))
    drivers=core.FrozenGfzDrivers(normalized)
    screened=[]
    chosen=[]
    start=date(2026,7,7)
    for i in range((date(2026,8,10)-start).days+1):
        d=start+timedelta(days=i)
        if chosen and (d-date.fromisoformat(chosen[-1]['date'])).days<14:
            continue
        day=d.strftime('%Y%m%d');yday=(d-timedelta(days=1)).strftime('%Y%m%d')
        t=Time(f'{d}T06:00:02')
        sp=f'SW_OPER_SP3ACOM_2__{yday}T235942_{day}T235942_0203.ZIP'
        dn=f'SW_OPER_DNSAPOD_2__{day}T000000_{day}T235930_0301.ZIP'
        rows=metadata(records,t)
        reason=[]
        if sp not in products[0] or dn not in products[1]:
            reason.append('Missing SP3COM 0203 or DNSAPOD 0301 catalogue record')
        if not rows:
            reason.append('No TLE in fixed three-day lookback')
        try:
            driver=drivers.at(t)
            eop=v112.check_eop(t+TimeDelta([-1,0,21600,21601],format='sec'),table)
        except ValueError as err:
            reason.append(str(err))
        if reason:
            screened.append(dict(date=str(d),status='EXCLUDED',reasons=reason))
            continue
        chosen.append(dict(date=str(d),t0=t.isot,end=(t+TimeDelta(21600,format='sec')).isot,
            evaluation_phase='SP3 10-second native phase inferred from record convention; exact grid pending P/V-independent validation',
            calibration_start=(t-TimeDelta(10800,format='sec')).isot,TLE=rows[0],
            TLE_pre_origin_archive_candidate=next((x for x in rows if x['archive_precedes_origin']),None),
            SP3COM=products[0][sp],DNSAPOD=products[1][dn],f107_previous_day=driver.f107_previous_day,
            f107a_centered81=driver.f107a_centered81,ap=driver.ap,eop=eop,high_quality_navigation='not admitted',
            admission='PREREGISTERED_METADATA_ONLY'))
        if len(chosen)==2:
            break
    core.dump(EX/'candidate_windows.json',dict(selected=chosen,excluded=screened,
        asset_sha256={str(p.relative_to(ROOT)):core.sha(p) for p in
          (history,dns_path,normalized,RAW/'tle_candidate.json',*paths.values())},
        preregistered_protocol_sha256=core.sha(EX/'candidate_screen_protocol.json'),
        propagation_count=0,used_future_PV_or_density_labels=False))


if __name__=='__main__':
    main()
