# Draft for review · ESA Swarm product definitions

We have the two MODA_SC_1B 0504 deliveries for 21 June 2021 and 21 June 2022, including SP3, HDR and EEF.

1. What spacecraft point do these specific 0504 NAPEOS states represent? Are they already at the centre of mass?
2. Which GNSS PCO/PCV model, attitude rotation and spacecraft macro-model/version were used to relate the GNSS antenna and reported state? Is there a 0504 processing change note?
3. What IGS08 realization, reference epoch, tide convention and Earth-orientation products apply to the delivered positions?
4. Which exact ellipsoid, terrestrial frame and spacecraft reference point define the 0301 DNSAPOD Height_GD, Latitude_GD and Longitude_GD? Are they direct conversions of the matching 0504 positions, or are smoothing, interpolation or reference-point corrections used?
5. Which SP3ACOM and SP3AVAL releases should be paired for these dates? Which validation fields are GNSS fit diagnostics and which use independent data such as SLR?
6. Which upstream accelerometer, POD calibration bands and force models are shared by DNSAPOD and DNSAACC? Does Swarm-A DNSAACC/TDAAVAL exist for either target date outside the current public catalogue, and which release-specific quality flags and bandwidth should be used?
