"""Use only V76 hourly ZG to integrate over the native interval [28, 29]."""
from pathlib import Path
import re

from netCDF4 import Dataset
import numpy as np


def evaluate(root, source, output, outputs, adjacent, meta, sha, save, write, require):
    work = source/'data_local/repro'
    files = sorted(work.glob('secondary_*.nc'))
    expected = list(range(60,20541,60))
    require(len(files)==15, 'V76 hourly history membership')
    samples, hashes = {}, {}
    for path in files:
        require(path.resolve()==path and path.is_relative_to(root), 'Project history path')
        hashes[str(path.relative_to(root))] = sha(path)
        with Dataset(path) as ds:
            ds.set_auto_mask(False)
            t,v = ds['time'],ds['ZG']
            require(t.units=='minutes since 2025-10-29 0:0:0' and ds.delhist_mins==60
                    and v.dimensions==('time','ilev','lat','lon') and v.units=='cm'
                    and re.fullmatch(r'secondary_\d{3}\.nc',path.name)
                    and ds.output_file==path.name, 'Hourly source time and unit identity')
            require((ds['lat'][30],ds['lon'][31])==(62.5,-25.)
                    and np.array_equal(ds['ilev'][27:29],[6.5,7.]), 'Source coordinate mapping')
            z = v[:,27:29,30,31]
            require(np.isfinite(z).all() and (z>0).all() and (z<1e36).all()
                    and np.all(z[:,1]>z[:,0]), 'Finite, increasing ZG')
            for i,(when,pair) in enumerate(zip(t[:],z,strict=True)):
                step = int(when)
                require(when==step and step not in samples, 'No duplicated geometry sample')
                samples[step] = (float(pair[0]),float(pair[1]),path.name,i+1)
    require(list(samples)==expected,'Every observed hour in common support')
    sel = np.array(expected)-1
    thickness = np.array([samples[s][1]-samples[s][0] for s in expected])
    hourly = {scheme:.5*(values[sel]+adjacent[sel])*thickness[:,None]
              for scheme,values in outputs.items()}
    ions = ('qnp','qo2p','qn2p')
    rows = []
    for i,step in enumerate(expected):
        z28,z29,volume,record = samples[step]
        for j,ion in enumerate(ions):
            rows.append(dict(step=step, UTC=meta(step)[0],species=ion,
                volume=volume,record_one_based=record,ZG28_cm=z28,ZG29_cm=z29,dz_cm=thickness[i],
                **{f'Q_{m}_cm2_s':v[i,j] for m,v in hourly.items()}))
    write('hourly_native_interval_column.csv',rows)
    accum = {m:np.trapz(values, dx=3600,axis=0) for m,values in hourly.items()}
    stats = []
    for m,v in hourly.items():
        for j,ion in enumerate(ions):
            a = hourly['A'][:,j]
            rel = accum[m][j]/accum['A'][j]-1 if accum['A'][j]>0 else None
            i = int(np.argmax(v[:,j]))
            stats.append(dict(scheme=m,species=ion,paired_hourly_samples=len(expected),
                mean_cm2_s=float(v[:,j].mean()),p95_cm2_s=float(np.quantile(v[:,j],.95)),
                mean_delta_from_A_cm2_s=float((v[:,j]-a).mean()),
                mean_delta_relative_to_mean_A=float((v[:,j]-a).mean()/a.mean()) if a.mean()>0 else None,
                peak_cm2_s=float(v[i,j]),peak_UTC=meta(expected[i])[0],
                accumulated_hourly_trapezoid_cm2=float(accum[m][j]),
                accumulated_delta_from_A_cm2=float(accum[m][j]-accum['A'][j]),
                accumulated_ratio_change_from_A=rel))
    write('hourly_native_interval_column_metrics.csv',stats)
    save('column_integral_status.json',dict(
        minute_full_window='NOT_COMPUTABLE_MISSING_PAIRED_MINUTE_GEOMETRY',
        hourly_interval='COMPUTED_NATIVE_ZG_ON_28_TO_29_ONLY',
        first_step=expected[0],last_step=expected[-1],sample_count=len(expected),
        missing_minute_geometries=20541-len(expected),pair_spacing_seconds=3600,
        theta='0.5*(q28+q29)*(ZG29-ZG28); geometric interval only, no extrapolation',
        accumulated='hourly time trapezoid between first and last observed geometry; no imputation',
        lon_deg=-25.,lat_deg=62.5,vertical_indices=[28,29],pressure_coordinates=[6.5,7.],
        coordinate_sources=['esmf.F:594','cons.F:548–555','addiag.F:276–280'],
        thickness_cm_range=[float(thickness.min()),float(thickness.max())],
        production_rate_unit='cm^-3 s^-1',column_rate_unit='cm^-2 s^-1',accumulated_unit='cm^-2',
        index_sum='q28+q29 remains cm^-3 s^-1; not a physical column.',
        V76_history_SHA256_observed_v77=hashes,DEN_reads=0))
    import matplotlib.pyplot as plt
    fig,axes = plt.subplots(3,1,figsize=(10,8),layout='constrained')
    for j,(ax,label) in enumerate(zip(axes,(r'$N^+$',r'$O_2^+$',r'$N_2^+$'))):
        for m,v in hourly.items():
            ax.plot(np.array(expected)/1440,v[:,j],marker='.',markersize=2,lw=.7,label=m)
        ax.set_title(label,loc='left')
        ax.set_ylabel(r'$\mathrm{cm}^{-2}\,\mathrm{s}^{-1}$')
        ax.set_xlabel('距冷启动的模型时间（天）')
        ax.legend(ncols=4)
    fig.suptitle('原生 ZG 界面 28–29 的部分柱生产率（342 个整点）')
    fig.savefig(output/'figures/hourly_native_interval_column.png',dpi=160)
    plt.close(fig)
