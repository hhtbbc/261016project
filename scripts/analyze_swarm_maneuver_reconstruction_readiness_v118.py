"""Evidence gate for a historical maneuver-aware reconstruction."""
import json

from acquire_swarm_aux_orbman_v118 import EX, dump, sha


REQUIRED = (
    'premaneuver_state', 'executed_event_and_interval', 'calibrated_thrust_vector',
    'thrust_reference_frame', 'attitude_transform', 'maneuver_mass',
    'thruster_calibration', 'other_forces', 'uncertainty',
)


def passes_gate(statuses):
    return all(statuses.get(name) == 'VERIFIED' for name in REQUIRED)


def main():
    sources=['acquisition.json','telemetry_alignment.json','reference_headers.json',
             'com_kin_comparison.json','sp3val_review.json']
    audit=json.loads((EX/'acquisition.json').read_text())
    assert not audit['AUXAORBMAN']['raw_file_acquired'], 'Fresh AUX evidence needs separate format admission'
    gate={
      'premaneuver_state':('UNQUALIFIED','Valid-time, released independent pre-event P/V in verified frame/point','ESA/ESOC Flight Dynamics'),
      'executed_event_and_interval':('UNKNOWN','AUXAORBMAN 0732 and AD05 mapping plus command/execution log with UTC intervals','ESA/ESOC Flight Control and Product Support'),
      'calibrated_thrust_vector':('UNKNOWN','Actual thrust vector history with units and quality descriptor','ESA/ESOC Flight Control'),
      'thrust_reference_frame':('UNKNOWN','Axes, orientation, sign and point of application for force vectors','ESA/ESOC and Swarm platform calibration'),
      'attitude_transform':('PARTIAL','0602 quaternion convention, frame, flags, timestamps and alignment with force','ESA/Swarm Product Support'),
      'maneuver_mass':('PARTIAL','SC_ADYN m_SC range measured as product field; calibration and uncertainty needed for actual impulse model','ESA/ESOC platform team'),
      'thruster_calibration':('UNKNOWN','Thruster geometry, nominal-to-actual conversion and uncertainty','ESA/ESOC platform team'),
      'other_forces':('INHERITED_HISTORICAL','Freeze V117 common numerical setup; validate omitted forces for new event arc','Project'),
      'uncertainty':('UNKNOWN','P/V covariance and actual force/time/attitude/mass uncertainty','ESA/ESOC Flight Dynamics and platform team'),
    }
    statuses={k:v[0] for k,v in gate.items()}
    allowed=passes_gate(statuses)
    dump(EX/'reconstruction_readiness.json',dict(ready=allowed,
       actual_delta_v='UNKNOWN', actual_impulse='UNKNOWN', reconstruction='NOT_RUN',
       checks={k:dict(status=v[0], required_evidence=v[1], owner=v[2]) for k,v in gate.items()},
       plan=dict(scope='Historical short arc only, up to original t0',
        R0='Common verified pre-event state and inherited numerical/physical baseline',
        R1='Same setup plus independently documented executed force history only',
        representation='Calibrated inertial acceleration from epoch-aligned force, tested attitude and mass',
        numerics='Reuse V117 exact state cache, original RK45 tolerances and max_step=15 s',
        scoring='COM/KIN position comparison after propagation; SLR only where available with independent coverage',
        estimation_from_SP3=False),
       source_SHA256={f:sha(EX/f) for f in sources}, B4='BLOCKED_59_OF_360',
       FAST='BLOCKED_FRAME_REFERENCE_POINT / BLOCKED_HIGH_QUALITY_INITIAL_STATE',
       prospective='PAUSED_PENDING_EXTERNAL_EVIDENCE'))


if __name__=='__main__':
    main()
