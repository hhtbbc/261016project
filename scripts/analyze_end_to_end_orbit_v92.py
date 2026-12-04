"""Verify V92 independently and compare the two fixed historical dates."""
import hashlib
import math
from statistics import fmean, median

import numpy as np
from astropy.time import Time, TimeDelta

import analyze_end_to_end_orbit_v91 as prior
import run_end_to_end_orbit_v92 as run

ROOT, RES, EX = run.ROOT, run.RES, run.EX
OLD_RES = ROOT/'results/end_to_end_orbit_prediction_v91'
OLD_EX = run.OLD
csv, load, table, dump = prior.csv, prior.load, prior.table, prior.dump
sha = prior.sha
NAMES = {'A':'SGP4', 'B':'NRLMSIS 2.1', 'C':'TIE-GCM', 'D':'TIE-GCM＋历史校正',
         'E':'FourCastDEN Direct', 'F':'Direct＋历史校正'}


def rms(items):
    return math.sqrt(fmean(x*x for x in items))


def check_numeric(expected, row):
    for name, value in expected.items():
        np.testing.assert_allclose(float(row[name]), value, rtol=1e-12, atol=1e-24,
                                   err_msg=f'{name} independent check')


def verify(density, arc_rows):
    for row in csv(EX/'source_asset_manifest.csv'):
        path = (ROOT/row['path']).resolve()
        path.relative_to(ROOT)
        assert sha(path) == row['sha256']
    assert sha(EX/'source_asset_manifest.csv') == load(EX/'experiment_config.json')['source_asset_manifest_SHA256']
    driver = load(run.DRIVER)
    assert driver['status']=='HINDCAST' and driver['source_quality']['ap']==driver['source_quality']['Ap']=='def'
    for row in driver['sources']:
        assert sha(ROOT/row['path']) == row['sha256']
    # V91's public published files are protected separately from the V92 manifest.
    v91_count = 0
    for line in (OLD_EX/'artifact_sha256.txt').read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        path = ROOT/name.strip()
        if path.is_file():
            assert sha(path) == digest
            v91_count += 1

    receipt = load(EX/'frozen_calibration_parameters.json')
    assert sha(EX/'frozen_calibration_parameters.json') == load(EX/'calibration_freeze_identity.json')['sha256']
    assert sha(RES/'observation_calibration_history.csv') == receipt['calibration_csv_SHA256']
    assert receipt['future_density_reads_at_freeze'] == 0 and receipt['lambda_fixed'] == .5
    history = csv(RES/'observation_calibration_history.csv')
    ledger = csv(EX/'data_access_ledger.csv')
    assert [(r['date'], r['stage'], int(r['first_record']), int(r['last_record'])) for r in ledger] == [
        (run.DAY,'history',120,839), (run.DAY,'evaluation',840,1559)]
    assert ledger[0]['last_UTC'] < run.START < ledger[1]['first_UTC']
    import cdflib

    with cdflib.CDF(run.CDF) as cdf:
        times = cdflib.cdfepoch.to_datetime(cdf.varget('time'))
        # Audit the published slices only. Excluded and protected records are never loaded.
        np.testing.assert_array_equal(
            [np.datetime64(r['UTC'],'ns') for r in density], times[840:1560])
        past_density = cdf.varget('density',startrec=120,endrec=839)
        future_density = cdf.varget('density',startrec=840,endrec=1559)
        past_flags = cdf.varget('validity_flag',startrec=120,endrec=839)
        future_flags = cdf.varget('validity_flag',startrec=840,endrec=1559)
        flags = np.r_[past_flags,future_flags]
    fit_error = {}
    for method, fit in receipt['coefficients'].items():
        block = [r for r in history if r['method']==method]
        assert [int(r['id']) for r in block] == list(range(120,840))
        np.testing.assert_array_equal([np.datetime64(r['UTC'],'ns') for r in block], times[120:840])
        np.testing.assert_array_equal([float(r['observed_kg_m3']) for r in block],past_density)
        np.testing.assert_array_equal([int(r['quality_flag']) for r in block],past_flags)
        selected = [r for r in block if int(r['quality_flag'])==0
                    and 0<float(r['observed_kg_m3'])<1e30
                    and math.isfinite(float(r['background_kg_m3'])) and float(r['background_kg_m3'])>0]
        assert [int(r['id']) for r in selected] == fit['selected_record_ids']
        assert len(selected) == fit['N']
        multiplier = math.exp(.5*median(math.log(float(r['observed_kg_m3']))-
                                        math.log(float(r['background_kg_m3'])) for r in selected))
        fit_error[method] = abs(multiplier-fit['applied_multiplier'])
        assert fit_error[method] < 1e-14

    dm = csv(RES/'density_comparison_metrics.csv')
    methods = sorted({row['method'] for row in dm})
    actual = np.array([float(r['observed_kg_m3']) for r in density])
    np.testing.assert_array_equal(actual,future_density)
    eligible = (future_flags==0) & np.isfinite(actual) & (actual>0) & (actual<1e30)
    predictions = {name:np.array([float(r[name+'_kg_m3']) for r in density]) for name in methods}
    for name, fit in receipt['coefficients'].items():
        np.testing.assert_array_equal(predictions[name],predictions[fit['source']]*fit['applied_multiplier'])
    own = {name:eligible & np.isfinite(x) & (x>0) for name,x in predictions.items()}
    common = np.logical_and.reduce(list(own.values()))
    np.testing.assert_array_equal([r['common']=='True' for r in density], common)
    np.testing.assert_array_equal([r['quality_valid']=='True' for r in density], eligible)
    windows = {'prefix_1h':(0,120),'prefix_3h':(0,360),'prefix_6h':(0,720),
               'segment_0_1h':(0,120),'segment_1_3h':(120,360),'segment_3_6h':(360,720)}
    for row in dm:
        lo,hi = windows[row['window']]
        mask = (common if row['mask']=='common' else own[row['method']])[lo:hi]
        x,y = predictions[row['method']][lo:hi][mask],actual[lo:hi][mask]
        n,total = len(x),int(eligible[lo:hi].sum())
        assert n==int(row['n']) and total==int(row['eligible']) and total-n==int(row['invalid'])
        if total:
            check_numeric({'coverage':n/total},row)
        if n:
            e,relative = x-y,(x-y)/y
            check_numeric(dict(MAE=fmean(abs(e)),RMSE=rms(e),relative_RMS=rms(relative),
                               relative_P95=np.quantile(abs(relative),.95),bias=fmean(e),
                               log_RMS=rms(math.log(a/b) for a,b in zip(x,y)),max_abs=max(abs(e))),row)

    run.v91.configure_time_data()
    orbit = run.v91.load_sp3_reference([run.SP3])
    initial = load(EX/'common_initial_state_receipt.json')
    epoch = Time(initial['UTC'],scale='utc')
    ref = orbit.take_exact(epoch + TimeDelta(run.OUT,format='sec'))
    rp,rv = run.v91.transform_state(ref.positions_m,ref.velocities_m_s,ref.times,'ITRS','GCRS')
    radial,normal = rp/np.linalg.norm(rp,axis=1)[:,None],np.cross(rp,rv)
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    directions = (radial,np.cross(normal,radial),normal)
    tolerance = 2e-9
    checks = {}
    orbit_metrics = {r['method']:r for r in csv(RES/'orbit_error_metrics.csv')}
    horizon_metrics = prior.group(csv(RES/'orbit_error_by_horizon.csv'),'method')
    rac_metrics = prior.group(csv(RES/'rac_error_metrics.csv'),'method')
    for name, rows in arc_rows.items():
        if name=='A':
            continue  # SGP4 does not share the SP3 initial state.
        with np.load(run.RAW/f'{name}_trajectory_local.npz',allow_pickle=False) as track:
            state = track['states']
            np.testing.assert_array_equal(track['seconds'],run.OUT)
        assert hashlib.sha256(state[0].astype('<f8').tobytes()).hexdigest() == initial['initial_vector_SHA256']
        np.testing.assert_allclose(state[0],np.r_[rp[0],rv[0]],rtol=0,atol=tolerance)
        np.testing.assert_array_equal([int(r['seconds']) for r in rows],run.OUT)
        position = np.linalg.norm(state[:,:3]-rp,axis=1)
        velocity = np.linalg.norm(state[:,3:]-rv,axis=1)
        projections = [np.einsum('ij,ij->i',state[:,:3]-rp,unit) for unit in directions]
        differences = {}
        for k, values in zip(('position_m','velocity_m_s','R_m','A_m','C_m'),(position,velocity,*projections)):
            saved = np.array([float(r[k]) for r in rows])
            np.testing.assert_allclose(values,saved,rtol=1e-12,atol=tolerance)
            differences[k] = float(np.max(abs(values-saved)))
        check_numeric(dict(samples=len(position),RMS_m=rms(position),MAE_norm_m=fmean(position),
                           max_m=max(position),terminal_m=position[-1],velocity_RMS_m_s=rms(velocity)),
                      orbit_metrics[name])
        for row in horizon_metrics[name]:
            index = int(row['hours'])*60
            check_numeric(dict(position_m=position[index],velocity_m_s=velocity[index]),row)
        for row, values in zip(rac_metrics[name],projections):
            check_numeric(dict(RMS_m=rms(values),bias_m=fmean(values),terminal_m=values[-1],
                               max_abs_m=max(abs(values))),row)
        checks[name] = differences
    local_artifacts = [
        RES/'observation_calibration_history.csv', RES/'density_timeseries.csv',
        RES/'orbit_residual_timeseries.csv', *(run.RAW/f'{key}_trajectory_local.npz' for key in checks),
    ]
    return dict(status='PASS',protected_v91_files_verified=v91_count,assets_verified=True,
                local_artifact_SHA256={str(path.relative_to(ROOT)):sha(path) for path in local_artifacts},
                gfz_upstream_hashes_verified=len(driver['sources']),
                freeze_multiplier_abs_difference=fit_error,observation_slices_raw_verified=True,
                density_summary_rows_verified=len(dm),orbit_pointwise_abs_max_difference=checks,
                histogram_flags={str(int(f)):int(np.count_nonzero(flags==f)) for f in np.unique(flags)},
                initial_state_sha_each_controlled_method=True,history_future_record_disjoint=True,
                protected_date_arrays_read=0)


def comparative_tables():
    rows, effects, association = [], [], []
    for day, root in (('2023-01-04',OLD_RES),(run.DAY,RES)):
        dens = {r['method']:r for r in csv(root/'density_comparison_metrics.csv')
                if r['window']=='prefix_6h' and r['mask']=='common'}
        orb = {r['method']:r for r in csv(root/'orbit_error_metrics.csv')}
        hor = prior.group(csv(root/'orbit_error_by_horizon.csv'),'method')
        rac = {r['method']:r for r in csv(root/'rac_error_metrics.csv') if r['component']=='A'}
        cost = {r['method']:r for r in csv(root/'propagation_resource_usage.csv')}
        matched = sorted((dens.keys() & orb.keys()) - {'A'})
        dr = {k:1+sum(float(dens[j]['RMSE'])<float(dens[k]['RMSE']) for j in matched) for k in matched}
        rr = {k:1+sum(float(orb[j]['RMS_m'])<float(orb[k]['RMS_m']) for j in matched) for k in matched}
        if len(matched)>=2:
            association.append(dict(date=day,methods=len(matched),scope='descriptive; methods share inputs',
                pearson_RMSE_vs_orbit=float(np.corrcoef([float(dens[k]['RMSE']) for k in matched],
                                                       [float(orb[k]['RMS_m']) for k in matched])[0,1]),
                spearman_RMSE_vs_orbit=float(np.corrcoef([dr[k] for k in matched],[rr[k] for k in matched])[0,1])))
        failures = load((OLD_EX if root==OLD_RES else EX)/'method_failure_log.json')
        for key,label in NAMES.items():
            horizon = {int(r['hours']):r['position_m'] for r in hor.get(key,[])}
            d,o = dens.get(key,{}),orb.get(key,{})
            rows.append(dict(date=day,method=key,name=label,status='COMPLETE' if o else
                             failures.get(key,{}).get('status','FAILED_OR_NOT_AVAILABLE'),
                density_RMSE_kg_m3=d.get('RMSE'),density_relative_RMS=d.get('relative_RMS'),
                density_log_RMS=d.get('log_RMS'),density_n=d.get('n'),density_rank=dr.get(key),
                h1_m=horizon.get(1),h3_m=horizon.get(3),h6_m=horizon.get(6),orbit_RMS_m=o.get('RMS_m'),
                orbit_rank=rr.get(key),along_track_RMS_m=rac.get(key,{}).get('RMS_m'),wall_s=cost.get(key,{}).get('wall_s')))
        for raw,corrected in (('C','D'),('E','F')):
            if not {raw,corrected} <= set(matched):
                continue
            for name, source, field in (
                ('density_RMSE',dens,'RMSE'),('density_relative_RMS',dens,'relative_RMS'),
                ('density_log_RMS',dens,'log_RMS'),('orbit_RMS',orb,'RMS_m'),
                ('terminal_residual',orb,'terminal_m'),('along_track_RMS',rac,'RMS_m'),
                ('mean_sampled_drag',cost,'sampled_drag_mean_m_s2'),('integration_wall',cost,'wall_s'),
            ):
                a,b = (float(source[k][field]) for k in (raw,corrected))
                effects.append(dict(date=day,pair=f'{raw}->{corrected}',metric=name,raw=a,
                                    corrected=b,change=b-a,improvement_percent=100*(a-b)/a if a else None))
    table(RES/'cross_date_comparison.csv',rows)
    table(EX/'method_matrix.csv',[r for r in rows if r['date']==run.DAY])
    if effects:
        table(RES/'paired_calibration_effects.csv',effects)
    if association:
        table(RES/'cross_date_rank_association.csv',association)
    return rows


def figures(density, arcs, matrix):
    import matplotlib as mpl
    import matplotlib.pyplot as plt

    # Keep Chinese labels as Unicode SVG text so the viewer can select an installed CJK font.
    mpl.rcParams.update({'svg.fonttype':'none','font.family':'sans-serif',
                         'font.sans-serif':['Noto Sans CJK SC','Microsoft YaHei','PingFang SC','DejaVu Sans']})
    folder = RES/'figures'
    folder.mkdir(exist_ok=False)
    subtitle = '2023-03-24 06:59:52–12:59:52 UTC | PROVISIONAL / HINDCAST | Map A | CdA/m = 0.0055 m²/kg'

    def chart(name, title, xlabel, ylabel, draw):
        fig,ax = plt.subplots(figsize=(9.5,4.8))
        draw(ax)
        ax.set(xlabel=xlabel,ylabel=ylabel,title=title)
        ax.grid(alpha=.22)
        handles,labels=ax.get_legend_handles_labels()
        if handles:
            ax.legend(handles,labels,loc='best',ncol=2,fontsize=8)
        fig.subplots_adjust(left=.15,right=.96,top=.87,bottom=.20)
        fig.text(.5,.045,subtitle,ha='center',fontsize=8)
        # matplotlib measures mixed-script labels using fallback glyph metrics on headless hosts.
        import warnings
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore',message=r'Glyph .* missing from font')
            path = folder/(name+'.svg')
            fig.savefig(path)
        path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines())+'\n')
        plt.close(fig)

    y = np.array([float(r['observed_kg_m3']) for r in density])
    hours = [float(r['hours']) for r in density]
    selected = [r for r in matrix if r['date']==run.DAY and r['density_RMSE_kg_m3'] is not None]
    def series(ax):
        ax.plot(hours,y,label='Swarm-A DNSAPOD',c='black',lw=.85)
        for row in selected:
            k=row['method']
            ax.plot(hours,[float(r[k+'_kg_m3']) for r in density],label=NAMES[k],c=prior.COLORS[k],lw=.85)
        ax.set_yscale('log')

    chart('01_density','沿轨观测密度与各组查询密度','距起点时间（小时）','密度（kg/m³）',series)

    def tracks(ax, field):
        for k,rows in arcs.items():
            ax.plot([int(r['seconds'])/3600 for r in rows],[float(r[field]) for r in rows],
                    label=NAMES[k],c=prior.COLORS[k],lw=1.)

    for label, field in [('三维位置','position_m'),('径向','R_m'),('沿轨','A_m'),('法向','C_m')]:
        chart('02_'+field,label+'轨道残差','传播时间（小时）','相对 SP3 残差（m）',
              lambda ax: tracks(ax,field))

    def cross_date(ax):
        for i,day in enumerate(('2023-01-04',run.DAY)):
            data = {r['method']:r['orbit_RMS_m'] for r in matrix if r['date']==day}
            xs = [j+(i-.5)*.3 for j in range(5) if data.get('BCDEF'[j]) is not None]
            ys = [data[k] for k in 'BCDEF' if data.get(k) is not None]
            ax.bar(xs,ys,width=.3,label=day)
        ax.set_xticks(range(5),list('BCDEF'))

    chart('03_cross_date','两日期六小时轨道 RMS','方法编号','轨道 RMS（m）',cross_date)
    completed = [r for r in matrix if r['date']==run.DAY and r['wall_s'] is not None]
    def horizon(ax):
        for row in completed:
            ax.plot([1,3,6],[row[f'h{h}_m'] for h in (1,3,6)],marker='o',
                    label=NAMES[row['method']],c=prior.COLORS[row['method']])
        ax.set_xticks([1,3,6])
    chart('04_horizons','共同预报时效的三维位置残差','传播时间（小时）','相对 SP3 残差（m）',horizon)
    chart('05_cost','六小时传播的实际积分耗时','方法编号','墙钟时间（s）',
          lambda ax:ax.bar([r['method'] for r in completed],[r['wall_s'] for r in completed]))


def main():
    density = csv(RES/'density_timeseries.csv')
    arcs = prior.group(csv(RES/'orbit_residual_timeseries.csv'),'method')
    dump(EX/'independent_verification.json',verify(density, arcs))
    matrix = comparative_tables()
    figures(density, arcs, matrix)
    print('V92 independent numerical and provenance verification passed')


if __name__=='__main__':
    main()
