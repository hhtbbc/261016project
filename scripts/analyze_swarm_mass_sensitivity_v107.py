"""Postprocess the isolated mass experiment and retain date-specific admission status."""
from astropy.time import Time,TimeDelta
import numpy as np

from analyze_swarm_density_orbit_replay_v96 import metrics
from analyze_swarm_orbit_initial_adaptation_v104 import csvread
from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
from audit_swarm_operational_sources_v107 import EX,RAW,RES
import run_swarm_high_degree_gravity_v105 as v105
import run_swarm_initial_state_comparison_v106 as v106

prior=v105.prior


def plot(date,seconds,deltas,native):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    def save(fig,name):
        fig.tight_layout()
        with (RES/f"{name}.png").open("xb") as handle:
            fig.savefig(handle,dpi=135)
        plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,3.5))
    for name,series in zip("RAC",deltas.T):
        ax.plot(seconds/3600,series,label=name)
    ax.set(title=f"{date} fixed +0.4 kg mass sensitivity",xlabel="Elapsed hours",ylabel="Trajectory difference (m)")
    ax.legend()
    save(fig,"mass_RAC_difference")
    fig,ax=plt.subplots(figsize=(7,3.5))
    methods=[x["date"][-4:]+" "+x["product"] for x in native]
    ax.bar(methods,[float(x["native_PV_closure_RMS_m_s"]) for x in native])
    ax.set(yscale="log",ylabel="Native P/V closure RMS (m/s)",title="Internal consistency only")
    save(fig,"native_PV_closure")


def main():
    prior.configure_time_data()
    config=prior.read_json(EX/"experiment_config.json")
    date=config["fallback_mass_diagnostic"]["date"]
    receipt=prior.read_json(EX/"mass_numeric_receipt.json")
    origin,base,base_receipt=v105.baseline(date)
    path=RAW/"mass_400p4_trajectory.npz"
    if prior.sha(path)!=receipt["trajectory_sha256"]:
        raise ValueError("Synthetic mass archive SHA mismatch")
    with np.load(path,allow_pickle=False) as track:
        t,states=track["seconds"],track["states"]
        delta=track["trajectory_delta_RAC"]
    np.testing.assert_array_equal(t,v105.core.OUTPUT)
    np.testing.assert_array_equal(states[0],base[0])
    if not np.isfinite(states).all() or receipt["rhs"]!=receipt["density"]["count"]:
        raise ValueError("RHS audit failed")
    ref,_=v106.reference(date)
    epochs=Time(origin["t0"],scale="utc")+TimeDelta(t,format="sec")
    exact=ref.take_exact(epochs)
    pos,vel=prior.transform_state(exact.positions_m,exact.velocities_m_s,exact.times,"ITRS","GCRS")
    score=[]
    for method,pv in (("M400",base),("M400p4",states)):
        p,v,rac=residuals(pv,pos,vel)
        for row in metrics(date,method,"RK45",t,p,v,rac):
            row.update(terminal_A_m=rac[row["n"]-1,1],scope="RETROSPECTIVE_SYNTHETIC_MASS_DIAGNOSTIC")
            score.append(row)
    comparison=[]
    known=csvread(RES/"mass_sensitivity.csv")
    for x,y,z in zip(score[:3],score[3:],known,strict=True):
        np.testing.assert_allclose([x["RMS_m"], y["RMS_m"]],
                                   [float(z["baseline_SP3_RMS_m"]),float(z["synthetic_SP3_RMS_m"])],rtol=1e-14)
        difference=x["RMS_m"]-y["RMS_m"]
        comparison.append(dict(date=date,hours=x["hours"],baseline=x["method"],candidate=y["method"],
                               gain_m=difference,gain_pct=100*difference/x["RMS_m"],comparison="synthetic mass only"))
    prior.table(RES/"orbit_horizon_metrics.csv",score)
    prior.table(RES/"paired_comparison.csv",comparison)
    prior.table(RES/"resource_usage.csv",[
        dict(date=date,method="M400",scope="historical V102",RHS=base_receipt["nfev"],
             wall_s=base_receipt["wall_s"],integration_s=None,peak_RSS_MiB=base_receipt["peak_RSS_MiB"],
             mean_gravity_s=None,mean_frame_s=None,mean_density_s=None,density_init_s=None),
        dict(date=date,method="M400p4",scope="V107 synthetic mass",RHS=receipt["rhs"],
             wall_s=receipt["worker_wall_s"],integration_s=receipt["integration_s"],
             peak_RSS_MiB=receipt["peak_RSS_MiB"],mean_gravity_s=receipt["gravity"]["mean_s"],
             mean_frame_s=receipt["frame"]["mean_s"],mean_density_s=receipt["density"]["mean_s"],
             density_init_s=receipt["density_initialization_s"])])
    prior.dump(EX/"verification.json",dict(mass_initial_state_exact=True,SP3_scoring_epochs=len(exact.times),
        independent_postprocessing_reproduced_run_metrics=True,mass_trial_count=1,
        trajectory_sha256=receipt["trajectory_sha256"],operational_forecasts_count=0,
        source_receipts_count=4,radio_sensor_independence_verified=False))
    plot(date,t,delta,csvread(RES/"initial_state_errors.csv"))


if __name__=="__main__":
    main()
