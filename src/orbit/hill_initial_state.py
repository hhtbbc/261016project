"""Circular Hill initial-state transition in instantaneous RAC coordinates."""
import numpy as np


def hill_initial_transition(seconds, mean_motion):
    """Map inertial P/V differences expressed in local RAC at t0 to RAC at t."""
    if not np.isfinite(mean_motion) or mean_motion<=0 or not np.isfinite(seconds):
        raise ValueError('Finite elapsed time and positive mean motion required')
    n = mean_motion
    angle = n*seconds
    s, c = np.sin(angle), np.cos(angle)
    rotating = np.array([
        [4-3*c,0,0,s/n,2*(1-c)/n,0],
        [6*(s-angle),1,0,-2*(1-c)/n,(4*s-3*angle)/n,0],
        [0,0,c,0,0,s/n],
        [3*n*s,0,0,c,2*s,0],
        [6*n*(c-1),0,0,-2*s,4*c-3,0],
        [0,0,-n*s,0,0,c],
    ])
    # Convert rotating-coordinate derivatives to inertial velocity components,
    # and inverse-convert the supplied velocity at the starting epoch.
    omega_cross = np.array([[0,-n,0],[n,0,0],[0,0,0]])
    to_inertial = np.eye(6)
    from_inertial = np.eye(6)
    to_inertial[3:,:3] = omega_cross
    from_inertial[3:,:3] = -omega_cross
    return to_inertial @ rotating @ from_inertial
