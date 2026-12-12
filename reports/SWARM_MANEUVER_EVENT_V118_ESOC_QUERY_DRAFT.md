# Draft to ESA Swarm Flight Control, Flight Dynamics and Product Support

**Subject**
Swarm-A, 21 July 2026, request for maneuver event record and versioned platform field definitions

Dear Swarm Flight Control, Flight Dynamics and Product Support teams,

We are assessing a historical Swarm-A (L47, NORAD 39452) orbit prediction at 2026-07-21 06:00:02 UTC. The archived pre-origin TLE and ESA precise orbit products diverge during the preceding two hours. We would like to verify the event from mission records before modelling any maneuver or selecting an initial state.

For identification, the 0602 SC_ADYN product records nonzero nominal force primarily between 04:20:02.756 and 05:52:54.757 UTC, with four additional observations close to 06:00 UTC. STRAATT 0602 reports raw Maneuver_Id 2 from 03:49:19 to 06:15:14 UTC and references SW_OPER_AUXAORBMAN_20140115T115151_20260731T060336_0732. We have treated these as product observations.

1. Was an orbital maneuver or a thruster-related spacecraft operation executed in this period? If there were several events, please identify each official event ID, event type, execution status and spacecraft involved.
2. Could you provide the commanded and executed time intervals, with their native time systems and any verified UTC mapping? We would also appreciate any recorded pauses, cancellation or completion indicators.
3. Are a calibrated actual thrust vector history, executed impulse or measured delta-v available, with uncertainties? Which thruster identifiers, coordinate axes, sign conventions, attitude transformations and vehicle mass apply?
4. What does Maneuver_Id 2 encode in STRAATT 0602? Which release of the Level 0 specification SW.IF.EAD.GS.00017 (AD05), or other versioned dictionary, defines it? Does it identify an event, a type, or a processing state?
5. For SC_ADYN 0602, could you confirm the reference frame and calibration of f_thr, and how it relates to the dt_thr on-time, commanded force and actual force? Are there validity flags or timing corrections relevant to the nonzero records?
6. Is AUXAORBMAN 0732 the complete event source used for these data? Could you share the exact archive and schema, or a shareable event or orbit-change record covering the specified date?
7. Is there a separately validated pre- or post-event six-dimensional orbit state for this window, with physical reference point, terrestrial frame realization, availability timestamp and uncertainty?

We will use any supplied product definitions to verify the data provenance and to decide whether a historical short-arc reconstruction is justified. A versioned record or UTC cross-reference would be especially useful.

Best regards,

Swarm orbit assessment team

Draft only. No message sent.
