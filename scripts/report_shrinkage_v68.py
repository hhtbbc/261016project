"""Render actual V68 OOF, model-selection and physics comparisons."""
from datetime import timedelta
import math

import numpy as np

from produce_events_v68 import OUT,SUMMER,ROOT,V62,EVENTS,annual,at,load,require,write_once,read_csv
from run_native_density_baselines_v59 import table

AI=ROOT/'reports/THERMOSPHERE_CONSERVATIVE_RESIDUAL_AND_STRONG_EVENT_V68.md'
PHYS=ROOT/'reports/THERMOSPHERE_SUMMER_2021_DRIVER_SENSITIVITY_V68.md'
METHODS=('Persistence','LogLinear','LocalTimePersistence','DailyPersistence','P-CNN','M1','M2','M3','M4')
LEADS=(1,3,6)
NAMES={'S1':'strong TRAIN','VAL3':'quiet model-selection','VAL4':'strong model-selection'}


def ai_report():
    require(AI.resolve()==AI and not AI.exists(),'AI report scope')
    data=load(OUT/'expanded_train_data_receipt.json')
    match=load(OUT/'matched_model_comparison.json')
    av=load(OUT/'independent_validation_verification.json')
    tr=load(OUT/'independent_training_verification.json')
    d4=load(OUT/'D4_shrinkage_coefficients.json')
    d5=load(OUT/'D5_shrinkage_coefficients.json')
    failure=load(OUT/'D4_fold_failures.json')[0]
    alpha=match['alphas']
    sv=[load(OUT/f'{k}_run_receipt.json') for k in ('S1','VAL3')]
    oof=[x for d in ('D4','D5') for x in read_csv(OUT/f'{d}_oof_residual_metrics.csv')]
    energy=[r for r in read_csv(OUT/'residual_energy_decomposition.csv') if r['group_key']=='event_id' and r['domain']=='global']
    rows=match['event_lead']
    percent=lambda p,q: f'{100*(p/q-1):+.2f}%'
    eval_rows=[]
    for r in rows:
        b=min(r['LocalTimePersistence'],r['DailyPersistence'])
        eval_rows.append('| '+str(r['event'])+' | +'+str(r['lead'])+'h | '+str(r['best'])+' | '+
                         ' | '.join(f'{r[k]:.6f}' for k in ('LocalTimePersistence','DailyPersistence','M1','M2','M3','M4'))+
                         ' | '+percent(r['M4'],b)+' |')
    out=[]
    for d in ('D4','D5'):
        for e in dict.fromkeys(r['event'] for r in oof if r['dataset']==d):
            t=[r for r in oof if r['dataset']==d and r['event']==e]
            text=[' / '.join(f"{float(r[k]):.5f}" for r in t)
                  for k in ('baseline_RMS','unshrunk_RMS','shrunk_same_OOF_RMS')]
            out.append('| '+d+' | '+e+' | '+' | '.join(text)+' |')
    runcells=[f"| {tag} | {r['run_id']} | {r['final_step']:,} | {r['elapsed_s']:.1f} | "
              f"{r['peak_RSS_bytes']/2**20:.1f} | {r['native_bytes']/2**30:.3f} | {r['volumes']} / {r['hours']} |"
              for tag,r in zip(NAMES,sv)]
    bad=load(OUT/'VAL4_failure_audit.json')
    runcells.append(f"| VAL4 FAIL | {bad['run_id']} | 未完成 | {bad['wall_s']:.1f} | "
                    f"{bad['peak_RSS_bytes']/2**20:.1f} | {bad['native_bytes']/2**30:.3f} | "
                    f"{bad['primary']+bad['secondary']} / 未验收 |")
    folds=[a for d in ('D4','D5') for a in load(OUT/f'{d}_fold_training_receipts.json')]
    agree={k:sum(r[k]<r['LocalTimePersistence'] for r in rows) for k in ('M1','M2','M3','M4')}
    strong=[r for r in rows if r['event']==EVENTS['VAL4'][0]]
    gains=[float(r['actual_gain']) for r in energy if r['method']=='M4']
    negative=[f"{r['group']}+{r['lead']}h {r['method']}" for r in energy
              if r['method'] in ('M1','M3') and float(r['unscaled_Erc'])<0]
    worst=sorted([r for f in ('layer_metrics.csv','regional_metrics.csv') for r in read_csv(OUT/f)
                  if r['group_key']=='event_id' and r['mask']=='common' and r['method'] in ('M3','M4') and
                  r['log_RMSE_delta_pct_vs_LT']],key=lambda r:float(r['log_RMSE_delta_pct_vs_LT']),reverse=True)
    danger=[f"{r['group']} +{r['lead']}h {r['domain']} {r['method']} {float(r['log_RMSE_delta_pct_vs_LT']):+.2f}%"
            for r in worst[:5]]
    write_once(OUT/'scientific_decision.json',dict(
       AI_selection=match['AI_selection'],count_strictly_better_than_LT=agree,
       D4_M2='safe-zero fallback due to failed fold; numerical tie with untrained LT',
       strong_validation_M3_vs_M1_by_lead=[100*(r['M3']/r['M1']-1) for r in strong],
       strongest_failure_regions=danger,negative_unshrunk_global_Erc=negative,M4_global_gain=gains,
       next='Keep frozen strong baselines. Next isolate local-time-aligned inputs or actual cutoff-available historical forcing, emphasizing short lead. Reserve all untouched final tests.',
       failure_scope='One D4 arm stopped by supervisor; VAL4 SIGSEGV; no retries or full two-event model selection.'))
    full=next(r for r in folds if r['held_event']=='FULL')
    with AI.open('x') as f:
        f.write(f'''# V68 保守残差收缩、强扰动扩训及新验证

状态为 V68_PARTIAL_D4_OOF_AND_STRONG_VALIDATION。V68 只用授权模型 DEN。未来标签在逐截点 chroot、实际网络/跨目录拒绝、合成未来毒化、预测 SHA 与时间索引复核后开放。仅 VAL3 已开放并登记为 MODEL_SELECTION_VALIDATION_EXPOSED。VAL4 发生 SIGSEGV，MPI 退出 14；30 个部分卷保留，未进入预测、评分及模型选择。V64 先导、最终测试、V37、Swarm 与轨道门禁保持。

## 真实积分与训练数据

| 事件 | run_id | 实际步数 | 墙钟 s | 采样 RSS MiB | 原始 GiB | 卷 / 暖态小时 |
|---|---|---:|---:|---:|---:|---:|
{chr(10).join(runcells)}

S1 新增 {data['new_windows']} 逐小时窗口、{data['new_unique_fields']} 个唯一 DEN 场，13 个固定截点全部保留。D5 共 5 个独立事件、{data['windows']} 个相关滑窗、{data['targets']} 个目标关联、{data['unique_fields']} 个唯一场，其中 {data['unique_history']} 个唯一历史帧用于全 D5 归一化。新增 DEN 全部有限正值，float32 转换最大相对差 {data['max_cast_relative_error']:.3g}。新 2025 三事件的 definitive Kp 与 observed F10.7 支持期已按冻结 V62 快照检查。

## 训练与收缩

10 次正式启动。可验收的 200 步训练为 {tr['successful_arms']} 个，累计 {tr['known_completed_optimizer_updates']} 次有证据的更新；首个 D4 折在监督器 {failure['supervised_wall_s']:.2f}s 因 log_stall 停止。未获得该折 checkpoint，已执行的更新数无法核实，未重跑。其余训练臂增加进度输出并使用与 MPI 运行分开的 CPU affinity。D4 有效三折，D5 有效五折及完整训练 200 步。最初权重身份一致，逐折归一化与采样排除留出事件。D5 完整训练 {full['supervised_wall_s']:.2f} s、采样 RSS {full['sampled_RSS_bytes']/2**20:.1f} MiB。成功训练监督墙钟合计 {sum(r['supervised_wall_s'] for r in folds):.2f} s，此外有上列首折停止时间。

D4 alpha={alpha['D4']} 是在打开任何验证标签前冻结的完整估计缺失安全回退。M2 因此逐格重合于未训练 LT；不能凭这一回退宣称实测 D4 四折收缩拟合成功。D5 alpha={alpha['D5']} 来自完整五折 TRAIN OOF，依次 +1/+3/+6h。原始值、E(rc)、E(c²)、逐事件值和删除一个事件后的符号稳定性见 JSON。下表中同批 OOF 的收缩值均为描述结果，使用它估计 alpha 后不能作独立证据。

| 数据 | 留出事件 | 原 LT RMS 三时效 | 未收缩 OOF RMS | 同 OOF 收缩后 RMS |
|---|---|---|---|---|
{chr(10).join(out)}

## 新验证

四个截点、九种方法、{av['prediction_fields']} 场预测、{av['comparison_targets']} 个目标。{av['overlap_histories']} 条日周期历史在较早截点预测锁定后才被用于较晚截点。自身和共同有效口径均输出。冻结决策要求在两个事件所有时效都严格优于 LT 与 Daily 才准入。结果 {match['AI_selection']}。

| 事件 | 时效 | 最优 | LT | Daily | M1 | M2 | M3 | M4 | M4 对强基线 |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(eval_rows)}

表内为面积加权全球 log RMSE。强扰动外部证据缺失。各组合中严格优于未训练 LT 的次数 {agree}。M2 保护了原 D4 修正造成的退化，收益解释仅限退回 LT 背景。正负交叉项、修正能量和全量区域明细支持识别方向失配与过度修正。M1/M3 负交叉项组合 {negative}。扩训模型最显著局部退化 {danger}。

{av['energy_rows']:,} 项真实残差收益检验闭合，含 2αE(rc)−α²E(c²)，最大绝对差 {av['max_energy_formula_difference']:.3g}。冻结预测未按真实标签再生成。本轮只有静稳事件证据，无法完成预登记的双事件模型选择，也无法验证新增强扰动 TRAIN 对独立强扰动的影响。

## 后续路线

保留未训练 LT 与 Daily。下一次只对照一个改变，优先尝试让输入和残差都在统一地方时下表达，按 V67 短时信号预登记 +1h 主假设。另可独立试验预测截点前实际可用的历史 Kp/Ap。修正方向错误时不能仅增加训练步数和网络深度。两次对照及独立标签均需另外授权。验证尺度仍为 TIE-GCM HINDCAST，不读取 Swarm。
''')
    plots(oof,rows,energy)
    print(AI)


def plots(oof,results,energy):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p=OUT/'figures'
    p.mkdir()
    events=list(dict.fromkeys(x['event'] for x in results))
    def write(f,n):
        f.tight_layout()
        f.savefig(p/f'{n}.png',dpi=105,bbox_inches='tight')
        plt.close(f)

    fig,ax=plt.subplots(1,2,figsize=(11,4))
    for d,a in zip(('D4','D5'),ax):
        z=[r for r in oof if r['dataset']==d and r['lead']=='6']
        t=np.arange(len(z))
        for j,k in enumerate(('baseline_RMS','unshrunk_RMS','shrunk_same_OOF_RMS')):
            a.bar(t+.24*(j-1),[float(r[k]) for r in z],.24,label=k)
        a.set(title=d+' +6h, TRAIN OOF',xticks=t,xticklabels=[r['event'][r['event'].index('_')+1:9+r['event'].index('_')]
                                                                 for r in z],ylabel='Log RMS')
    ax[0].legend(fontsize=7)
    write(fig,'loeo_residual')
    fig,ax=plt.subplots(1,2,figsize=(10,4))
    for d,a in zip(('D4','D5'),ax):
        z=[r for r in oof if r['dataset']==d]
        for e in dict.fromkeys(r['event'] for r in z):
            a.plot(LEADS,[float(r['event_raw_alpha']) for r in z if r['event']==e],'.--',label=e)
        a.plot(LEADS,[r['alpha'] for r in load(OUT/f'{d}_shrinkage_coefficients.json')['lead_coefficients']],
               'k.-',label='Frozen')
        a.set(title=d,xlabel='Lead hours',ylabel='Alpha')
    ax[1].legend(fontsize=6)
    write(fig,'alpha_event_sensitivity')

    kp,_,_,_=annual()
    cs={r['event_id']:r for r in read_csv(V62/'geomagnetic_event_candidates.csv')}
    s=cs[EVENTS['S1'][0]]
    lo,hi=at(s['core_start']),at(s['core_end_exclusive'])
    z=[r for r in read_csv(OUT/'expanded_train_sample_manifest.csv') if r['event_id']==s['event_id']]
    t=[x for x in kp if lo<=x.replace(tzinfo=None)<hi]
    fig,a=plt.subplots(figsize=(9,3.5))
    a.step(t,[kp[x] for x in t],where='post')
    a.scatter([at(r['cutoff_UTC']) for r in z],np.full(len(z),-.2),marker='|',s=20)
    a.set(title='S1 Kp and eligible hourly cutoffs',ylabel='Definitive Kp')
    fig.autofmt_xdate()
    write(fig,'strong_train_core')
    fig,a=plt.subplots(figsize=(9,3.6))
    ev=list(dict.fromkeys(r['event_id'] for r in read_csv(OUT/'expanded_train_sample_manifest.csv')))
    a.bar(range(5),[float(cs[e]['peak_Kp']) for e in ev])
    a.set(xticks=range(5),xticklabels=[e[-12:] for e in ev],ylabel='Event peak definitive Kp',
          title='D4 events 1–4, added strong D5 event 5')
    write(fig,'event_kp_coverage')

    for name,methods in [('validation_all',METHODS),('factorial_D4_D5',('M1','M2','M3','M4')),
                         ('incremental_gain',('M1','M2','M3','M4'))]:
        fig,ax=plt.subplots(1,len(events),figsize=(5*len(events),4),squeeze=False)
        ax=ax[0]
        for a,e in zip(ax,events):
            r=[x for x in results if x['event']==e]
            for m in methods:
                y=[100*(x[m]/min(x['LocalTimePersistence'],x['DailyPersistence'])-1)
                   if name=='incremental_gain' else x[m] for x in r]
                a.plot(LEADS,y,'.-',label=m)
            a.set(title=e,xlabel='Lead hours',ylabel='Error vs stronger physical baseline (%)'
                  if name=='incremental_gain' else 'Log RMSE')
        ax[0].legend(fontsize=7)
        write(fig,name)
    layers=read_csv(OUT/'layer_metrics.csv')
    regs=read_csv(OUT/'regional_metrics.csv')
    fig,ax=plt.subplots(len(events),2,figsize=(10,3.5*len(events)),squeeze=False)
    for e,(a,b) in zip(events,ax):
        for m in ('M1','M2','M3','M4'):
            r=[x for x in layers if x['group']==e and x['group_key']=='event_id' and x['lead']=='6' and
               x['mask']=='common' and x['method']==m]
            a.plot(range(29),[float(x['log_RMSE_delta_pct_vs_LT']) for x in r],label=m)
            r=[x for x in regs if x['group']==e and x['group_key']=='event_id' and x['lead']=='6' and
               x['mask']=='common' and x['method']==m]
            b.plot(range(3),[float(x['log_RMSE_delta_pct_vs_LT']) if x['log_RMSE_delta_pct_vs_LT'] else np.nan
                             for x in r],'.-',label=m)
        a.set(title=e,xlabel='Native ilev',ylabel='+6h % vs LT')
        b.set(xticks=range(3),xticklabels=['N pole','S pole','Low density'],ylabel='+6h % vs LT')
    ax[0,0].legend(fontsize=7)
    write(fig,'layer_polar_low')
    fig,ax=plt.subplots(1,len(events),figsize=(5*len(events),4),squeeze=False)
    ax=ax[0]
    for a,e in zip(ax,events):
        d=[r for r in energy if r['group']==e and r['lead']=='6' and r['method'] in ('M1','M2','M3','M4')]
        x=np.arange(len(d))
        for j,n in enumerate(('twice_cross','correction_energy','actual_gain')):
            a.bar(x+.24*(j-1),[float(r[n]) for r in d],.24,label=n)
        a.set(title=e+' +6h',xticks=x,xticklabels=[r['method'] for r in d],ylabel='Log MSE terms')
    ax[0].legend(fontsize=7)
    write(fig,'energy_shrinkage')


def physics_report():
    require(PHYS.resolve()==PHYS and not PHYS.exists(),'Physics report path')
    r=load(SUMMER/'B2_run_receipt.json')
    v=load(SUMMER/'independent_verification.json')
    table_rows=read_csv(SUMMER/'target_day_summary.csv')
    metrics=[]
    for x in table_rows:
        k=x['variable']
        h=x['height_km']
        is_relative=k in ('DEN','O1','O2','N2','HE')
        key='relative_P95' if is_relative else 'RMSE'
        s=100 if is_relative else .01 if k in ('ZG','WIND_VECTOR','UN','VN') else 1
        unit='P95 %' if is_relative else 'RMSE K' if k=='TN' else 'RMSE m' if k=='ZG' else 'RMSE m/s'
        a,b=[float(x[name+'_'+key])*s for name in ('driver','seed')]
        label=k+(' at '+h+' km' if h else '')
        ratio=f'{a/b:.3%}' if b else 'N/A'
        metrics.append(f'| {label} | {unit} | {a:.6g} | {b:.6g} | {ratio} |')
    full=read_csv(SUMMER/'driver_vs_seed_sensitivity.csv')
    n2=[x for x in full if x['variable']=='N2' and x['region'] in ('south_polar','south_mid')
        and int(x['hour'])>=528 and x['driver_to_seed_P95']]
    close=[x for x in full if x['variable']=='DEN' and x['height_km']=='475' and int(x['hour'])>=504 and x['region']=='global']
    ranges=[float(q['driver_relative_P95'])*100 for q in close]
    with PHYS.open('x') as f:
        f.write(f'''# V68 2021 夏季 A/B 研究者补值敏感性

B2 {r['run_id']} 实际完成 {r['final_step']:,} 步，墙钟 {r['elapsed_s']:.1f}s，采样 RSS {r['peak_RSS_bytes']/2**20:.1f} MiB，原生输出 {r['native_bytes']/2**30:.3f} GiB，47 卷、552 暖态小时。四 MPI ranks 和父进程正常退出。输入 deck、junsol smax 初态、模型、网格、Heelis/GSWM、起止 UTC 与 A2 一致。B2 仅替换运行目录的 GPI 为候选 B。为保留字节一致，原 A-FILL 描述标签留在 deck，运行角色与驱动 SHA 以收据为准。运行时重算最大差 {max(r['runtime_GPI_max_abs'].values()):.3g}。

冻结的 79 个历日时次、九个物理变量及内部 ZG 插值沿用 V67/V51。A2 为公共分母。Δ_driver=B2−A2，Δ_seed=A1−A2。目标日 2021-06-21 00Z 全球指标如下。

| 字段或内部高度 | 指标 | Δ_driver | Δ_seed | 驱动/初态 |
|---|---|---:|---:|---:|
{chr(10).join(metrics)}

475 km 在目标期的驱动相对 P95 范围为 {min(ranges):.6g}%–{max(ranges):.6g}%。全球最后 25 小时内部高度 log RMSE 斜率 {v['hours_from_start_OLS_last25']}。最后 25 时次，南极和南中纬的 N2 区域整体相对 P95 驱动/初态最大比为 {max(float(q['driver_to_seed_P95']) for q in n2):.3%}。逐时、逐层和共域模式相关详见附表。

A/B 差仅为研究者补值造成的模型扰动。三条运行无法识别完整初态×驱动交互，现有 B2 不能改变 V67 的 2021 双初态 FAIL。相较 A2，B2 也没有独立观测真实性排序。保留两套候选不确定性。若需要归因到初态交互或零假设结果依赖填补政策，最小额外实验为一次 B/mareqx。否则优先完善观测身份和外部高度，当前无依据直接延长预热。内部 475 km 的差异与趋势仍应单独随窗报告。

原始 GFZ observed 缺测与 20Z 状态保持，方案 B 仅为受控敏感性对照。V37、Swarm 标签、外部高度、ESA、DART、Restart 及真实轨道门禁不变。未启动 B/mareqx 或更长预热。
''')
    write_once(SUMMER/'next_stage_authorization.json',dict(
        authorized_now='Only B2 complete; no further runs',
        minimum_if_factorial_science_required='B/mareqx using the same protocol, separately authorized',
        estimate_wall_s=r['elapsed_s'],estimate_GiB=r['native_bytes']/2**30,
        recommend_extend_spinup_now=False,keep_A_and_B_uncertainty=True,
        official_observed_restored=False,V37_unchanged=True))
    print(PHYS)


if __name__=='__main__':
    import sys
    if sys.argv[1]=='ai':
        ai_report()
    else:
        physics_report()
