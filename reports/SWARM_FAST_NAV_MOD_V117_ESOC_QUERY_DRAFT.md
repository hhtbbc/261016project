# Draft to ESA/ESOC

**Subject**
Swarm-A GPSxNAV and FAST MOD 0602 six-dimensional reference-frame and reference-point definitions

Dear Swarm Flight Dynamics and Product Support team,

We are assessing whether the following Swarm-A products can supply an initial position and velocity for historical orbit propagation. Both files contain 1 Hz SP3-c position and velocity records in GPS time.

- GPSxNAV 0602, header frame ITRF, file `SW_FAST_GPSANAV_1B_20261210T192821_20261211T032421_0602.ZIP`
- FAST MOD 0602, header frame IGS08, file `SW_FAST_MODA_SC_1B_20261210T192821_20261211T032421_0602.ZIP`

Could you please share the applicable versioned product definitions or answer these product-specific questions?

1. Which ITRF realization and reference epoch apply to GPSxNAV 0602 P/V? Which IGS08 realization and reference epoch apply to FAST MOD 0602 P/V? Does either file use a header label that differs from the realized frame?
2. Which physical point does each product describe, such as the spacecraft center of mass, antenna reference point or antenna phase center? Is a GNSS antenna phase center to center-of-mass correction already applied to either product?
3. If a reference-point correction is required, where can users obtain the body-frame offset vector, its time dependence, the attitude convention and the offset-rate term for velocity? Which auxiliary products and versions supply those quantities?
4. What are the official position and velocity transformation equations, units and parameters to the applicable IGc20/ITRF2020-aligned frame? Do the parameters contain time rates? Which reference epoch and rotation convention should users apply?
5. Could you provide a reproducible six-dimensional example at one native GPS epoch, with product P/V, the specified target-frame/reference-point P/V, and the auxiliary inputs needed to reproduce both position and velocity?
6. How can users verify the official generation time and the earliest actual distribution time for a particular file? Is a historical delivery log or versioned publication timestamp available? We have header creation times and catalogue modification times for the sample files and would like to understand their specific meanings.
7. Which GNSS observations and auxiliary inputs are shared by GPSxNAV, FAST MOD and final SP3COM? Are any solutions linked through a common processing stage, orbit prior or state estimate?

A worked example would let us validate the complete transformation without fitting offsets to a reference orbit. Thank you for any product documentation or data-service guidance you can share.

Best regards,
Swarm orbit assessment team

Draft only. No message sent.
