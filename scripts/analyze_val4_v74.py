"""Read V74 rank logs and independently check arithmetic at the sampled column."""
import csv
from datetime import datetime, timedelta, timezone
import math
import re
import sys

from trace_val4_v74 import OUT, LOCAL, ELF, SRC, load, save, sha, require, inputs

FIELDS = {
    'INPUT': 'tn ti te barm barm_next o1 o2 n2 op o2p nop bgauss qe_fac colfac p0 expz boltz avo omega_e_inv omega_op_inv',
    'PRE_COLLISION': 'tnti rnu_o2p_o2 rnu_op_o xnmbar o1_cm3 o2_cm3 n2_cm3 omega_o2p_inv omega_nop_inv',
    'SIG_INPUT': 'rnu_op rnu_o2p rnu_nop rnu_ne op o2p nop ne qe_fac electron_factor sqrt_te',
    'PEDERSEN': 'sigma_ped',
    'MIDPOINT_INPUT': 'sigma_ped bgauss avo xnmbar b_tesla_squared denominator numerator',
    'MIDPOINT': 'lamda1tmp',
    'PRODUCT': 'midpoint_27 midpoint_28 product',
    'SQRT_OUTPUT': 'lamda1_interface_28',
}
LINES = dict(INPUT=191, PRE_COLLISION=251, SIG_INPUT=310, PEDERSEN=310,
             MIDPOINT_INPUT=343, MIDPOINT=343, PRODUCT=358, SQRT_OUTPUT=358)
UNITS = {
    'tn': 'K', 'ti': 'K', 'te': 'K', 'tnti': 'K', 'sqrt_te': 'sqrt(K)',
    'barm': 'g/mol', 'barm_next': 'g/mol', 'bgauss': 'G',
    'qe_fac': 'C/T * 1e6', 'p0': 'dyn/cm2', 'boltz': 'erg/K', 'avo': '1/mol',
    'xnmbar': '(g/mol)/cm3', 'b_tesla_squared': 'T2',
    'denominator': '(kg/mol)/m3', 'numerator': '(S/m)*T2/mol',
    'sigma_ped': 'S/m', 'lamda1tmp': '1/s', 'midpoint_27': '1/s',
    'midpoint_28': '1/s', 'product': '1/s2', 'lamda1_interface_28': '1/s',
    'rnu_op_o': 'cm3/s', 'rnu_o2p_o2': 'cm3/s',
    **{name: '1/cm3' for name in 'op o2p nop ne o1_cm3 o2_cm3 n2_cm3'.split()},
    **{name: 's' for name in 'omega_e_inv omega_op_inv omega_o2p_inv omega_nop_inv'.split()},
}


def decode(path):
    records, stops = [], []
    for line in path.read_text(errors='replace').splitlines():
        match = re.search(r'\bV74 (\w+)\s+(.*)', line)
        if not match:
            continue
        stage, payload = match.groups()
        parts = payload.split()
        if stage == 'STOP':
            stops.append(dict(reason=parts[0], step=int(parts[1]), rank=int(parts[2]),
                              i=int(parts[3]), j=int(parts[4]), k=int(parts[5])))
            continue
        step, rank, i, j, k, itp, itc, year, day = map(int, parts[:9])
        require(rank == 2 and (i, j) == (34, 31) and k in (27, 28), 'Trace scope')
        utc = datetime(year, 1, 1, tzinfo=timezone.utc) + timedelta(days=day-1, seconds=float(parts[9]))
        keys = FIELDS[stage].split()
        values = [float(x) for x in parts[10:]]
        require(len(values) == (len(keys) if stage in ('PRODUCT', 'SQRT_OUTPUT') else 20),
                f'Actual log field count: {stage}')
        records.append(dict(stage=stage, step=step, rank=rank, i=i, j=j, k=k,
                            itp=itp, itc=itc, UTC=utc.isoformat(), line=LINES[stage],
                            **dict(zip(keys, values))))
    ids = [(r['step'], r['k'], r['stage']) for r in records]
    require(len(ids) == len(set(ids)), 'Unique trace stage')
    return records, stops


def sign(value):
    if math.isnan(value):
        return 'unordered'
    return 'negative' if math.copysign(1, value) < 0 else 'positive'


def divide(a, b):
    if b != 0:
        return a/b
    if a == 0 or math.isnan(a):
        return math.nan
    return math.copysign(math.inf, math.copysign(1, a)*math.copysign(1, b))


def same(a, b):
    return (math.isnan(a) and math.isnan(b)) or a == b


def arithmetic(records):
    index = {(r['step'], r['k'], r['stage']): r for r in records}
    checks, constituents = [], []
    for r in records:
        step, k, stage = (r[a] for a in ('step', 'k', 'stage'))
        if stage == 'PRODUCT':
            left, right = [index[step, n, 'MIDPOINT']['lamda1tmp'] for n in (27, 28)]
            require(same(left, r['midpoint_27']) and same(right, r['midpoint_28']), 'Recorded midpoint operands')
            checks.append((r['product'], left*right))
        elif stage == 'SQRT_OUTPUT':
            checks.append((r['lamda1_interface_28'], math.sqrt(index[step,k,'PRODUCT']['product'])))
        elif stage == 'MIDPOINT':
            a = index[step, k, 'MIDPOINT_INPUT']
            checks.append((r['lamda1tmp'], divide(a['numerator'], a['denominator'])))
        elif stage == 'PEDERSEN':
            a = index[step,k,'SIG_INPUT']
            terms = {
                ion: a[density]*a[ratio]/(1+a[ratio]**2)
                for ion,density,ratio in (
                    ('O+', 'op', 'rnu_op'), ('O2+', 'o2p', 'rnu_o2p'),
                    ('NO+', 'nop', 'rnu_nop'), ('electron', 'ne', 'rnu_ne'))
            }
            checks.append((r['sigma_ped'], a['qe_fac']*sum(terms.values())))
            b = index[step,k,'PRE_COLLISION']
            te = index[step,k,'INPUT']['te']
            sq = a['sqrt_te']
            electron_terms = dict(
                N2=2.33e-11*b['n2_cm3']*te*a['electron_factor'],
                O2=1.82e-10*b['o2_cm3']*sq*(1+3.60e-2*sq),
                O=8.90e-11*b['o1_cm3']*sq*(1+5.70e-4*te))
            reconstructed_ne = sum(electron_terms.values())*index[step,k,'INPUT']['omega_e_inv']*4
            checks.append((a['rnu_ne'], reconstructed_ne))
            constituents.append(dict(step=step,k=k,pedersen_terms_before_qe_fac=terms,
                electron_collision_terms_before_gyro_and_factor=electron_terms,
                electron_factor=a['electron_factor'], rnu_ne=a['rnu_ne']))
    for actual, computed in checks:
        require(same(actual, computed) or math.isclose(actual, computed, rel_tol=2e-12, abs_tol=1e-25),
                f'Independent arithmetic {actual} vs {computed}')
    return checks, constituents


def plots(records, constituents):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    figures = OUT / 'figures'
    figures.mkdir(exist_ok=True)
    require(figures.resolve() == figures, 'Project figures path')
    midpoint = [r for r in records if r['stage'] == 'MIDPOINT']
    products = [r for r in records if r['stage'] == 'PRODUCT']
    if not midpoint or not products:
        return
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9, 4), layout='constrained')
    for k in (27, 28):
        rs = [r for r in midpoint if r['k'] == k]
        ax.plot([r['step'] for r in rs], [r['lamda1tmp'] for r in rs], 'o-', label=f'k={k}')
    ax.axhline(0, color='0.6')
    ax.legend()
    ax.set(xlabel='VAL4 step', ylabel='Midpoint drag coefficient (s⁻¹)')
    bx.plot([r['step'] for r in products], [r['product'] for r in products], 'o-')
    bx.axhline(0, color='0.6')
    bx.set(xlabel='VAL4 step', ylabel='Argument before square root (s⁻²)')
    for axis in (ax,bx):
        axis.set_xticks(sorted({r['step'] for r in midpoint}))
    fig.suptitle('VAL4 DEBUG ONLY · rank 2 · i=34, j=31')
    fig.savefig(figures / 'midpoint_and_product.png', dpi=160)
    plt.close(fig)
    if constituents:
        fig, ax = plt.subplots(figsize=(8,4), layout='constrained')
        width = .18
        for pos, name in enumerate(('O+', 'O2+', 'NO+', 'electron')):
            ax.bar([i+(pos-1.5)*width for i in range(len(constituents))],
                   [r['pedersen_terms_before_qe_fac'][name] for r in constituents],
                   width, label=name)
        ax.set_xticks(range(len(constituents)),
                      [f"{r['step']} k={r['k']}" for r in constituents])
        ax.axhline(0, color='0.6')
        ax.set(ylabel='Conductivity term before e/B (cm⁻³)',
               title='Pedersen contributions reconstructed from recorded inputs')
        ax.legend()
        fig.savefig(figures/'pedersen_contributions.png', dpi=160)
        plt.close(fig)


def safe(data):
    if isinstance(data, dict):
        return {k: safe(v) for k,v in data.items()}
    if isinstance(data, list):
        return list(map(safe, data))
    if isinstance(data, float) and not math.isfinite(data):
        return str(data)
    return data


def main():
    inputs()
    work = LOCAL / 'repro'
    receipt = load(OUT / 'run_receipt.json')
    require(sha(work / 'status.json') == receipt['status_SHA256'] and receipt['cleanup'], 'Raw supervisor identity')
    files = [work / f'rank_{rank:03d}.log' for rank in range(4)]
    records, stops = decode(files[2])
    if records and records[0]['step'] == 20540:
        require(records[0]['UTC'].startswith('2025-11-12T06:20:'), 'Initial reference minute')
    checks, constituents = arithmetic(records)
    columns = 'stage step UTC rank i j k itp itc line variable value unit finite NaN Inf sign magnitude'.split()
    for filename, stages in (
        ('lamda1tmp_trace.csv', {'MIDPOINT_INPUT','MIDPOINT','PRODUCT','SQRT_OUTPUT'}),
        ('upstream_variables.csv', {'INPUT','PRE_COLLISION','SIG_INPUT','PEDERSEN'}),
    ):
        with (OUT/filename).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=columns, lineterminator='\n')
            writer.writeheader()
            for r in records:
                if r['stage'] not in stages:
                    continue
                for variable in FIELDS[r['stage']].split():
                    value = r[variable]
                    writer.writerow(dict({c:r[c] for c in columns[:10]}, variable=variable,
                        value=value, unit=UNITS.get(variable, '1'), finite=math.isfinite(value),
                        NaN=math.isnan(value), Inf=math.isinf(value), sign=sign(value), magnitude=abs(value)))
    products = []
    for r in records:
        if r['stage'] != 'PRODUCT':
            continue
        x, y, p = (r[n] for n in ('midpoint_27','midpoint_28','product'))
        products.append(dict(r, negative=p < 0, zero=p == 0, finite=math.isfinite(p),
            overflow=math.isinf(p) and math.isfinite(x) and math.isfinite(y),
            tiny_result=math.isfinite(p) and abs(p) < sys.float_info.min and x != 0 and y != 0,
            invalid_zero_times_inf=(x == 0 and math.isinf(y)) or (y == 0 and math.isinf(x))))
    failure_frames = []
    for row in records:
        invalid = {field: row[field] for field in FIELDS[row['stage']].split()
                   if not math.isfinite(row[field])}
        if invalid:
            failure_frames.append(dict(
                stage=row['stage'], UTC=row['UTC'], step=row['step'],
                itp=row['itp'], itc=row['itc'], rank=row['rank'],
                i=row['i'], j=row['j'], k=row['k'], values=invalid))
    first = failure_frames[0] if failure_frames else None
    source_paths = [SRC/'elden.F', ELF.parent/'elden.o', SRC/'dynamics.F']
    rank_exit = load(work/'rank_002_exit.json')
    launch = load(work/'launch_once.json')
    require(launch['launch_count'] == 1 and rank_exit['run_id'] == receipt['run_id'],
            'Single launch and matching rank identity')
    if first and set(first['values']) == {'nop'} and first['stage'] == 'INPUT':
        require(rank_exit['returncode'] == 74 and stops[0]['reason'] == 'INPUT',
                'Guard stopped before evaluating the fault-step midpoint')
        require(all(r['step'] != first['step'] for r in products),
                'Fault-step product was never sampled')
        producer = dict(caller='dynamics.F:351–372; same-step producer before line 395',
            output_assignment='elden.F:218–221', quartic_solver_call='elden.F:191',
            proof='Static source mapping. Its operands were not instrumented.',
            source_and_object_SHA256={p.name:sha(p) for p in source_paths})
    else:
        producer = None
    save(OUT/'first_nonfinite_evidence.json', safe(dict(
        first_observed_nonfinite=first, upstream_producer=producer,
        rank_2_exit=rank_exit['returncode'], launch_count=launch['launch_count'],
        stop=stops, products=products, actual_sqrt_outputs=[r for r in records if r['stage']=='SQRT_OUTPUT'],
        diagnostic_arithmetic=constituents, independent_check_count=len(checks),
        max_absolute_recalculation_difference=max((abs(a-b) for a,b in checks if math.isfinite(a) and math.isfinite(b)),default=None),
        traced_records=len(records), production_ELF_SHA256=sha(ELF),
        rank_log_SHA256={p.name:sha(p) for p in files})))
    plots(records, constituents)


if __name__ == '__main__':
    main()
