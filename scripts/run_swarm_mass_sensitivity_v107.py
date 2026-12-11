"""One six-hour controlled mass perturbation on the frozen V102 TLE baseline."""
import resource
import time

from astropy.time import Time
import numpy as np

from audit_swarm_operational_sources_v107 import EX, RAW, RES
from analyze_swarm_density_orbit_replay_v97 import hill_response
from evaluation.orbit_metrics import rac_errors
from orbit.drag import drag_acceleration
from orbit.spherical_harmonics_gravity import GM
from orbit.two_body import make_state_derivative
import run_swarm_high_degree_gravity_v105 as v105
import run_swarm_initial_state_comparison_v106 as v106

prior=v105.prior


def main():
    started=time.perf_counter()
    config=prior.read_json(EX/"experiment_config.json")
    scenario=config["fallback_mass_diagnostic"]
    date=scenario["date"]
    origin,baseline,base_receipt=v105.baseline(date)
    if config["rk45"]!=v105.history.SETTINGS:
        raise ValueError("Integrator changed")
    epoch=Time(origin["t0"],scale="utc")
    state=np.array(origin["initial"])
    time_grid=v105.core.OUTPUT
    frame=prior.EarthFixedFrame(epoch)
    force=prior.CommonForceModel(epoch,config["duration_s"])
    force.earth,rotation,gravity=v106.timed_earth(epoch,v106.kernel())
    density_start=time.perf_counter()
    density=v105.core.physical_baseline(origin)
    measured=v105.Measured(density.density_kg_m3)
    density.density_kg_m3=measured
    density_init=time.perf_counter()-density_start
    mass0,mass1=scenario["baseline_kg"],scenario["synthetic_kg"]
    drag=prior.DragForce(frame,density,prior.DragProperties(mass1,1.,2.2,"V107 synthetic +0.1% mass"))
    prior.dump(EX/"mass_execution_once.json",dict(scenario,baseline_trajectory_sha256=base_receipt["trajectory_SHA256"],
                                                   common_initial_sha256=origin["initial_sha256"],no_retry=True))
    limit=time.perf_counter()+1800.
    derivative=make_state_derivative((force,drag))
    def guarded(t,s):
        if time.perf_counter()>limit or resource.getrusage(resource.RUSAGE_SELF).ru_maxrss>=4*1024**2:
            raise RuntimeError("V107 CPU or RSS cap")
        return derivative(t,s)
    arc=prior.propagate(guarded,state[:3],state[3:],(0.,float(config["duration_s"])),time_grid,**config["rk45"])
    np.testing.assert_array_equal(arc.states[0],state)
    reused=v105.history.sources(date)[1]/"full_B.npz"
    with np.load(reused,allow_pickle=False) as old:
        saved_drag=old["drag"]
    np.testing.assert_array_equal(time_grid,saved_drag[:,0])
    increments=[]
    for t,s,rho in zip(time_grid,baseline,saved_drag[:,1]):
        _,_,ve,Q=frame.state_to_itrs(t,s[:3],s[3:])
        nominal=drag_acceleration(rho,2.2,1.,mass0,ve)
        increments.append((mass0/mass1-1)*(Q.T@nominal))
    p,v=baseline[:,:3],baseline[:,3:]
    force_rac=rac_errors(np.array(increments),p,v)
    hill,_=hill_response(time_grid,force_rac,np.sqrt(GM/np.linalg.norm(p,axis=1).mean()**3))
    delta=arc.states-baseline
    rac=rac_errors(delta[:,:3],p,v)
    # Independent, post-propagation scoring; this SP3 never initializes either method.
    from astropy.time import TimeDelta
    from analyze_swarm_sgp4_rk45_comparison_v98 import residuals
    ref,_=v106.reference(date)
    p3=ref.take_exact(epoch+TimeDelta(time_grid,format="sec"))
    pr,vr=prior.transform_state(p3.positions_m,p3.velocities_m_s,p3.times,"ITRS","GCRS")
    err0,_,_=residuals(baseline,pr,vr)
    err1,_,_=residuals(arc.states,pr,vr)
    rows=[]
    for h in (1,3,6):
        sl=slice(0,h*60+1)
        a=force_rac[sl]
        r=rac[sl]
        rows.append(dict(date=date,hours=h,baseline_mass_kg=mass0,perturbed_mass_kg=mass1,
            acceleration_RMS_m_s2=np.sqrt(np.mean(np.sum(a*a,axis=1))),
            trajectory_difference_RMS_m=np.sqrt(np.mean(np.sum(r*r,axis=1))),
            terminal_R_m=r[-1,0],terminal_A_m=r[-1,1],terminal_C_m=r[-1,2],Hill_terminal_A_m=hill[h*60,1],
            baseline_SP3_RMS_m=np.sqrt(np.mean(err0[sl]**2)),synthetic_SP3_RMS_m=np.sqrt(np.mean(err1[sl]**2))))
    path=RAW/"mass_400p4_trajectory.npz"
    with path.open("xb") as out:
        np.savez_compressed(out,seconds=time_grid,states=arc.states,acceleration_delta_RAC=force_rac,trajectory_delta_RAC=rac)
    prior.table(RES/"mass_sensitivity.csv",rows)
    prior.dump(EX/"mass_numeric_receipt.json",dict(trajectory_sha256=prior.sha(path),rhs=arc.statistics["nfev"],
        gravity=gravity.stats(),density=measured.stats(),frame=rotation.stats(),density_initialization_s=density_init,
        integration_s=arc.statistics["elapsed_s"],worker_wall_s=time.perf_counter()-started,
        peak_RSS_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,matched_epochs=len(p3.times),
        common_initial_verified=True,comparative_scope="Only synthetic mass changed; historical kernel numerically equivalent",
        published_mass_uses="none",state_age_propagation_s=None))
    print(rows,flush=True)

if __name__=="__main__":
    prior.configure_time_data()
    main()
