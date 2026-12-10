"""Bind January inputs to the unchanged V102 spatial and propagation kernels."""
import argparse
import cProfile
import time

import numpy as np

import run_swarm_ai_density_orbit_v103 as experiment

prior=experiment.prior
CACHE_BYTES=83488156


def prepare_direct(fields):
    run=fields.run
    start=time.perf_counter()
    grid,axes=fields.native_grid()
    runtime_path=fields.FOLDER/f'{run.DAY}_Direct_runtime.json'
    runtime=prior.read_json(runtime_path)
    runtime_facts=(runtime['result_sha256'],runtime['result_bytes'],runtime['formal_forwards'])
    if (runtime_facts!=(fields.DIRECT_SHA,CACHE_BYTES,12) or fields.DIRECT.stat().st_size!=CACHE_BYTES
            or not prior.read_json(fields.FOLDER/f'{run.DAY}_Direct_prefix_gate.json')['first_six_states_inputs_scalars_raw_exact']):
        raise ValueError('Direct cache receipt mismatch')
    protected=prior.read_json(fields.FOLDER/'protected.json')
    aux,blocks=[],[]
    for hour,utc in enumerate(fields.EPOCHS,1):
        path=fields.day_file(hour)
        relative=str(path.resolve().relative_to(run.ROOT))
        sha=protected[relative] if hour<8 else prior.read_json(fields.FOLDER/f'{path.stem}_download.json')['sha256']
        run.v98.v96.verify(path,sha)
        data=fields.read_fields(path,('TLBC','f107d','f107a','Kp'))
        blocks.append(data['TLBC'])
        aux.append(dict(utc=utc,source=relative,sha256=sha,
                        scalars={key:data[key].item() for key in ('f107d','f107a','Kp')}))
    profile=cProfile.Profile()
    tick=time.perf_counter()
    model=profile.runcall(fields.FourCastDENDensity.from_saved,fields.DIRECT,expected_sha256=fields.DIRECT_SHA,
        model='Direct',epochs=fields.EPOCHS,lat=grid[0],lon=grid[1],ilev=grid[2],tlbc=np.stack(blocks))
    loader=time.perf_counter()-tick
    durations={name:sum(s.totaltime for s in profile.getstats()
                        if getattr(s.code,'co_name',None)==name
                        and (name!='__getitem__' or 'npyio' in s.code.co_filename))
               for name in ('decode_physical','reconstruct_native_zg','__getitem__')}
    prepared=fields.seal_field('D',model,grid)
    gate=fields.preflight(model,'D')
    prior.dump(run.EX/'D_field.json',dict(prepared_sha256=prepared,prediction_sha256=fields.DIRECT_SHA,
        source=str(fields.DIRECT.relative_to(run.ROOT)),runtime_sha=prior.sha(runtime_path),
        grid_sha256=axes,preparation_wall_s=time.perf_counter()-start,from_saved_wall_s=loader,
        profiled_subcall_seconds=durations,reconstruction=model.reconstruction_summary,gate=gate))
    prior.dump(run.EX/'input_availability.json',dict(status=['CONDITIONAL_HINDCAST',
        'RETROSPECTIVE_AUXILIARY_INPUTS','AVAILABILITY_UNVERIFIED'],
        future_physical_truth_used=False,future_auxiliary_and_scalars_used=True,
        physical_prediction_hours=fields.EPOCHS,seed=fields.EPOCHS[0],hourly_author_TLBC_and_scalar_inputs=aux,
        other_historical_network_inputs=['target-hour author ULBC/VLBC','deterministic solar geometry','year-indexed geomagnetic grid'],
        DNSAPOD='historic DNSAPOD 0301; origin publication unverified',
        NRLMSISE00='retrospective GFZ fixed at t0; centered F107A, daily Ap and unclosed current Ap bucket',
        A='TLE_AVAILABILITY_UNVERIFIED',new_forward_count=0,
        historical_GPU=dict(model_load_s=runtime['model_load_s'],preprocessing_s=runtime['read_preprocess_s'],
            forwards=12,forward_sum_s=sum(runtime['GPU_forward_ms'])/1000,
            inference_peak_allocated_bytes=runtime['peak_allocated_bytes'],
            load_peak_allocated_bytes=runtime['loading_peak_allocated_bytes'],
            inference_peak_reserved_bytes=runtime['peak_reserved_bytes']),
        cost_status='END_TO_END_SPEEDUP_NOT_YET_MEASURED'))
    old=run.ROOT/'experiments/swarm_ai_density_orbit_v102/D_numerical_check.json'
    prior.dump(run.EX/'D_numerical_check.json',dict(passed=prior.read_json(old)['passed'],
        status='REUSED_V102_NUMERICAL_KERNEL_CHECK',receipt_sha256=prior.sha(old),new_short_arc=False))
    freeze_correction(fields,model)


def freeze_correction(fields,model):
    run=fields.run
    tick=time.perf_counter()
    data,reads=fields.history()
    ids,ts,values=data
    quality,queries=fields.v91.rows_and_queries(data)
    bridge=fields.v91.native_bridge(model,'Direct_history')
    predicted=np.array([fields.v91.observed_density(q,bridge) if good else np.nan
                        for q,good in zip(queries,quality)])
    observed=values['density']
    mask=fields.paired_valid_mask(quality,predicted,observed)
    if mask.sum()<fields.v91.MIN_SAMPLES:
        raise ValueError('Insufficient history for E')
    b=float(np.median(np.log(observed[mask])-np.log(predicted[mask])))
    correction=fields.LogMedianCorrection(.5*b,int(mask.sum()),cutoff_UTC=run.T0+'Z')
    old_path=experiment.V91/'frozen_calibration_parameters.json'
    old=prior.read_json(old_path)['coefficients']['F']
    np.testing.assert_array_equal(ids[mask],old['selected_record_ids'])
    np.testing.assert_allclose(correction.multiplier,old['applied_multiplier'],rtol=1e-13,atol=0)
    path=run.RES/'calibration_history.csv'
    prior.table(path,[dict(record=int(i),utc=str(t),valid=bool(m),observed_kg_m3=y,AI_kg_m3=p)
                      for i,t,m,y,p in zip(ids,ts,mask,observed,predicted)])
    prior.dump(run.EX/'calibration_freeze_receipt.json',dict(cutoff=run.T0,lambda_fixed=.5,
         b=b,scale=correction.multiplier,n=int(mask.sum()),past_byte_ranges=reads,
         calibration_history_sha256=prior.sha(path),historical_cdf_sha_expected=experiment.EXPECTED[run.CDF],
         first=str(ts[mask][0]),last=str(ts[mask][-1]),v91_freeze_sha=prior.sha(old_path),
         future_label_reads=0,calibration_wall_s=time.perf_counter()-tick))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('field',choices=('C','D'))
    stage=parser.parse_args().field
    fields=experiment.bind()
    prior.configure_time_data()
    if stage=='C':
        fields.author()
    else:
        prepare_direct(fields)
