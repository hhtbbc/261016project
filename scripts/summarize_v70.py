"""Summarize only durable V70 receipts and computed scores."""
import csv
import json
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[1]/'experiments'
AI=ROOT/'thermosphere_trend_residual_v70'
SEEDS=(42,43,44)
TREND='LT-AlignedDampedTrend'

TRACE=ROOT/'thermosphere_val4_zpot_mag_trace_v70'
FEATURE=ROOT/'thermosphere_historical_geomagnetic_features_v70'


def load(path):
    return json.loads(path.read_text()) if path.is_file() else None


def rows(path):
    if path.is_file():
        with path.open() as stream:
            return list(csv.DictReader(stream))
    return []


def summarize():
    trains=load(AI/'training_receipts.json')
    debug=load(TRACE/'debug_run_receipt.json')
    evidence=load(TRACE/'first_nonfinite_evidence.json')
    claim=load(TRACE/'debug_execution_claim.json')
    runs={tag:load(AI/f'{tag}_run_receipt.json') for tag in ('VAL7','VAL8')}
    errors={tag:load(AI/f'{tag}_preflight_failure.json') or
                  load(AI/'run_receipts'/f'{tag}_failure.json') for tag in runs}
    trained=[r for r in trains.values() if r.get('updates')==200]
    results=load(AI/'independent_validation_verification.json')
    decision=load(AI/'scientific_decision.json')
    csv_rows=rows(AI/'global_metrics.csv') if results else []
    comparison=[]
    for name in sorted({r['group'] for r in csv_rows}):
        for h in ('1','3','6'):
            lookup={r['method']:float(r['log_rmse']) for r in csv_rows if r['group']==name
                    and r['lead']==h and r['mask']=='common'}
            a=[lookup[f'ALIGNED_{s}'] for s in SEEDS]
            b=[lookup[f'TREND_{s}'] for s in SEEDS]
            physical=lookup[TREND]
            best=min(lookup,key=lookup.get)
            comparison.append(dict(event=name,lead_hours=int(h),best=best,best_log_RMSE=lookup[best],
                trend_background=physical,trend_CNN=b,aligned_CNN=a,
                mean_change_percent=100*(mean(b)/physical-1),
                seed_change_percent=[100*(value/physical-1) for value in b],
                mean_change_vs_aligned_percent=100*(mean(b)/mean(a)-1)))
    return dict(training_completed=len(trained),training_updates=sum(r['updates'] for r in trained),
        training_wall_s=sum(r['wall_s'] for r in trains.values()),
        training_cpu_s=sum(r['cpu_s'] for r in trains.values()),training_peak_RSS=max(r['peak_RSS'] for r in trains.values()),
        debug_launch=claim['run_id'] if claim else None,debug_receipt=debug,debug_evidence=evidence,
        production_runs=runs,production_failures=errors,evaluation=results,scientific_decision=decision,
        comparison=comparison,feature_availability=load(FEATURE/'availability_receipt.json'))


if __name__=='__main__':
    print(json.dumps(summarize(),indent=2,allow_nan=False))
