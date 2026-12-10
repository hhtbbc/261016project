"""Score completed V98 tracks at exact SP3 epochs."""
import numpy as np
from astropy.time import Time, TimeDelta

import run_swarm_sgp4_rk45_comparison_v98 as run
from analyze_swarm_density_orbit_replay_v96 import metrics
from run_swarm_density_orbit_replay_v95 import dump, load_sp3_reference, read_json, table, transform_state


def residuals(states, position, velocity):
    dr = states[:, :3] - position
    dv = states[:, 3:] - velocity
    radial = position / np.linalg.norm(position, axis=1, keepdims=True)
    normal = np.cross(position, velocity)
    normal = normal / np.linalg.norm(normal, axis=1, keepdims=True)
    along = np.cross(normal, radial)
    rac = np.column_stack([np.einsum('ij,ij->i', dr, axis) for axis in (radial, along, normal)])
    error = np.linalg.norm(dr, axis=1)
    np.testing.assert_allclose(np.linalg.norm(rac, axis=1), error, atol=1e-9, rtol=0)
    return error, np.linalg.norm(dv, axis=1), rac


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    rows, resources, checks, series = [], [], {}, []
    for date in (run.v96.MARCH, run.v96.JAN):
        root = run.RAW / date
        if not all((root / f'full_{method}.json').is_file() for method in 'ABC'):
            continue
        initial = read_json(run.EX / f'{date}_initial.json')
        meta = read_json(run.v96.EX / f'{date}_inputs.json')
        expected = Time(initial['t0_utc'], scale='utc') + TimeDelta(run.SECONDS, format='sec')
        ref = load_sp3_reference([run.ROOT / meta['sp3']]).take_exact(expected)
        p, v = transform_state(ref.positions_m, ref.velocities_m_s, ref.times, 'ITRS', 'GCRS')
        fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharex=True)
        checks[date] = {}
        for method in 'ABC':
            path = root / f'full_{method}.npz'
            receipt = read_json(path.with_suffix('.json'))
            run.v96.verify(path, receipt['trajectory_SHA256'])
            if method != 'A':
                run.v96.verify(path.with_suffix('.jsonl'), receipt['query_log_SHA256'])
            with np.load(path, allow_pickle=False) as file:
                np.testing.assert_array_equal(file['seconds'], run.SECONDS)
                states = file['states']
            np.testing.assert_array_equal(states[0], initial['GCRS_si'])
            assert run.digest(states[0]) == initial['initial_SHA256']
            assert states.shape == (361, 6) and np.isfinite(states).all()
            error, speed, rac = residuals(states, p, v)
            solver = 'SGP4' if method == 'A' else 'RK45'
            for row in metrics(date, method, solver, run.SECONDS, error, speed, rac):
                row['terminal_velocity_m_s'] = float(speed[row['n'] - 1])
                rows.append(row)
            resources.append(dict(date=date, method=method, wall_s=receipt['wall_s'],
                wall_s_per_simulated_s=receipt['wall_s']/21600,
                sgp4_only_wall_s=receipt.get('sgp4_only_wall_s'),
                rhs=receipt['nfev'], density_queries_rhs=receipt['successful_rhs_density_queries'],
                density_queries_output=0 if method == 'A' else 361,
                process_peak_RSS_MiB=receipt['peak_RSS_MiB']))
            checks[date][method] = dict(initial_SHA256=run.digest(states[0]),
                                       exact_epochs=len(states), rac_norm_closure=True)
            for i, seconds in enumerate(run.SECONDS):
                series.append(dict(date=date, method=method, seconds=int(seconds), position_m=error[i],
                    R_m=rac[i, 0], A_m=rac[i, 1], C_m=rac[i, 2], velocity_m_s=speed[i]))
            for ax, target, label in zip(axes.flat, (error, *rac.T), ('3D', 'Radial', 'Along-track', 'Cross-track')):
                ax.plot(run.SECONDS/3600, target, label=method)
                ax.set(ylabel=f'{label} (m)', xlabel='Hours since t0')
                ax.grid(alpha=.25)
        axes[0, 0].legend()
        fig.suptitle(f'{date} | Swarm-A | Common TLE state | Provisional SP3 residuals')
        fig.tight_layout()
        with (run.RES / f'{date}_residuals.png').open('xb') as handle:
            fig.savefig(handle, dpi=150)
        plt.close(fig)
    if not rows:
        raise RuntimeError('No date has all three methods')
    pairs = []
    by_key = {(row['date'], row['hours'], row['method']): row for row in rows}
    for (date, hours, method), candidate in by_key.items():
        if method != 'C':
            continue
        for baseline in ('A', 'B'):
            reference = by_key[date, hours, baseline]
            base_rms = reference['RMS_m']
            pairs.append(dict(date=date, hours=hours, comparison=f'C-{baseline}',
                RMS_delta_m=candidate['RMS_m'] - base_rms,
                RMS_improvement_percent=100 * (base_rms - candidate['RMS_m']) / base_rms
                if base_rms > 0 else None,
                terminal_delta_m=candidate['terminal_m'] - reference['terminal_m'],
                radial_RMS_delta_m=candidate['R_RMS_m'] - reference['R_RMS_m'],
                along_track_RMS_delta_m=candidate['A_RMS_m'] - reference['A_RMS_m'],
                cross_track_RMS_delta_m=candidate['C_RMS_m'] - reference['C_RMS_m']))
    table(run.RES / 'paired_comparison.csv', pairs)
    table(run.RES / 'orbit_horizon_metrics.csv', rows)
    table(run.RES / 'propagation_resources.csv', resources)
    table(run.RES / 'orbit_error_timeseries.csv', series)
    dump(run.EX / 'verification.json', checks)


if __name__ == '__main__':
    run.prior.configure_time_data()
    main()
