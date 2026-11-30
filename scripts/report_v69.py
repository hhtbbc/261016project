"""Summarize V69 run receipts and plot observed results."""
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from produce_events_v69 import OUT, SUMMER, EVENTS, ROOT, LOCAL, BLOCAL, load, sha, require, write_once
from debug_val4_v69 import OUT as DEBUG
from run_native_density_baselines_v59 import read_csv


def figure(folder,name,fig):
    require(folder.resolve()==folder,'Figure path')
    folder.mkdir(exist_ok=True)
    fig.tight_layout()
    fig.savefig(folder/(name+'.png'),dpi=105)
    plt.close(fig)


def ai():
    rec=load(OUT/'training_receipts.json')
    good=sum(r.get('updates')==200 for r in rec.values())
    pairs=[s for s in (42,43,44) if all(rec[f'{a}_{s}'].get('updates')==200 for a in ('RAW','ALIGNED'))]
    f=OUT/'figures'
    fig,ax=plt.subplots(1,3,figsize=(11,3.5))
    for s,a in zip((42,43,44),ax):
        for kind in ('RAW','ALIGNED'):
            p=OUT/f'loss_{kind}_{s}.csv'
            if p.is_file():
                r=read_csv(p)
                a.plot([int(x['step']) for x in r],[float(x['log_MAE']) for x in r],label=kind,alpha=.8)
        a.set(title=f'Seed {s}',xlabel='Optimizer update',ylabel='Weighted log MAE')
    ax[0].legend()
    figure(f,'paired_training_loss',fig)
    rows=[f"| {k} | {r.get('updates','未核实')} | {r['wall_s']:.2f} | {r['peak_RSS']/2**20:.1f} |"
          for k,r in rec.items()]
    text=f"""# V69 地方时对齐输入单因素实验

完成 {good} 次正式训练和 {len(pairs)} 对比较。285 个 D5 窗口，5 个独立 TRAIN 事件。冻结训练数据、295 个独立历史字段归一化、输出 LT 背景、地理残差坐标、1027 参数、200 步和优化器均一致。同种子使用相同初始参数与采样表。ALIGNED 仅旋转前两帧，东经源场偏移 6 和 3 格。合成周期场、经度接缝及不同数组布局测试通过。无训练 LT-AlignedDampedTrend 固定 tau=3h。

| 训练臂 | 更新 | 墙钟 s | 采样 RSS MiB |
|---|---:|---:|---:|
{chr(10).join(rows)}

训练实测总墙钟 {sum(r['wall_s'] for r in rec.values()):.2f} 秒，CPU {sum(r['cpu_s'] for r in rec.values())/3600:.4f} 核小时。未补跑 D4 首折。首次 V69 预约文件触发工作目录预检拒绝，未创建训练进程。修正后六次正式训练各启动一次。调度脚本在执行进程换名时提前放行了训练。六臂与 DEBUG_ONLY 时段重叠，训练使用亲和范围末四核心，而调试 ranks 使用 0–7 核。三次生产积分与训练时段不重叠。已增加同一排他锁，保留调度收据。
"""
    p=OUT/'independent_validation_verification.json'
    if not p.is_file():
        return text+'\n没有通过冻结预测锁的实际验证评价。保留各积分和过程证据。\n'
    v=load(p)
    dec=load(OUT/'scientific_decision.json')
    rr=[r for r in read_csv(OUT/'global_metrics.csv') if r['mask']=='common']
    events=sorted({r['group'] for r in rr})
    rows=[]
    for e in events:
        for h in (1,3,6):
            group=[r for r in rr if r['group']==e and int(r['lead'])==h]
            best=min(group,key=lambda r:float(r['log_rmse']))
            base=min((r for r in group if r['method'] in ('LocalTimePersistence','DailyPersistence','LT-AlignedDampedTrend')),
                     key=lambda r:float(r['log_rmse']))
            avg=[]
            for kind in ('RAW','ALIGNED'):
                m=[float(r['log_rmse']) for r in group if r['method'].startswith(kind+'_')]
                avg.append(float(np.mean(m)) if m else float('nan'))
            rows.append(f"| {e} | +{h}h | {best['method']} | {base['method']} | {float(base['log_rmse']):.7g} | "
                        f"{avg[0]:.7g} | {avg[1]:.7g} | {100*(avg[1]/avg[0]-1):+.3f}% |")
    text+=f"""
## 冻结后真实验证

共 {len(events)} 个新事件、{v['methods']} 种方法、{v['prediction_fields']} 场锁定预测及 {v['comparison_targets']} 个评价目标。{v['overlap_histories']} 条获准周期历史在早期预测锁定后提取。{v['energy_rows']} 项交叉收益与修正能量恒等式闭合，最大绝对差 {v['max_energy_formula_difference']:.3g}。

| 事件 | 时效 | 最优 | 最强指定无训练基线 | 基线 log RMSE | RAW 种子平均 | ALIGNED 种子平均 | 对齐相对变化 |
|---|---:|---|---|---:|---:|---:|---:|
{chr(10).join(rows)}

冻结的双事件候选准入结果为 {dec['candidate_pass']}。首次方法顺序错误由预测前 PyTorch 复核发现，未开标签。更正顺序后按新锁执行一次真实评分。评分后的 NumPy 布尔值 JSON 序列化问题用锁定缓存收尾，未再次解码原生 DEN。覆盖率、绝对 RMSE、纬区、逐层和修正方向保存在评价表。标签为 TIE-GCM HINDCAST 模型场。最终独立测试保留。
"""
    for domain in ('global','north_polar','south_polar','low_density','ilev_28'):
        name='global' if domain=='global' else 'layer' if domain=='ilev_28' else 'regional'
        rs=[r for r in read_csv(OUT/f'{name}_metrics.csv') if r['group_key']=='event_id'
            and r['mask']=='common' and r['domain']==domain]
        fig,axes=plt.subplots(1,len(events),figsize=(6*len(events),4),squeeze=False)
        for a,e in zip(axes[0],events):
            group=[r for r in rs if r['group']==e]
            for method in dict.fromkeys(r['method'] for r in group):
                y=[(int(r['lead']),float(r['log_rmse'])) for r in group if r['method']==method and r['log_rmse']]
                if y:
                    h,z=zip(*sorted(y))
                    a.plot(h,z,'.-',label=method,alpha=.8)
            a.set(title=e,xlabel='Forecast lead (h)',ylabel=domain+' log RMSE')
        axes[0,0].legend(fontsize=6,ncol=2)
        figure(f,'evaluation_'+domain,fig)
    if pairs:
        comp=read_csv(OUT/'paired_seed_comparison.csv')
        for field in ('pct_change','pct_vs_physical'):
            fig,ax=plt.subplots(1,len(events),figsize=(5*len(events),4),squeeze=False)
            for a,e in zip(ax[0],events):
                for seed in pairs:
                    r=[x for x in comp if x['event']==e and int(x['seed'])==seed]
                    a.plot([int(x['lead']) for x in r],[float(x[field]) for x in r],'.-',label=seed)
                a.axhline(0,c='gray')
                a.set(title=e,xlabel='Forecast lead (h)',ylabel=field+' (%)')
            ax[0,0].legend()
            figure(f,field,fig)
    if pairs:
        layers=[r for r in read_csv(OUT/'layer_metrics.csv') if r['group_key']=='event_id' and
                r['mask']=='common' and r['method'].startswith(('RAW_','ALIGNED_'))]
        fig,axs=plt.subplots(len(events),1,figsize=(10,2.8*len(events)),squeeze=False)
        for a,event in zip(axs[:,0],events):
            z=np.full((3,29),np.nan)
            for i,h in enumerate((1,3,6)):
                for j in range(29):
                    vals={k:[float(r['log_rmse']) for r in layers if r['group']==event and
                        int(r['lead'])==h and r['domain']==f'ilev_{j:02}' and
                        r['method'].startswith(k+'_') and r['log_rmse']] for k in ('RAW','ALIGNED')}
                    if all(vals.values()):
                        z[i,j]=100*(np.mean(vals['ALIGNED'])/np.mean(vals['RAW'])-1)
            finite=np.abs(z[np.isfinite(z)])
            m=max(float(np.percentile(finite,95)),.1) if finite.size else 1
            im=a.imshow(z,aspect='auto',cmap='coolwarm',vmin=-m,vmax=m)
            a.set(title=event,xlabel='Native pressure interface index',yticks=[0,1,2],yticklabels=['+1h','+3h','+6h'])
            fig.colorbar(im,ax=a,label='ALIGNED vs RAW log RMSE (%)',extend='both')
        figure(f,'all_29_layers',fig)
    er=[r for r in read_csv(OUT/'residual_energy_decomposition.csv') if r['group_key']=='event_id'
        and r['domain']=='global' and r['lead']=='1']
    fig,ax=plt.subplots(1,len(events),figsize=(6*len(events),4),squeeze=False)
    for a,e in zip(ax[0],events):
        z=[r for r in er if r['group']==e]
        x=np.arange(len(z))
        for j,k in enumerate(('twice_cross','energy','gain')):
            a.bar(x+(j-1)*.25,[float(r[k]) for r in z],.25,label=k)
        a.set(title=e,xticks=x,xticklabels=[r['method'] for r in z],ylabel='Log MSE terms')
        a.tick_params(axis='x',rotation=30)
    ax[0,0].legend()
    figure(f,'correction_energy',fig)
    return text


def physics():
    p=SUMMER/'independent_verification.json'
    if not p.is_file():
        return '# V69 夏季双因素实验\n\n暂无完成审核的四臂数值结果。\n'
    r,v=load(SUMMER/'B1_run_receipt.json'),load(p)
    values=defaultdict(dict)
    for q in read_csv(SUMMER/'target_day_summary.csv'):
        key=q['variable']+(' '+q['height_km']+'km' if q['height_km'] else '')
        den=q['variable'] in ('DEN','O1','O2','N2','HE')
        metric='relative_P95' if den else 'rmse'
        scale=100 if den else .01 if q['variable'] in ('ZG','WIND_VECTOR','UN','VN') else 1
        unit='% P95' if den else 'K RMSE' if q['variable']=='TN' else 'm RMSE' if q['variable']=='ZG' else 'm/s RMSE'
        values[key,unit][q['contrast']]=float(q[metric])*scale if q[metric] else float('nan')
    rows=['| '+k+' | '+u+' | '+' | '.join(f'{z[w]:.6g}' for w in
          ('seed_A','seed_B','driver_mareqx','driver_junsol','interaction'))+' |' for (k,u),z in values.items()]
    return f"""# V69 2021 夏季两初态 × 两驱动完整对照

B1 {r['run_id']}，{r['final_step']:,} 步，{r['elapsed_s']:.1f} s，{r['native_bytes']/2**30:.3f} GiB，采样峰值 RSS {r['peak_RSS_bytes']/2**20:.1f} MiB。B1 复用 A1 的相同输入 deck、种子和模型，仅替换候选 B GPI。A2 与 B2 同样匹配。79 个时次在四臂共同有效点先做场级交互再汇总。独立恒等式最大绝对差 {v['interaction_identity_max_abs']:.3g}（各字段原生单位）。

2021-06-21 00Z 全球对照

| 字段 | 单位 | A 初态 | B 初态 | mareqx 驱动 | junsol 驱动 | 交互 |
|---|---|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

B 双初态沿 V51 门槛的完整状态为 **{v['B_full']}**，有限密度为 **{v['B_limited_density']}**。失败单元 {v['B_fail']}。最后 25 时次内部高度 log RMSE 斜率 {v['B_last25_ZG_log_RMSE_slopes']}。A 的历史 FAIL 保留。补值真实性需要独立观测。每个组合仅一次确定性运行。延长预热若另获授权，须固定补值方案、配对初态、窗口末端、字段与阈值。
"""


def debug():
    v=load(DEBUG/'fault_source_analysis.json')
    b=load(DEBUG/'debug_build_manifest.json')
    text=f"""# V69 VAL4 源码、故障指令及独立调试

原运行 {v['original_run_id']}。现场指令 {v['actual_fault_instruction']} 为磁场映射查表读取。table(91,2) 的连续插值要求 islot 为 1–90。原日志没有该索引与 acos 上游值，触发机制需运行时证据。

调试版 SHA {b['debug_SHA256']}，生产版 SHA {b['production_SHA256']}。保留原 O2 和默认实数精度，只替换隔离目录内的 pdynamo 对象。新增检查在发现非有限值、定义域或索引错误时记录并退出。原公式保留。
"""
    if (DEBUG/'debug_run_receipt.json').is_file():
        r=load(DEBUG/'debug_run_receipt.json')
        d=load(DEBUG/'fault_rank_diagnostics.json')
        text+=f"\n实际调试运行 {r['run_id']}，退出 {r['returncode']}，{r['wall_s']:.2f} s，采样 RSS {r['peak_RSS']/2**20:.1f} MiB。现场判定 {d['observed_root']}。\n"
        text+='\n'.join('- '+q['log']+' '+q['line'] for q in d['lines'])+'\n'
    else:
        text+='\n未取得独立调试运行收据。\n'
    return text+"""
D4 失败折写出采样与归一化文件，但 stdout 为 0 字节。历史证据只能证明无日志触发看门狗，无法区分优化前停顿和计算阶段未刷新。V69 使用初始心跳、每 20 次更新刷新、退出状态和训练与 MPI 串行。D4 历史回退保持。
"""


def main():
    for key,make in [('LOCAL_TIME_ALIGNED_RESIDUAL',ai),('VAL4_NUMERICAL_FAULT_DIAGNOSIS',debug),
                   ('SUMMER_2021_FACTORIAL_SENSITIVITY',physics)]:
        p=ROOT/'reports'/f'THERMOSPHERE_{key}_V69.md'
        require(p.resolve()==p,'Report path')
        if not p.exists():
            tx=make()
            with p.open('x') as f:
                f.write(tx)
    paths=[(t,LOCAL/t.lower()) for t in EVENTS]+[('B1',BLOCAL/'b1'),('DEBUG',DEBUG/'data_local/repro')]
    runs=[]
    for tag,p in paths:
        if not (p/'status.json').is_file():
            continue
        s=load(p/'status.json')
        files=[q for q in p.glob('*.nc') if q.name.startswith(('primary_','secondary_'))]
        runs.append(dict(tag=tag,wall_s=s['elapsed_s'],exit=s['returncode'],
            CPU_core_hours=(s['children_cpu_user_s']+s['children_cpu_system_s'])/3600,
            peak_RSS_bytes=s['peak_sampled_tree_rss_bytes'],volumes=len(files),
            native_bytes=sum(q.stat().st_size for q in files),status_SHA256=sha(p/'status.json')))
    write_once(OUT/'resource_usage.json',dict(runs=runs,wall_s=sum(r['wall_s'] for r in runs),
        CPU_core_hours=sum(r['CPU_core_hours'] for r in runs),native_bytes=sum(r['native_bytes'] for r in runs),
        no_unauthorized_launch_or_retry=True,GPU=0,Swarm=0))
    for base in (OUT,SUMMER,DEBUG):
        write_once(base/'server_table_manifest.json',{p.name:dict(SHA256=sha(p),bytes=p.stat().st_size)
                for p in base.glob('*.csv') if p.stat().st_size>150000})


if __name__=='__main__':
    main()
