"""Bounded position-only Gauss–Newton updates on pre-cutoff model states."""
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import lsq_linear

FIT = np.arange(-5400, -1800+1, 60)
HOLDOUT = np.arange(-1740, 1, 60)
SCALE = np.array([1000.,1000.,1000.,1.,1.,1.])
BOUNDS = np.array([3000.,3000.,3000.,5.,5.,5.])
MAX_UPDATES = 2
MAX_CONDITION = 1e5


def position_rms(trajectory, observation):
    return float(np.sqrt(np.mean(np.sum((trajectory[:,:3]-observation[:,:3])**2,axis=1))))


def central_position_jacobian(solution, seconds, mu):
    """Approximate H6 sensitivity with a central-force STM along the H6 path."""
    def derivative(t, values):
        r=solution(t)[:3]
        radius=np.linalg.norm(r)
        jac=mu/radius**3*(3*np.outer(r,r)/radius**2-np.eye(3))
        phi=values.reshape(6,6)
        return np.vstack((phi[3:],jac@phi[:3])).ravel()
    arc=solve_ivp(derivative,(seconds[0],seconds[-1]),np.eye(6).ravel(),t_eval=seconds,
                  rtol=1e-10,atol=1e-11,max_step=30.)
    if not arc.success or not np.isfinite(arc.y).all():
        raise ValueError('Invalid central-force state transition approximation')
    return arc.y.T.reshape(-1,6,6)[:,:3,:].reshape(-1,6)


def adapt(fit_seconds, reference, propagate, sensitivity):
    """No holdout or future state is supplied to this optimizer."""
    seconds=np.asarray(fit_seconds)
    if not np.array_equal(seconds,FIT) or reference.shape!=(len(FIT),6) or not np.isfinite(reference).all():
        raise ValueError('Only the registered historical fit interval may enter optimization')
    initial=reference[0].copy()
    state=initial.copy()
    baseline=propagate(state,seconds)
    current=baseline
    trace=[]
    status='BOUNDED_UPDATE_LIMIT'
    for step in range(MAX_UPDATES):
        jac=sensitivity(current.dense_solution,seconds)*SCALE
        condition=float(np.linalg.cond(jac))
        if not np.isfinite(condition) or condition>MAX_CONDITION:
            raise ValueError(f'Ill-conditioned scaled design: {condition}')
        residual=(current.states[:,:3]-reference[:,:3]).ravel()
        offset=state-initial
        solution=lsq_linear(jac,-residual,bounds=((-BOUNDS-offset)/SCALE,(BOUNDS-offset)/SCALE),
                            tol=1e-12,max_iter=30)
        if not solution.success or not np.isfinite(solution.x).all():
            raise ValueError('Bounded linear least-squares failure')
        increment=solution.x*SCALE
        if np.linalg.norm(increment[:3])<.01 and np.linalg.norm(increment[3:])<1e-5:
            status='SMALL_UPDATE'
            trace.append(dict(update=step+1,condition=condition,increment=increment.tolist(),
                              accepted=False,evaluated=False,reason=status))
            break
        candidate=propagate(state+increment,seconds)
        before,after=position_rms(current.states,reference),position_rms(candidate.states,reference)
        trace.append(dict(update=step+1,condition=condition,increment=increment.tolist(),
                          before_m=before,candidate_m=after,accepted=after<before,evaluated=True,
                          linear_solver_status=solution.status,linear_solver_iterations=solution.nit))
        if after>=before:
            status='NO_FURTHER_HISTORICAL_DECREASE'
            break
        state+=increment
        current=candidate
    if current is baseline:
        raise ValueError('No history-improving adaptation')
    return state,baseline,current,trace,status
