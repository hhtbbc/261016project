# Draft for ESA Swarm Product Support and ESOC Flight Dynamics

**Subject** — Swarm-A on 21 July 2026 — request for versioned maneuver and state evidence

Dear Swarm Product Support and Flight Dynamics teams,

We are investigating a change in the Swarm-A orbit around 04:20–06:00 UTC on 21 July 2026. Our evaluation origin is 06:00:02 UTC. The attached one-page summary identifies the relevant products, time intervals, and orbit comparison. Could you provide shareable records or point us to the official archive and applicable specifications?

1. Please identify the official archive location and format for `SW_OPER_AUXAORBMAN_20140115T115151_20260731T060336_0732`. Could you provide the exact object or a versioned extract for Swarm-A, together with its schema and checksum if available?
2. Which issue of SW.IF.EAD.GS.00017 (AD05) applies to STRAATT 0602? What is the official meaning of Maneuver_Id 2 in that issue, and how does it link to AUXAORBMAN events or execution states?
3. For each relevant event, could you provide its official ID, operational type, execution outcome, command times, and actual valve-on and valve-off intervals in the native time scale and UTC?
4. Can you provide calibrated force vectors versus time, firing-channel IDs and geometry, the force frame and sign convention, platform mass and uncertainty, and any delivered impulse or Δv with covariance or uncertainty? What do the relevant SC_ADYN validity flags signify for this period?
5. Which transform direction and quaternion convention apply to the STRAATT 0602 data? The Issue 5.27 overview and detailed definition appear to give opposite directions. Please also clarify how dt_thr and f_thr relate to commanded and executed thrust.
6. Are six-dimensional states from before and after the documented events available, preferably with covariance? For each, please include the native epoch and time scale, frame realization, physical point, availability or release metadata, and enough processing lineage to assess dependence on the COM/KIN orbit solutions. For a pre-event initial state, please indicate whether data taken after the epoch entered the solution.

Thank you for any documentation or shareable extracts you can provide.

**Public routing references** — ESA lists an Earth Observation Help Desk and user portal. The ILRS EDC ESA provider page publishes an address for the Swarm Flight Dynamics Team. [ESA EO Help Desk](https://www.esa.int/About_Us/ESRIN/User_services_and_br_EO_Help_Desk), [ESA user portal](https://myuserportal.eo.esa.int/), [EDC ESA provider record](https://edc.dgfi.tum.de/en/provider/ESA/v2/).

**Attachment** — [Swarm-A technical summary](../experiments/swarm_maneuver_external_evidence_v119/ESOC_TECHNICAL_ATTACHMENT.md)
