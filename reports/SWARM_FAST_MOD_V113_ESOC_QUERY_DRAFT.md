# Draft to ESA/ESOC

**Subject**
Swarm-A FAST MOD 0602 output reference point and terrestrial frame

Dear Swarm Flight Dynamics and Product Support team,

We are evaluating the use of the Swarm-A FAST medium-accuracy orbit product as an initial state for a six-hour propagation study. Our reference file is `SW_FAST_MODA_SC_1B_20260620T203121_20260621T040721_0602.ZIP`. Its SP3-c header identifies GPS time, the IGS08 frame and the NAPEOS BAHN determination chain. The comments include `PCV:IGS08_1663` and `ORB:CoN CLK:CoN`.

Could you please point us to the product-specific definition for these items?

1. What physical point do the output position and velocity describe? Does the FAST 0602 chain apply an offset from the GNSS antenna reference point or phase center to the spacecraft center of mass?
2. What does `ORB:CoN` mean in this header, and how does it relate to the output state? Which fields or versions of AUXAGPS, AUXACONSC, AUXABUS, AUXASTR and AUXAL1BPC establish the applicable reference point and offset?
3. Is IGS08 the realized terrestrial frame of the exported states, or a software label for another realized frame? Which official transformation and rates, reference epoch, and conventions should be used for an IGc20/ITRF2020-aligned comparison?
4. If a userside reference-point correction is required, which antenna or mass-center vectors and attitude conventions should be used for both the position and velocity terms? Is a test vector available?

A versioned product definition or a worked six-dimensional example would help us validate the transformation without fitting offsets to a reference orbit.

Best regards,
Swarm orbit assessment team

Draft only. No message sent.
