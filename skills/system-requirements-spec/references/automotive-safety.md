# Automotive profile: functional safety requirements

Use this file when the project state has `automotive: true`. It gives the SAF area patterns for the SRS, the Safety rows for the target spec sheet, the published ISO 26262 hardware-metric targets and AEC-Q100 temperature grades, and what the G2 check `automotive_requirements` looks for. The rows at the end are EXAMPLE rows: they show the format, not a safety analysis. Copy a figure only with its source, and re-list that source under the project document's own `## Sources` (tags are file-local).

Facts verified on 2026-12-14 from the sources at the end. The ISO page for ISO/SAE 21434 could not be read from this environment, so that standard is cited from SAE's page; ISO 26262 itself is cited through TI's summary of ISO 26262-5. If the project holds a copy of ISO 26262, check the targets against it before G2.

## 1. What G2 checks

With `automotive: true`, the G2 check `automotive_requirements` passes only when all three hold:

1. `srs.md` has at least one `REQ-SAF-NNN` row.
2. `target-spec-sheet.md` has a row in category `Safety` that names an ASIL (ASIL A to D).
3. `target-spec-sheet.md` has a row that names an AEC-Q100 grade (Grade 0 to 3); state its temperature range in the same row.

With `automotive` false or absent, the check passes with "automotive profile off"; the spec sheet then lists Safety under "Categories not covered".

## 2. SAF patterns for the SRS

Write one `shall` per row, as in every other area. Default owner: chief-architect.

| Topic | What to require | Typical verification |
| --- | --- | --- |
| Safety goals | Each safety goal of the item that the chip supports, by ID (SG-01 …). A safety goal is the top-level safety requirement that comes out of hazard analysis and risk assessment [S6]. The chip does not set the goal; it takes it from the vehicle or system supplier. | Inspection of the safety concept |
| ASIL per function | The ASIL allocated to each chip function that supports a goal (for example the inference datapath at ASIL B), and which functions are QM (no ASIL). | Inspection |
| Hardware metrics | Single-point fault metric (SPFM), latent fault metric (LFM) and the probabilistic metric for random hardware failures (PMHF) per goal, at the targets in section 3 for the ASIL. | Analysis (FMEDA) |
| FTTI | The fault tolerant time interval: the time from a fault to the violation of a safety goal [S5]. The chip's fault detection plus reaction time must fit inside the FTTI that the system gives it. | Analysis, then fault-injection Test |
| Safe states | The operating mode the chip enters on a detected fault. A safe state is an operating mode without an unreasonable level of risk [S6]; for an accelerator this is often "stop, discard the result, raise the fault output". | Test by fault injection |
| Temperature grade | The AEC-Q100 grade and its ambient range (section 4). | Test (qualification) |
| Cybersecurity (optional) | Requirements allocated to the chip by the vehicle's ISO/SAE 21434 [S4] risk assessment, such as secure boot or debug lock. Put them in SEC when they are security requirements; use SAF only for the link to a safety goal. | Inspection, Test |

## 3. ISO 26262 hardware-metric targets

From ISO 26262-5, as tabulated by TI [S1] (Table 2-1):

| ASIL | SPFM | LFM | PMHF |
| --- | --- | --- | --- |
| ASIL B | ≥90% | ≥60% | ≤100 FIT |
| ASIL C | ≥97% | ≥80% | ≤100 FIT |
| ASIL D | ≥99% | ≥90% | ≤10 FIT |

A FIT is an estimate of the number of failures in a billion cumulative hours of operation [S1]. The source lists no SPFM or LFM target for ASIL A; do not invent one.

## 4. AEC-Q100 temperature grades

| Grade | Ambient operating temperature range |
| --- | --- |
| Grade 0 | -40 °C to +150 °C |
| Grade 1 | -40 °C to +125 °C |
| Grade 2 | -40 °C to +105 °C |
| Grade 3 | -40 °C to +85 °C |

Ranges from Infineon's knowledge-base article, whose table heads them "Ambient operating temperature range" [S2]; TI's FAQ gives the same four ranges [S3]. They are ambient, not junction, temperatures: a junction-temperature spec row (category Thermal) is a separate number.

## 5. Spec-sheet rows

- Category `Safety`: one row naming the ASIL per safety-relevant function, and rows for SPFM, LFM and PMHF with the targets above as Min or Max.
- The AEC-Q100 row: Min and Max are the grade's ambient range, Conditions say "AEC-Q100 Grade N, ambient". Put it in `Safety` or `Reliability`; G2 finds it in either.
- Basis for these rows is the source tag of this file's facts, re-listed in the spec sheet's own `## Sources`.

## 6. EXAMPLE SRS rows (SAF)

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SAF-001 | [Prod] EXAMPLE: Safety goal support | The production device shall support safety goal SG-01 (no undetected corruption of inference results delivered to the host) at ASIL B [A1]. | The integrator allocates SG-01 to the accelerator (MR-011). | MR-011 | chief-architect | Must | pass: safety concept maps SG-01 to the device's safety mechanisms | Inspection | Draft |
| REQ-SAF-002 | [Prod] EXAMPLE: Hardware metrics for SG-01 | The production device shall reach a single-point fault metric of at least 90 [S1] % and a latent fault metric of at least 60 [S1] % for SG-01. | ISO 26262-5 targets for ASIL B [S1]. | MR-011 | chief-architect | Must | FMEDA: SPFM >= 90 [S1] %, LFM >= 60 [S1] % | Analysis | Draft |
| REQ-SAF-003 | [Prod] EXAMPLE: Random hardware failure rate | The production device shall keep the probabilistic metric for random hardware failures for SG-01 at or below 100 [S1] FIT. | ISO 26262-5 target for ASIL B [S1]. | MR-011 | chief-architect | Must | FMEDA: PMHF <= 100 [S1] FIT | Analysis | Draft |
| REQ-SAF-004 | [Prod] EXAMPLE: Fault reaction time | The production device shall detect a fault that could violate SG-01 and reach its safe state within 10 [A2] ms. | Must fit inside the FTTI the integrator gives for SG-01 [S5]. | MR-011 | chief-architect | Must | fault injection: detection plus reaction <= 10 [A2] ms | Test | Draft |
| REQ-SAF-005 | [Prod] EXAMPLE: Safe state | The production device shall, on a detected fault, stop inference, discard the current result and assert its fault output. | A safe state is an operating mode without an unreasonable level of risk [S6]. | MR-011 | chief-architect | Must | pass: each injected fault ends with no result delivered and the fault output asserted | Test | Draft |
| REQ-SAF-006 | [Prod] EXAMPLE: Temperature grade | The production device shall be qualified to AEC-Q100 Grade 2, -40 °C to +105 °C ambient [S2]. | Grade for cabin electronics agreed with the integrator [A3]. | MR-011 | chief-architect | Should | pass: AEC-Q100 Grade 2 qualification report | Test | Draft |
| REQ-SAF-007 | [Prod] EXAMPLE: Cybersecurity allocation | The production device shall implement the cybersecurity requirements that the vehicle's ISO/SAE 21434 [S4] risk assessment allocates to it. | Optional: only when the integrator runs ISO/SAE 21434 and allocates requirements to the chip (MR-011). | MR-011 | chief-architect | Could | pass: every allocated requirement traces to a REQ-SEC row | Inspection | Draft |

## 7. EXAMPLE spec-sheet rows (Safety)

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-030 | Safety | EXAMPLE: ASIL of the inference datapath | — | ASIL B [A1] | — | — | safety goal SG-01 | REQ-SAF-001 | [A1] | Medium |
| SPEC-031 | Safety | EXAMPLE: Single-point fault metric, SG-01 | 90 [S1] | — | — | % | FMEDA, ASIL B | REQ-SAF-002 | [S1] | Medium |
| SPEC-032 | Safety | EXAMPLE: Latent fault metric, SG-01 | 60 [S1] | — | — | % | FMEDA, ASIL B | REQ-SAF-002 | [S1] | Medium |
| SPEC-033 | Safety | EXAMPLE: PMHF, SG-01 | — | — | 100 [S1] | FIT | FMEDA, ASIL B | REQ-SAF-003 | [S1] | Medium |
| SPEC-034 | Safety | EXAMPLE: Operating temperature grade | -40 [S2] | — | 105 [S2] | °C | AEC-Q100 Grade 2, ambient [S2] | REQ-SAF-006 | [S2] | High |

## Sources

- [S1] Texas Instruments, "Understanding Functional Safety FIT Base Failure Rate Estimates per IEC 62380 and SN 29500", SLOA294A, June 2020, revised April 2024, Table 2-1 "Hardware Failure Metrics According to ISO 26262-5" and the FIT definition; accessed 2026-12-13, https://www.ti.com/lit/SLOA294
- [S2] Infineon Developer Community, "Meaning of AEC-Q100", KBA220733, Table 1 "Automotive Electronics Council Temperature Grades" (ambient operating temperature ranges); accessed 2026-12-14, https://community.infineon.com/t5/Knowledge-Base-Articles/Meaning-of-AEC-Q100-KBA220733/ta-p/248018
- [S3] Texas Instruments, "Quality, reliability & packaging FAQs: automotive and HiRel" (AEC-Q100 Grade 0 to Grade 3 ranges); accessed 2026-12-13, https://www.ti.com/support-quality/faqs/automotive-hirel-faqs.html
- [S4] SAE International, "ISO/SAE21434 Road Vehicles - Cybersecurity Engineering", issued 2021-08-31; accessed 2026-12-14, https://saemobilus.sae.org/standards/isosae21434-road-vehicles-cybersecurity-engineering
- [S5] D. Denomme, S. Hooson and J. Winkelman, "A Fault Tolerant Time Interval Process for Functional Safety Development", SAE Technical Paper 2019-01-0110, 2019 (FTTI definition in the abstract); accessed 2026-12-14, https://saemobilus.sae.org/papers/a-fault-tolerant-time-interval-process-functional-safety-development-2019-01-0110
- [S6] Microchip, ZLA2600/ZLA30x Functional Safety Manual, "Abbreviations and Definitions" (safe state, safety goal); accessed 2026-12-14, https://onlinedocs.microchip.com/oxy/GUID-19E56E84-992B-48CE-9AA5-0B6DAB59D2D6-en-US-1/GUID-926DD832-E767-48B4-B3BC-6FF3F3D0955A.html

## Assumptions

- [A1] EXAMPLE: ASIL B allocated to the inference datapath by the integrator's safety concept.
- [A2] EXAMPLE: Fault reaction time budget from the FTTI the integrator gives for SG-01, less the system's own reaction time.
- [A3] EXAMPLE: Grade 2 for a cabin-mounted module, agreed with the integrator.
