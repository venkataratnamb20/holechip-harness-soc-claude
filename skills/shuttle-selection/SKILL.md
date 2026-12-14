---
name: shuttle-selection
description: Use when the pilot route must be chosen or re-checked (S1 NRE costing, S12 tapeout), when someone asks which shuttle, MPW or open tapeout programme to use (Tiny Tapeout, IHP Free MPW, Europractice IHP, wafer.space, ChipFoundry or SkyWater SKY130 runs, a commercial MPW or a full-mask run), whether an FPGA prototype or no tape-out fits better, how big the die must be, what a tile, slot or mm² costs, or when the next deadline is. Estimates the die size, re-verifies programmes, deadlines and prices on their primary pages relative to the concept date, marks anything unconfirmed [unverified], scores the options with the bundled score_options.py, and writes the Shuttle options section into docs/business/nre-cost-model.md (or a "Not applicable" outcome for an FPGA or no-tape-out pilot).
argument-hint: "[pilot area in mm2, PDK or programme]"
context: fork
background: false
---

# Shuttle selection

## Purpose

Pick the route for the pilot, with a backup, from options verified for the decision date: an open shuttle or MPW run, a commercial MPW, or, when the project's pilot is an FPGA prototype or no tape-out at all, a documented "Not applicable" outcome with the FPGA board choice. Prices, deadlines and terms change every run, so this skill never trusts a stored figure without re-reading its source. The result feeds the Silicon (or Boards) lines of the NRE model in S1 and is refreshed before tapeout in S12.

When this skill runs forked it starts without the conversation, so it reads everything it needs from the files under Inputs.

**Other SoCs.** For a non-ML SoC nothing changes except the inputs: the die-size estimate, IO and analog needs of that design.

## Inputs

- `npu-state show --json`: `pilot` (`open-shuttle`, `fpga`, `commercial-shuttle` or `none`), `pdk` (`ihp-sg13g2`, `gf180mcu`, `sky130`, `other` or `none`), `business_model`, `as_of` (the concept date) and `stage` (S1 or S12).
- Pilot needs: gate count, SRAM, IO and analog pins, and the bit-exact pilot workload, from `docs/business/workload-catalogue.md` and `docs/business/ideation.md` in S1, or the routed design in S12.
- The host file `docs/business/nre-cost-model.md` (created from its template by the `nre-cost-model` skill before this skill runs) and its inputs `docs/business/nre-inputs.toml`.
- Last verified programme list, die-size method, criteria and re-verification checklist: [references/open-shuttles.md](references/open-shuttles.md).
- Section skeleton: [templates/shuttle-options.md](templates/shuttle-options.md); scoring example: [templates/shuttle-scores.toml](templates/shuttle-scores.toml).

## Outputs

- The `## Shuttle options` section in `docs/business/nre-cost-model.md` (no machine table; every number tagged), built from the template: the die-size estimate, a comparison table, the generated score table with ranking and selection, and the risks and decisions it raised. For an `fpga` or `none` pilot, the section says "Not applicable" with the reason and, for `fpga`, the board comparison.
- `docs/business/shuttle-scores.toml`: the tagged criteria, weights and scores behind the score table.
- Silicon or Boards lines (tiles, slots or mm² with any minimum charge, or FPGA boards, with `[S#]` prices) in `docs/business/nre-inputs.toml` for the chosen and backup options.
- A dated research note `docs/research/shuttles-YYYY-MM-DD.md` with the verified programme table, so S12 can see what changed.

## Procedure

1. **Set the as-of date and the research budget.** Read `as_of` from `npu-state show --json`. For a current project it is today; for a past concept date, list only programmes that existed then, judge every deadline relative to `as_of`, and cite pages as they stood (archived copies where possible). **Research budget.** If web calls are limited, verify the two or three options most likely to win first (primary pages: runs page, schedule and price page, campaign page); list the rest from the reference as `[unverified]`, with numbers tagged `[A#]`. **No archived copy?** Cite the current page for an older fact, recording the page's access date and the fact's own date; this is sound when the page itself dates the fact (release notes, dated tables, changelogs). When the page does not date the fact, lower its confidence one step.
2. **Check the pilot kind.** If `pilot` is `fpga` or `none`, write the section as "Not applicable" with the reason (for example "no open-PDK shuttle existed at `as_of`" or "the product is soft IP"). For `fpga`, compare two or three FPGA boards (logic and memory capacity for the pilot workload, price, tool licence) with the same scoring script, add the Boards lines to the inputs, and skip to step 9. Otherwise continue.
3. **Die-size estimate.** Before reading any programme's area limit, estimate the die the pilot needs (reference section 7): logic area from the gate count and the PDK's cell area and utilisation, SRAM area from the macros or bitcells, and the pad ring from the pad count and pitch. Write the estimate with its tags; a programme's "preferred" or typical area is not a cap on the design.
4. **Re-verify every candidate programme** in the reference: WebFetch each primary page, record the retrieval date, and update status, deadlines, prices, area rules and terms. Then WebSearch for programmes the reference lacks (for example "open source MPW shuttle" with the concept year and the next) and verify any hit on its primary page. Include IHP's own IHP Free MPW runs, which take non-commercial open-source designs.
5. **Mark what is unconfirmed.** A programme, price or date not confirmed on a primary page is written `[unverified]` in prose; any number taken from it is tagged `[A#]`, never `[S#]`.
6. **Fill the comparison table** from the template, one row per live or planned option, with the `[S#]` tags of the pages read. Use ISO dates and say whether a deadline is for registration or for GDS submission. Exclude options whose deadline falls before the GDS-ready date (relative to `as_of`) or whose area cannot hold the die estimate, and give the reason.
7. **Score the options with the script.** Write the criteria and scores to `docs/business/shuttle-scores.toml` (from `${CLAUDE_SKILL_DIR}/templates/shuttle-scores.toml`) using the reference criteria: deadline fit, area fit, cost per useful mm², dies delivered, packaging and boards, terms, programme risk and PDK fit. Weights and scores are `[A#]` judgements; mark excluded options with their reason. Run:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/score_options.py" docs/business/shuttle-scores.toml
   ```

   and paste the output unedited; never add totals by hand. Exit 1 lists every error (for example weights that do not sum to one).
8. **Select a primary and a backup** on different programmes or runs, as the script ranks them, so one slip does not stop the pilot. If the script reports a tie, break it on a named criterion and record why. If the winner uses a different PDK or pilot kind from `.npu/state.json`, tell the user and propose `npu-state set --pdk <pdk> [--pilot <kind>]`; it works only while G1 is open, asks the user for permission, and is logged in `.npu/logs/`. Never edit the state file.
9. **Update the NRE inputs.** Add or correct the Silicon lines (quantity in tiles, slots or mm², with `minimum` for any minimum charge) or the Boards lines, plus the Packaging lines the programme offers, then rerun:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/../nre-cost-model/scripts/nre_model.py" docs/business/nre-inputs.toml
   ```

10. **Record decisions and risks.** Load the `decision-record` skill for the choice (an `ADR-NNNN`) and the `risk-register` skill for deadline, terms and programme risks (`RISK-NNN`), and cite those IDs in the section. If those skills are not available in this context, list the proposed ADR and risks under the selection for the program manager to file.
11. **Write the section** into the existing `docs/business/nre-cost-model.md`, replacing only the `## Shuttle options` section and merging its Sources and Assumptions entries into that file's sections (renumber tags that collide). Save the verified table as the dated research note.
12. **In S12**, repeat steps 3 to 11 with the routed die size and the frozen schedule; note what changed since S1.

## Quality checks

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/score_options.py" docs/business/shuttle-scores.toml
npu-trace validate docs/business/nre-cost-model.md
npu-gate check G1 --partial S1      # no_placeholders and artifacts_exist for the host file
python3 "${CLAUDE_SKILL_DIR}/../nre-cost-model/scripts/nre_model.py" docs/business/nre-inputs.toml
grep -n "EXAMPLE" docs/business/nre-cost-model.md docs/business/shuttle-scores.toml   # must print nothing
```

Then check by reading:

- Every row has a primary URL with a retrieval date, or says `[unverified]`; no `[S#]` tag points at an unverified figure.
- Every deadline is after `as_of` and leaves schedule margin before the planned G8 tapeout review, or the option is excluded with that reason.
- The die-size estimate fits the chosen option's area (or minimum charge), and no programme's typical area was used as the design's size.
- A backup exists on a different run or programme, unless the pilot is `fpga` or `none`; the generated score table matches a fresh script run.
- The chosen option's terms (open-source publication, non-commercial use, chip ownership, shipping region) are stated.

## Pitfalls

- **Forcing a shuttle.** An FPGA or soft-IP pilot is a valid outcome; write "Not applicable" instead of inventing a tape-out.
- **Hindsight and stale lists.** With a past `as_of`, a programme launched later is not an option; with a current one, the reference's figures are a starting list, not quotes.
- **One article's area as the cap.** "Below 2 mm² preferred" on a programme page is a preference; size the die first.
- **Sums by hand.** Weighted totals come from `score_options.py`; an arithmetic slip changes the choice.
- **Aggregator risk.** Programmes stop: Tiny Tapeout had to recover after Efabless closed in 2025. Keep a backup.
- **Deadline meaning.** Registration, GDS submission and precheck deadlines differ; Europractice lists registration dates.
- **Price units.** Per tile, per slot or per mm² with a minimum charge; currencies differ by programme.
- **Terms.** Tiny Tapeout IHP chips are on loan and cannot be sold; IHP Free MPW is for non-commercial work with an open-source licence; open-source runs require publishing the design views.
- **Test shuttles.** Runs marked as test shuttles have no delivery commitment.
- **Inferred PDKs.** Tiny Tapeout run prefixes (IHP, GF, SKY) imply the PDK, but confirm it on the run's own page.

## References

- [references/open-shuttles.md](references/open-shuttles.md): programmes verified on 2026-12-13 and 2026-12-14 with prices, deadlines, delivery estimates, terms, status and `[unverified]` marks; IHP Free MPW; die-size estimate method; selection criteria; re-verification checklist; as-of rules.
- [templates/shuttle-options.md](templates/shuttle-options.md) and [templates/shuttle-scores.toml](templates/shuttle-scores.toml).
- `${CLAUDE_SKILL_DIR}/scripts/score_options.py`: weighted scoring, ranking, primary and backup (standard library only).
- The `nre-cost-model` skill (host file and script) and the `decision-record` and `risk-register` skills.
