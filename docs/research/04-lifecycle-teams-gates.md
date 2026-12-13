# Research note 4: ASIC lifecycle, teams, gates and standards

Researched 13 December 2026 for the stages, roles and gates in [PLAN.md](../PLAN.md).

Source tags [Sn] refer to the list at the end. Numbers marked **(typ.)** are common industry rules of thumb that no fetched source confirmed. They are configurable defaults, not standards.

## 1. Stages from concept to production

Each stage lists entry criteria (E), activities and artifacts (A), exit criteria (X) and typical tools (T).

1. **Market, concept and business case.**
    - E: customer or market signal.
    - A: TAM/SAM; target workloads; TOPS/W, $/TOPS and latency targets; node and package choice; NRE model comparing MPW and full mask. Produces the business case and a draft MRD.
    - X: concept gate.
    - T: PLM/SLcM phase-gate flow [S27].
2. **Competitor analysis.**
    - A: MLPerf and datasheet benchmarking, positioning matrix, KPI gap analysis.
    - X: differentiation written into the MRD.
3. **Requirements (MRD/PRD to system spec).**
    - A: PRD covering PPA, interfaces, software support, safety and security. Unique, verifiable, traceable IDs per ISO/IEC/IEEE 29148 [S18].
    - X: spec freeze with a traceability matrix.
    - T: Jama, Polarion, DOORS [S27].
4. **Architecture and performance modeling.**
    - A: workload characterisation, roofline, cycle-approximate models of the MAC array, SRAM, NoC and DRAM; dataflow; HW/SW partition; power model (IEEE 2416 [S17]).
    - X: KPIs met on reference networks with margin.
    - T: Platform Architect, SystemC/TLM, gem5, Timeloop/Accelergy.
5. **Micro-architecture.**
    - A: block specs, register maps, interfaces, clock/reset/power domains, UPF [S15], block budgets.
    - X: features final, registers defined, ports frozen (OpenTitan D1 [S2]).
6. **RTL design and IP integration.**
    - A: RTL, third-party IP, lint, CDC/RDC, SDC, UPF, IP-XACT.
    - X: RTL freeze: lint and CDC clean, waivers reviewed, features complete (OpenTitan D2/D3 [S2]; [S3]).
    - T: SpyGlass, Questa CDC, VCS/Xcelium/Questa; Verilator, Yosys, Verible.
7. **Functional verification.**
    - A: testplan, UVM [S16], formal, emulation and FPGA [S22], coverage closure.
    - X (OpenTitan [S2]):
        - V2: ≥90% code and functional coverage; >90% of nightly seeds pass.
        - V3: 100% coverage with waivers; all tests pass on all seeds; all bugs closed.
        - Formal V3: 100% proven, 100% cone-of-influence coverage.
    - T: VCS, Xcelium, Questa, JasperGold, VC Formal, ZeBu, Palladium, Veloce; cocotb, SymbiYosys.
8. **DFT.**
    - A: scan and compression; ATPG for stuck-at, transition and cell-aware faults [S8]; MBIST with repair; LBIST; IEEE 1149.1, 1500 and 1687 access [S9]; STIL patterns.
    - X: coverage meets the DPPM target. **(typ.)** ≥99% stuck-at and ≥90–97% transition.
    - T: Tessent, TestMAX, Modus.
9. **Synthesis and LEC.**
    - A: synthesis with SDC and UPF. LEC after synthesis, DFT insertion and every ECO [S23].
    - X: netlist freeze: LEC clean; every exception reviewed [S3].
    - T: Fusion Compiler/DC, Genus, Formality, Conformal; Yosys, eqy.
10. **Physical design (PnR).**
    - A: floorplan, IO, PDN, macro placement, placement, CTS, routing, antenna repair, fill [S1].
    - T: Fusion Compiler, Innovus; OpenROAD/ORFS and LibreLane on SKY130, GF180, IHP SG13G2, ASAP7 [S1][S25].
11. **Timing closure and STA signoff.**
    - A: MCMM; AOCV/POCV; signal integrity; physically aware ECO [S5].
    - X: WNS ≥ 0 and TNS = 0 for setup and hold in every corner; no max-transition or max-cap violations [S30].
    - T: PrimeTime, Tempus; OpenSTA.
12. **Power, IR drop and EM signoff.**
    - A: static and dynamic IR drop; EM; inrush; package-aware analysis [S6].
    - X: **(typ.)** dynamic IR drop ≤5–10% of VDD; EM = 0.
    - T: Voltus, RedHawk-SC, PrimePower; OpenROAD PDNSim.
13. **Physical verification.**
    - A: DRC with the foundry deck [S7]; LVS; ERC; antenna; density and fill; DFM [S3].
    - X: DRC = 0 and LVS clean; every waiver approved and documented [S3][S4].
    - T: Calibre, IC Validator, Pegasus; KLayout, Magic, Netgen.
14. **Tapeout.**
    - A: GDSII/OASIS release [S27]. Check layer map, IP versions, fill, seal ring and test structures; record a SHA-256 checksum [S3]. Foundry dry run [S31]. The foundry needs a DRC-clean hierarchical GDS [S29].
    - MPW shares a mask set and can cut prototyping cost by up to 90% [S10]. Open routes include IHP, and wafer.space (GF180) since Efabless shut down [S25][S26].
    - X: tapeout readiness review go/no-go [S3].
15. **Mask and fab.** OPC, masks, fab and wafer probe, done by the foundry [S27].
16. **Packaging, SI/PI and thermal.**
    - A: substrate and interposer design, SI/PI, thermal analysis [S24].
    - T: Allegro X, Sigrity, Celsius; Xpedition, HyperLynx.
17. **ATE and production test.**
    - A: test program, wafer sort, final test, system-level test, adaptive binning [S20][S21]. Test historically costs about 2–2.5% of manufacturing cost [S20].
    - T: Advantest V93000, Teradyne UltraFLEX.
18. **Post-silicon bring-up and validation.**
    - A: power-on; pre-silicon tests rerun as smoke tests; real traffic; on-chip instruments [S19].
    - X: no showstoppers; errata published.
19. **Characterization.**
    - A: shmoo across temperature and corner lots; margin testing at about ±10% [S21].
    - X: datasheet limits and guardbands set.
20. **Reliability qualification.**
    - A: JESD47 stresses: HTOL (JESD22-A108), temperature cycling (A104), THB/BHAST (A110), uHAST (A118), HTSL (A103), ESD HBM/CDM (C101) [S11]; latch-up per JESD78.
    - Automotive: AEC-Q100 grades 0–3 [S12]. ISO 26262 SPFM ≥90/97/99% and LFM ≥60/80/90% for ASIL B/C/D [S13].
21. **Production ramp.**
    - A: yield learning, volume scan diagnosis [S8], PCN process.
    - X: yield, DPPM and Cpk targets met.
22. **Software, SDK and compiler.**
    - Runs in parallel from stage 4: graph compiler co-tuned with the performance model; drivers brought up on virtual prototypes, emulation and FPGA [S22]. OpenTitan requires software sign-off as part of hardware sign-off [S2].

## 2. Teams and responsibilities

- **Product management and marketing:** MRD/PRD, pricing, competitive analysis, customers.
- **Program management:** schedule, gates, risk register, dependencies.
- **Systems and architecture:** system spec, PPA budget, HW/SW partition, architecture reviews.
- **Performance modeling:** workload models, design-space exploration, model-to-silicon correlation.
- **ML compiler and runtime:** compiler, kernels, drivers, SDK, MLPerf.
- **RTL design:** micro-architecture, RTL, lint/CDC, IP integration, UPF.
- **Design verification:** testplans, UVM, coverage closure, bug triage.
- **Formal verification:** property proofs, connectivity, sequential equivalence.
- **Emulation and prototyping:** builds, software bring-up platforms.
- **DFT:** scan, ATPG, MBIST, IJTAG, patterns to ATE.
- **Physical design:** synthesis, floorplan, PnR, ECOs, LEC.
- **STA:** constraints, MCMM/POCV signoff, ECO generation.
- **Power and IR/EM:** estimation, PDN, signoff.
- **Physical verification:** DRC/LVS/ERC/DFM, waivers, fill.
- **Analog and mixed-signal:** PLL, LDO, PVT sensors, LPDDR/PCIe PHY integration.
- **Packaging and SI/PI:** substrate and interposer, SI/PI, thermal, OSAT.
- **CAD and EDA infrastructure:** flows, licences, compute, CI, PDK and IP management.
- **Security:** threat model, root of trust, countermeasure verification (OpenTitan D2S/V2S [S2]).
- **Functional safety:** safety plan, FMEDA, SPFM/LFM, safety manual [S13][S14].
- **Test engineering:** test programs, probe cards, load boards, yield, test cost.
- **Post-silicon validation:** bring-up, boards, debug, errata.
- **Reliability and quality:** qualification plans, stress tests, failure analysis, PCN.
- **Foundry and OSAT operations:** shuttle booking, tapeout logistics, wafer starts, supply chain.
- **Technical writing:** datasheet, reference manual, errata, SDK docs.

## 3. Gate reviews

1. **Concept / business review:** market, ROI, NRE, rough PPA.
2. **Architecture review:** model meets KPIs; risks; IP make-or-buy.
3. **Spec freeze:** PRD and spec baselined; traceability; change control starts.
4. **Micro-architecture review:** block specs, registers and ports frozen [S2].
5. **RTL freeze:** features complete; lint and CDC clean [S2].
6. **Verification complete:** V3 coverage; no open high-priority bugs [S2].
7. **Netlist freeze:** LEC clean, constraints signed off, DFT coverage met [S3].
8. **Tapeout readiness review:** STA, IR/EM, DRC and LVS clean; waivers approved; GDS checksum; go/no-go [S3].
9. **Post-silicon readiness:** boards, ATE program, lab and software ready [S19].
10. **Engineering sample release:** bring-up passed; errata known.
11. **Qualification complete:** JEDEC/AEC stresses passed [S11][S12].
12. **Production release:** yield and DPPM met; datasheet final.

## 4. Standards

| Standard | Purpose |
| --- | --- |
| IEEE 1800 | SystemVerilog |
| IEEE 1800.2 | UVM [S16] |
| IEEE 1801 | UPF power intent [S15] |
| IEEE 2416 | Parameterised power models [S17] |
| IEEE 1149.1 | JTAG boundary scan [S9] |
| IEEE 1500 | Embedded-core test wrappers [S9] |
| IEEE 1687 | IJTAG instrument access [S9] |
| IEEE 1838 | 3D / multi-die test access [S8] |
| IEEE 1685 | IP-XACT |
| IEEE 1450 | STIL test patterns |
| JEDEC JESD47 | Stress-test qualification framework [S11] |
| JESD22-A10x / C101 | Stress and ESD test methods [S11] |
| JESD78 | Latch-up |
| ANSI/ESDA/JEDEC JS-001/002 | ESD HBM and CDM |
| AEC-Q100 | Automotive IC qualification [S12] |
| ISO 26262 (Part 11) | Functional safety for semiconductors [S13][S14] |
| ISO/SAE 21434 | Automotive cybersecurity |
| ISO/IEC/IEEE 29148 | Requirements engineering [S18] |
| ISO/IEC/IEEE 15288, 12207 | System and software life cycles [S18] |

## Gaps

- No primary JEDEC, AEC or IEEE 1500 text was fetched, so sample sizes, durations and pass criteria are not given here.
- IR-drop and ATPG thresholds are marked (typ.).
- ISO's site restricts using its content in AI prompts, so only public abstracts were used.
- Jobview procedures are foundry-confidential.

## Sources

- [S1] https://openroad.readthedocs.io/en/latest/main/README.html
- [S2] https://opensecura.googlesource.com/3p/lowrisc/opentitan/+/303543449838578c1e95b3ef6ef7afdef411142d/doc/project_governance/development_stages.md
- [S3] https://embeddedcomputing.com/technology/processing/chips-and-socs/tape-out-readiness-checklist-engineering-decisions-that-prevent-costly-respins
- [S4] https://synopsys.com/articles/guidelines-for-integration.html
- [S5] https://synopsys.com/implementation-and-signoff/signoff/primetime.html
- [S6] https://www.cadence.com/en_US/home/tools/digital-design-and-signoff/silicon-signoff/voltus-ic-power-integrity-solution.html
- [S7] https://blogs.sw.siemens.com/calibre/2025/10/30/design-rule-checking-guide
- [S8] https://blogs.sw.siemens.com/tessent/2023/10/31/ensure-ic-quality-with-tessent/
- [S9] https://blogs.sw.siemens.com/tessent/?p=2010
- [S10] https://www.tsmc.com/english/dedicatedFoundry/services/cybershuttle
- [S11] https://www.ti.com/quality-reliability/reliability/testing.html
- [S12] https://community.infineon.com/t5/Knowledge-Base-Articles/Meaning-of-AEC-Q100-KBA220733/ta-p/248018
- [S13] https://semiengineering.com/knowledge_centers/automotive/iso-26262/
- [S14] https://www.iso.org/standard/69604.html
- [S15] https://standards.ieee.org/standard/1801-2024.html
- [S16] https://standards.ieee.org/ieee/1800.2/7567/
- [S17] https://standards.ieee.org/ieee/2416/10160
- [S18] https://www.iso.org/standard/72089.html
- [S19] https://semiengineering.com/transforming-silicon-bring-up
- [S20] https://semiengineering.com/customizing-ic-test-improve-yield-and-reliability
- [S21] https://www.design-reuse.com/article/61165-understanding-shmoo-plots-and-various-terminology-of-testers
- [S22] https://synopsys.com/verification/emulation-prototyping/prototyping.html
- [S23] https://www.synopsys.com/glossary/what-is-equivalence-checking.html
- [S24] https://www.cadence.com/en_US/home/resources/white-papers/accelerating-advanced-ic-package-design.html
- [S25] https://www.github.com/IHP-GmbH/IHP-Open-PDK
- [S26] https://tinytapeout.com/news/wafer-space-partnership/
- [S27] https://blogs.sw.siemens.com/wp-content/uploads/sites/25/2025/10/Siemens-SW-Accelerated-semiconductor-lifecycle-management-WP-86492-D3.pdf
- [S28] https://eng.auburn.edu/~nelsovp/courses/elec5250_6250/slides/Test_ATPG.pdf
- [S29] https://foss-eda-tools.googlesource.com/gf180mcu-pdk/+/0cba32596b0dbc82f53d16b4d1adfebd1ecf9eb3/docs/physical_verification/design_manual/drm_06.rst
- [S30] https://anysilicon.com/the-ultimate-signoff-tapeout-checklist/
- [S31] https://community.cadence.com/cadence_blogs_8/b/di/posts/tapeout
