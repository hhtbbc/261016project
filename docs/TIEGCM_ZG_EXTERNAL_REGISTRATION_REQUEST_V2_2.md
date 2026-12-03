# TIE-GCM 2.0 external geometric height · inquiry V2.2

Status: MANUAL_REVIEW_REQUIRED / NOT SENT. Recipient: [verified current NCAR/HAO channel]. Sender: [Name, affiliation, email]. The 2.0 [contact page](https://www.hao.ucar.edu/modeling/tgcm/tiegcm2.0/userguide/html/contact.html) describes a moderated list. The Mailman route returned HTTP 403 in this check. V2 and V2.1 are retained. Current posting address and policy need manual confirmation.

## English draft

Subject: TIE-GCM 2.0 native latitude and ZG registration to external spacecraft coordinates

Dear TIE-GCM maintainers,

We are preparing a reproducible along-track comparison of Swarm-A neutral mass density against TIE-GCM 2.0 on its 5° geographic grid. Our reference orbit includes an explicit terrestrial frame, time system and center-of-mass reference point. We would appreciate clarification of the model coordinate registration.

1. Is native geographic latitude strictly geodetic in the neutral dynamical grid? If so, which ellipsoid and frame apply, and which longitude and vertical direction conventions are assumed?
2. Which external physical surface, if any, defines ZG=0? What datum is inherited by the default zbound and the dynamic z_lbc with tidal forcing?
3. Is there an official version-appropriate transform from terrestrial XYZ to native longitude, latitude and ZG? What model state, UTC, frame, boundary or gravity inputs are required?
4. Could you provide a worked along-track example or independently checkable control data with UTC, external XYZ and frame, native coordinates, version/configuration, applicability and uncertainty?

We can provide a compact configuration summary. Thank you for your guidance.

[Name / Affiliation]

## Question-to-evidence matrix

| Question | Current evidence | Needed |
|---|---|---|
| Latitude, longitude and axis | Native centers and apex interface verified | Dynamics convention, vertical axis, ellipsoid and frame |
| ZG zero and lower boundary | Bottom ZG inherits Z and z_lbc | External zero and tidal boundary reference |
| XYZ mapping | Native geometric interpolation tools | Supported transform with time/frame and model-state inputs |
| Validation uncertainty | COM and SLR constrain the spacecraft | Independent native/external control pairs and uncertainty |

Use only [sanitized attachment](../experiments/thermosphere_slr_zg_reference_v86/zg_v2_2_public_attachment.md). Before sending, manually verify the route and posting policy, fill sender placeholders, confirm configuration and file contents, and review for private identifiers. No original data or unsolicited automated contact.
