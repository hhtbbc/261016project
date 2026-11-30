"""Summarize executed resources and hash server-only V68 tables."""
from produce_events_v68 import LOCAL, OUT, ROOT, SUMMER, BLOCAL, load, require, sha, write_once


def resources():
    rows=[]
    for tag,root in [('S1',LOCAL),('VAL3',LOCAL),('VAL4',LOCAL),('B2',BLOCAL)]:
        path=root/tag.lower()
        st=load(path/'status.json')
        raw=[p for p in path.glob('*.nc') if p.name.startswith(('primary_', 'secondary_'))]
        require(st['cleanup_verified'] and raw and
                st['elapsed_s']<6000 and st['peak_sampled_tree_rss_bytes']<4*2**30,
                'Runtime evidence '+tag)
        rows.append(dict(tag=tag,wall_s=st['elapsed_s'],exit=st['returncode'],
                         peak_sampled_RSS_bytes=st['peak_sampled_tree_rss_bytes'],
                         cpu_s=st['children_cpu_user_s']+st['children_cpu_system_s'],
                         native_bytes=sum(x.stat().st_size for x in raw),native_volumes=len(raw),
                         status_SHA256=sha(path/'status.json')))
    require(sum(r['wall_s'] for r in rows)<24000 and sum(r['native_bytes'] for r in rows)<32*2**30,
            'Aggregate budget')
    starts=[load(r/'run_receipts'/f'{t}_claim.json') for t,r in
            [('S1',OUT),('VAL3',OUT),('VAL4',OUT),('B2',SUMMER)]]
    require(len({r['run_id'] for r in starts})==4 and all(r['launch_limit']==1 for r in starts),
            'One launch per authorized run')
    training=[]
    for s in sorted((LOCAL/'training').glob('*/status.json')):
        d=load(s)
        training.append(dict(arm=s.parent.name,wall_s=d['elapsed_s'],exit=d['returncode'],
            sampled_RSS_bytes=d['peak_sampled_tree_rss_bytes'],status_SHA256=sha(s)))
    require(len(training)==10, 'Formal training attempt count')
    return dict(physical=rows,total_model_wall_s=sum(r['wall_s'] for r in rows),
        total_model_CPU_core_hours=sum(r['cpu_s'] for r in rows)/3600,
        total_native_bytes=sum(r['native_bytes'] for r in rows),training_attempts=training,
        training_wall_s=sum(r['wall_s'] for r in training),
        verification=load(OUT/'independent_training_verification.json')['known_completed_optimizer_updates'],
        forecast_and_eval=load(OUT/'independent_validation_verification.json'),
        GPU_uses=0,extra_integrations=0,automatic_retries=0,Swarm_read_count=0)


def main():
    write_once(OUT/'resource_usage.json',resources())
    for base in (OUT,SUMMER):
        ds={}
        for p in sorted(base.glob('*.csv')):
            if p.stat().st_size>150_000:
                ds[str(p.relative_to(ROOT))]=dict(SHA256=sha(p),size_bytes=p.stat().st_size)
        write_once(base/'server_table_manifest.json',ds)


if __name__=='__main__':
    main()
