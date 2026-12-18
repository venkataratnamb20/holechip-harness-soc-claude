---
name: architecture-research
description: Use when S4 starts and the architecture must be chosen from the state of the art - surveying published and shipping NPU and accelerator architectures (ISCA, MICRO, HPCA, ASPLOS, ISSCC, VLSI, Hot Chips, arXiv, open-source designs, datasheets) and the techniques they use - when docs/architecture-and-plan/architecture/sota-survey.md is created or edited, when /soc:arch-research runs, or when someone asks what existing designs do, which dataflow or non-GEMM approach others use, or how far published designs are from our targets.
when_to_use: Trigger phrases include "state of the art", "survey", "related work", "reference architectures", "what do other NPUs do", "Gemmini", "NVDLA", "TPU", "Eyeriss", "Hot Chips", "ISSCC".
paths:
  - docs/architecture-and-plan/architecture/sota-survey.md
---

# State-of-the-art architecture survey (S4)

## Purpose

Survey what has been built and published before choosing an architecture, so the selection starts from proven designs and named techniques rather than from a blank page. The survey records each reference architecture with its documented parameters, the techniques it uses, and how close each comes to the frozen specification. Every claim is pinned in the source pack (`npu-source`) and cited with its page. Owner: `architecture-researcher`; the chief architect builds the candidates from it (contract §8, S4 note "research-led").

**Other SoCs:** survey the SoC class instead (secure microcontrollers, crypto engines, DSPs, sensor hubs); the tables keep their columns, with Dataflow `scalar` or `vector` and Peak TOPS `n/a` where it does not apply.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `profile`, `pilot`, `pdk`, `as_of`, `business_model`.
- Frozen, read only: `docs/product-research/requirements/srs.md`, `docs/product-research/requirements/target-spec-sheet.md`, `docs/product-research/concept/mrd.md` (differentiators), and the S2 documents `docs/product-research/competition/competitors.md`, `benchmarks.md` and `competitive-brief.md`. Every `COMP-` row of the Competitor table must be covered by the survey (procedure step 6).
- `docs/research/sources/sources.toml`: the project's source pack.
- `${CLAUDE_SKILL_DIR}/references/where-to-look.md`: venues, open-source designs and datasheet sources, and what to extract from each.
- `${CLAUDE_SKILL_DIR}/templates/sota-survey.md`.

## Outputs

`docs/architecture-and-plan/architecture/sota-survey.md`, document `{{DOC_PREFIX}}-AP-SOTA-SURVEY`, Owner `architecture-researcher`, with two machine tables (contract §4.1):

```text
| ID | Architecture | Organisation | Year | Kind | Dataflow | Compute | Precision | On-chip memory | Non-GEMM support | Peak TOPS | TOPS/W | Process | Source | Confidence |
| ID | Technique | Category | Benefit | Cost | Evidence | Refs |
```

| Column | Rule |
| --- | --- |
| `ID` | `REF-<slug>` (references), `TECH-NN` (techniques), unique |
| `Year` | Four digits, not after the year of S4's as-of date (`npu-state as-of S4`: the stage's own date when one is recorded, else the project's `as_of`); the year the design was published, not the date you fetched it |
| `Kind` | `ASIC`, `IP`, `open-source`, `research` or `FPGA` |
| `Dataflow` | `weight-stationary`, `output-stationary`, `input-stationary`, `row-stationary`, `vector`, `scalar`, `configurable` (an array that runs several dataflows, such as Gemmini's weight- and output-stationary modes: name them in Compute) or `other` |
| `Peak TOPS`, `TOPS/W` | A number the source states, or `n/a`; never 0 for unknown, never a value you derived |
| `Source`, `Evidence` | `[S#]` listed under `## Sources` (with the source-pack name and page) or a URL |
| `Confidence` | `High` (primary source, explicit), `Medium` (secondary or partly inferred), `Low` (estimate) |
| `Category` | `dataflow`, `numerics`, `sparsity`, `memory`, `non-gemm`, `interconnect`, `scheduling`, `power` or `other` |
| `Refs` | `REF-` IDs of the references that use the technique |

At least six references (G3 param `min_references`) with at least two distinct dataflows, and at least one technique. The document also has a gap-to-specification section, findings for the candidates, `## Competitor coverage`, `## Sources`, `## Assumptions` and `## Revision history`.

`## Competitor coverage` accounts for every S2 competitor: each `COMP-` ID is cited in a REF row (its Source cell or a text cell) or listed in this section on a line that says what is known of its architecture and from where, or why it is a gap (for example "no paper, talk or datasheet discloses its dataflow"). Cite the S2 row IDs (`COMP-`, `BM-`) and the REF row it maps to; add no number without a tag.

## Procedure

1. **Frame the question.** Run `npu-state show --json`. From the SRS and the MRD differentiators, write down what the architecture must achieve (the workload class, the throughput and energy targets, the number formats, the non-GEMM operators, the interface and the area envelope) and the as-of date. This decides what counts as relevant.
2. **Search where architectures are published.** Follow `${CLAUDE_SKILL_DIR}/references/where-to-look.md`: conference papers (ISCA, MICRO, HPCA, ASPLOS, DAC), chip papers (ISSCC, VLSI Symposium, JSSC), Hot Chips talks, arXiv, open-source designs (Gemmini, NVDLA, VTA, Coral NPU, and others the topic needs) and vendor datasheets. Prefer primary sources: the paper, the repository's configuration file, the datasheet.
3. **Pin every source.** `npu-source fetch <url>` (or `npu-source add <file> --url <url>` for a file saved from a browser; MCP: `mcp__plugin_npu_sources__fetch`, `mcp__plugin_npu_sources__add`). Find the values with `npu-source find "<pattern>"` (MCP: `mcp__plugin_npu_sources__find`) and read the page with `npu-source text <name> --pages N` (MCP: `mcp__plugin_npu_sources__read`). Never install software to read a PDF; if a site refuses the download, follow the source-pack guidance in the `pdf-reading` skill. Open-source designs pin best from a dated commit (`git clone` route in `${CLAUDE_SKILL_DIR}/references/where-to-look.md` §6), which also shows the file existed on or before `as_of`. Give every pin its document's own date with `--published` (`YYYY`, `YYYY-MM`, `YYYY-MM-DD`, or `undated` for a page that carries none): `npu-source check` prints a `note:` for each undated source and each one published after the as-of date, and the reviewer reads those notes for G3-H2. When the session's network policy refused a host and the user cannot save the file yet, cite the source by URL in `## Sources` marked "not pinned: download refused <date>", give its rows at most `Medium` confidence, and list it under the gaps so it is pinned with `npu-source add` before the gate.
4. **Extract one row per reference architecture.** Copy only what the source states, with its page in `## Sources`: compute organisation and MAC count, dataflow, precision, on-chip memory, non-GEMM support, published peak TOPS and TOPS/W, process. Unknown values are `n/a`; a value you computed (two operations per MAC times a clock) goes in prose with an `[A#]` assumption, never in the Peak TOPS column. Respect `as_of`: a design published after it is out of scope.
5. **Cover the space.** At least six references, at least two dataflows, and at least one design for each non-GEMM approach the SRS cares about (none, fixed-function engines, programmable vector unit). Include the open-source designs a pilot could reuse.
6. **Cover the S2 competitors.** The market products of S2 are the designs the chip must beat, so the survey cannot skip them. For each `COMP-` row of `competitors.md`, look for an architecture disclosure (ISSCC or Hot Chips paper, a vendor architecture white paper, a datasheet block diagram). Disclosed: add a REF row and cite the `COMP-` ID in its Source or Compute cell. Not disclosed: list it under `## Competitor coverage` with what S2 already recorded (the `COMP-` and `BM-` rows, the competitive brief) and why it is a gap. A gap is "searched, not disclosed" with where you looked; "not read", "not opened" or "time ran out" on a source that exists is unfinished work, not a gap: read it, or hand the open item to the user before the gate. A competitor whose architecture is disclosed but not surveyed is a G3-H1 finding, and the reviewer judges the depth.
7. **Catalogue the techniques.** One `TECH-` row per architectural technique that could serve a requirement (dataflow, numerics, sparsity, memory and compression, non-GEMM support, interconnect, scheduling, power management), with its benefit, its cost, its evidence and the `REF-` rows that use it. A technique no surveyed architecture uses needs a reference row first.
8. **Compare with the specification.** For each key requirement, name the closest reference, what it shows, and the gap. A gap no reference closes is either a differentiator or a risk; say which.
9. **Write the findings for the candidates.** Two to five bullets the chief architect can act on: which references and techniques to build candidates from, and which combinations to rule out.
10. **Write the document** from `${CLAUDE_SKILL_DIR}/templates/sota-survey.md`: control table (Document `{{DOC_PREFIX}}-AP-SOTA-SURVEY`, Version `0.1`, Status `Draft`, today, Owner `architecture-researcher`), the tables, gaps, findings, competitor coverage, sources with pack names and pages, assumptions, revision history.

## Quality checks

```bash
npu-source check
npu-trace validate docs/architecture-and-plan/architecture/sota-survey.md
npu-trace evidence docs/architecture-and-plan/architecture/sota-survey.md
npu-gate check G3
```

- `npu-source check` exits 1 when a pinned file is missing or changed; restore it with the command it prints.
- G3 `sota_survey_valid`: at least `min_references` sourced rows, two or more dataflows, years not after S4's as-of date, every technique's Refs defined, every `[S#]` listed under `## Sources`, and every `COMP-` of the S2 Competitor table cited in a REF row or noted under `## Competitor coverage`. Its detail warns about REF rows whose sources are only URLs that no source-pack entry pins (not by name, not by URL): `npu-source check` is green for those rows because it never saw them, so pin them before the gate or say why they cannot be.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row. Cite another document by its document ID or a row ID, not by version.
- **Zero for unknown.** A 0 in Peak TOPS reads as a measured zero; write `n/a`.
- **Derived numbers in the table.** A peak you computed from MACs and a clock is not what the source says; keep it in prose with an assumption.
- **Marketing pages as primary sources.** Prefer the paper, the configuration file or the datasheet; give a blog-only value `Medium` or `Low` confidence.
- **Hindsight.** In as-of mode, a design or a number published after `as_of` is out of scope, even if it is better.
- **Branch URLs as pins.** A file fetched from `main` or `master` today cannot show what the design looked like on `as_of`; pin it from a commit dated on or before it.
- **A survey of products, not architectures.** S2 already compared products on the market; S4 needs how designs are built. That is no reason to drop the S2 competitors: survey the ones that disclose their architecture and name the rest as gaps.
- **Unpinned key papers.** A REF row that rests only on an unpinned URL is not reproducible evidence; the survey check warns about it even when `npu-source check` passes.
- **Pins without a publication date.** An undated pin cannot show it was published on or before the as-of date; `npu-source check` notes it and G3-H2 fails on a key source left that way.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` (S4 note, §3 `REF-` and `TECH-` IDs, §4.1 Reference-architecture and Technique tables, §6 `sota_survey_valid`).
- V. Sze, Y.-H. Chen, T.-J. Yang and J. Emer, "Efficient processing of deep neural networks: a tutorial and survey", Proc. IEEE 2017: https://arxiv.org/abs/1703.09039
- Where to look, with links: `${CLAUDE_SKILL_DIR}/references/where-to-look.md`
