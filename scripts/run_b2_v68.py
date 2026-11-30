"""Start the authorized, previously unlaunched B2 arm after VAL4 exited."""
from datetime import timezone
from produce_events_v68 import (
    A67, ARMS, B_FILE, B_SHA, BLOCAL, ELF, ELF_SHA, G, LOCAL, OUT, PLAN, ROOT,
    SUMMER, V37, V51, annual, at, env, execute, execution_lock, forcing, load,
    pin, pinned, require, sha, write_once,
)


def main():
    with execution_lock(env.PACKAGE/'autumn_execution_lock_local'):
        prior = [load(LOCAL/d/'status.json') for d in ('s1', 'val3', 'val4')]
        require(all(s['cleanup_verified'] for s in prior), 'Prior process cleanup')
        require(prior[-1]['returncode'] == 14, 'Known VAL4 failure identity')
        require(sum(s['elapsed_s'] for s in prior) + 6000 <= 24000,
                'Cumulative wall reserve')
        size = sum(sum(f.stat().st_size for f in (LOCAL/d).iterdir() if f.is_file())
                   for d in ('s1', 'val3', 'val4'))
        require(size + 8*G <= 32*G, 'Cumulative disk reserve')
        pin(V37)
        a2 = load(pinned(A67/'summer_run_receipts.json'))['A2']
        auth = load(SUMMER/'execution_authorization.json')
        run, gpi, deck = BLOCAL/'b2', BLOCAL/'gpi.nc', SUMMER/'B2_input.inp'
        require(not run.exists() and not (SUMMER/'run_receipts/B2_claim.json').exists()
                and all(p.resolve()==p for p in (run,gpi,deck)), 'Unlaunched B2 scope')
        seed = V51/ARMS['A2'][1]
        clock, seed_sha = ARMS['A2'][2:]
        require(a2['run_id']==auth['A2']=='a98db603cad34ecfb123611b10f29b6c'
                and sha(gpi)==sha(B_FILE)==auth['GPI_SHA256']==B_SHA
                and sha(deck)==a2['input_SHA256']['input.inp']
                and sha(seed)==seed_sha==a2['input_SHA256']['seed.nc']
                and sha(ELF)==ELF_SHA==a2['model_SHA256'], 'Frozen B2 inputs')
        kp, solar, _, _ = annual()
        fills = {at(t+'T00:00:00Z').replace(tzinfo=timezone.utc):f
                 for t,f in auth['fills'].items()}
        require(not fills.keys() & solar.keys(), 'Original fill dates')
        driver = forcing(BLOCAL,PLAN,kp,solar|fills)
        spec = dict(executable={'path':str(ELF.relative_to(ROOT)),'SHA256':ELF_SHA},
                    mpirun={'path':'.envs/tiegcm/bin/mpirun'},input={'SHA256':sha(deck)},
                    seed_sha256=seed_sha,gpi_sha256=B_SHA)
        write_once(SUMMER/'B2_queue_continuation.json',dict(
            VAL4_exit=14, VAL4_cleaned=True, VAL4_retried=False,
            B2_attempt=1, rationale='Independent frozen A2 deck and known junsol seed after VAL4 cleanup.'))
        execute('B2',(run,PLAN|{'event_id':'summer2021_B2_driver_only'},spec,deck,gpi,driver),
                SUMMER,BLOCAL,seed,clock,'PHYSICS_SENSITIVITY_ONLY',solar|fills,kp)


if __name__ == '__main__':
    main()
