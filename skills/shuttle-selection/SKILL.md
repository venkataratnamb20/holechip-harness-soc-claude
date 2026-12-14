---
name: shuttle-selection
description: Use when the pilot route must be chosen or re-checked (S1 NRE costing, S12 tapeout), when someone asks which shuttle, MPW or open tapeout programme to use (Tiny Tapeout Sky130 or IHP runs, ChipFoundry chipIgnite, IHP Free MPW, Europractice IHP, wafer.space, a commercial MPW or a full-mask run), whether an FPGA prototype or no tape-out fits better, how big the die must be, how many Tiny Tapeout tiles or slots the design needs or how to fit a fixed tile area, what a tile, slot or mm² costs, or when the next deadline is. Estimates the die size, sizes tiles with the bundled tile_fit.py (estimate or fixed mode), re-verifies programmes, deadlines and prices on their primary pages relative to the concept date, marks anything unconfirmed [unverified], scores the options with score_options.py, and writes the Shuttle options section into docs/product-research/concept/nre-cost-model.md (or a "Not applicable" outcome for an FPGA or no-tape-out pilot).
argument-hint: "[pilot area in mm2, PDK, programme or tile size]"
context: fork
background: false
---

# Shuttle selection

## Purpose

Pick the route for the pilot, with a backup, from options verified for the decision date: an open shuttle or MPW run, a commercial MPW, or, when the project's pilot is an FPGA prototype or no tape-out at all, a documented "Not applicable" outcome with the FPGA board choice. Sky130 is the default PDK, so Tiny Tapeout Sky130 runs and ChipFoundry chipIgnite are the first candidates unless the project chose another PDK. Prices, deadlines and terms change every run, so this skill never trusts a stored figure without re-reading its source. The result feeds the Silicon (or Boards) lines of the NRE model in S1 and is refreshed before tapeout in S12.

When this skill runs forked it starts without the conversation, so it reads everything it needs from the files under Inputs.

**Other SoCs.** For a non-ML SoC nothing changes except the inputs: the die-size estimate, IO and analog needs of that design.

## Inputs

- `npu-state show --json`:
  - `pilot` (`open-shuttle`, `fpga`, `commercial-shuttle` or `none`);
  - `pdk` (`sky130` by default; `ihp-sg13g2`, `gf180mcu`, `other` or `none`);
  - `shuttle` (the programme the user prefers, for example `tinytapeout-sky130` or `chipfoundry-sky130`; empty when not chosen);
  - `tile` (`{"mode": "estimate"}`, or `{"mode": "fixed", "tiles": "2x2"}` or `{"mode": "fixed", "area_mm2": 0.5}`, with an optional `"slots": N`);
  - `business_model`, `as_of` (the concept date) and `stage` (S1 or S12).
- Pilot needs: gate count, SRAM, IO and analog pins, and the bit-exact pilot workload, from `docs/product-research/concept/workload-catalogue.md` and `docs/product-research/concept/ideation.md` (its `## MVP scope`) in S1, or the routed design in S12.
- The host file `docs/product-research/concept/nre-cost-model.md` (created from its template by the `nre-cost-model` skill before this skill runs) and its inputs `docs/product-research/concept/nre-inputs.toml`.
- Last verified programme list, die-size method, criteria and re-verification checklist: [references/open-shuttles.md](references/open-shuttles.md).
- Tiny Tapeout tile geometry for every PDK (single-tile size, valid shapes, Sky130 block outlines), kept in one place: section 5 of `${CLAUDE_PLUGIN_ROOT}/skills/ppa-budget/references/pdk-anchors.md`.
- Section skeleton: [templates/shuttle-options.md](templates/shuttle-options.md); scoring example: [templates/shuttle-scores.toml](templates/shuttle-scores.toml); tile-fit examples: [templates/tile-fit.toml](templates/tile-fit.toml) (estimate) and [templates/tile-fit-fixed.toml](templates/tile-fit-fixed.toml) (fixed).

## Outputs

- The `## Shuttle options` section in `docs/product-research/concept/nre-cost-model.md` (no machine table; every number tagged), built from the template: the die-size estimate, the tile fit, a comparison table, the generated score table with ranking and selection, and the risks and decisions it raised. For an `fpga` or `none` pilot, the section says "Not applicable" with the reason and, for `fpga`, the board comparison.
- `docs/product-research/concept/shuttle-scores.toml`: the tagged criteria, weights and scores behind the score table.
- `docs/product-research/concept/tile-fit.toml`: the tile geometry, utilisation, cell area and (fixed mode) the fit options behind the tile-fit block, for a tiled programme such as Tiny Tapeout.
- Silicon or Boards lines (tiles, slots or mm² with any minimum charge, or FPGA boards, with `[S#]` prices) in `docs/product-research/concept/nre-inputs.toml` for the chosen and backup options.
- A dated research note `docs/research/shuttles-YYYY-MM-DD.md` with the verified programme table, so S12 can see what changed.
- In fixed tile mode, the chosen fit option as an `ADR-NNNN` (through the `decision-record` skill).

## Procedure

1. **Set the as-of date and the research budget.** Read `as_of` from `npu-state show --json`. For a current project it is today; for a past concept date, list only programmes that existed then, judge every deadline relative to `as_of`, and cite pages as they stood (archived copies where possible). **Research budget.** If web calls are limited, verify the two or three options most likely to win first (primary pages: runs page, schedule and price page, campaign page); list the rest from the reference as `[unverified]`, with numbers tagged `[A#]`. **No archived copy?** Cite the current page for an older fact, recording the page's access date and the fact's own date; this is sound when the page itself dates the fact (release notes, dated tables, changelogs). When the page does not date the fact, lower its confidence one step.
2. **Check the pilot kind.** If `pilot` is `fpga` or `none`, write the section as "Not applicable" with the reason (for example "no open-PDK shuttle existed at `as_of`" or "the product is soft IP"). For `fpga`, compare two or three FPGA boards (logic and memory capacity for the pilot workload, price, tool licence) with the same scoring script, add the Boards lines to the inputs, and skip to step 10. Otherwise continue. An empty `pdk` means `sky130`.
3. **Die-size estimate.** Before reading any programme's area limit, estimate the area the pilot needs (reference section 7): logic cell area from the gate count and the PDK's cell area, SRAM or register-file area, and, for a die with its own pads, the pad ring from the pad count and pitch. Keep the cell area (standard cells plus macros) separate from placement utilisation, which the tile fit applies. Write the estimate with its tags; a programme's "preferred" or typical area is not a cap on the design.
4. **Size the tiles** for a tiled programme (Tiny Tapeout; reference section 12). Copy `${CLAUDE_SKILL_DIR}/templates/tile-fit.toml` (estimate mode) or `${CLAUDE_SKILL_DIR}/templates/tile-fit-fixed.toml` (fixed mode) to `docs/product-research/concept/tile-fit.toml`, following state `tile`. Take the tile size, the valid shapes and any block outlines of the project's PDK from section 5 of `pdk-anchors.md` (the templates carry Sky130; IHP and GF180 tiles are larger and have other shapes), and re-verify them in the chosen shuttle's template. Number its `[tags]` as the host file numbers them, so the pasted block's tags resolve. Run:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/tile_fit.py" docs/product-research/concept/tile-fit.toml
   ```

   and paste the output unedited under `### Tile fit`.
   - **Estimate mode** gives the smallest configuration from `1x1` to `8x2` that holds the cell area at the planned utilisation. When even `8x2` is too small, it gives `8x2` and the number of slots. Record the recommendation and use it as the tile quantity in the NRE inputs.
   - **Fixed mode** (`tile.mode` = `fixed`, with `tiles` or `area_mm2` and optional `slots`) gives the gap between the estimate and the fixed area. It then ranks the fit and optimisation options listed in the TOML by saving, with the cumulative saving and the point where the gap closes. List every option that applies, each with an estimated saving and its impact: scale the array or datapath, cut SRAM (registers, external memory), lower precision, bit-serial or time-multiplexed compute, move blocks to an FPGA companion, split across tiles or slots, or pilot only the critical block. Give alternatives that cannot be combined (two array sizes) the same `exclusive_group`, so only one of them counts. Choose by impact as well as saving, mark the chosen options `selected = true` and rerun the same file: the "Selected fit" line confirms the fit, so one file and one run hold both the options and the choice. Record the choice as an ADR with the `decision-record` skill and cite the `ADR-NNNN`.
   - Exit 1 lists every input error; with `--strict` it also exits 1 when the design, after any selected options, does not fit in one slot (use it as the S12 check).
5. **Re-verify every candidate programme** in the reference: WebFetch each primary page, record the retrieval date, and update status, deadlines, prices, area rules and terms. For `sky130`, start with the Tiny Tapeout runs page (the next TTSKY run) and the ChipFoundry chipIgnite schedule; for `ihp-sg13g2` include IHP's own IHP Free MPW runs (non-commercial open-source designs) and Europractice. If state `shuttle` names a programme, verify it first. Then WebSearch for programmes the reference lacks (for example "open source MPW shuttle" with the concept year and the next) and verify any hit on its primary page.
6. **Mark what is unconfirmed.** A programme, price or date not confirmed on a primary page is written `[unverified]` in prose; any number taken from it is tagged `[A#]`, never `[S#]`.
7. **Fill the comparison table** from the template, one row per live or planned option, with the `[S#]` tags of the pages read. Use ISO dates, or the month when the page gives only a month, and say whether a deadline is for commitment, registration or GDS submission. Exclude options whose deadline falls before the GDS-ready date (relative to `as_of`) or whose area cannot hold the die estimate, and give the reason.
8. **Score the options with the script.** Write the criteria and scores to `docs/product-research/concept/shuttle-scores.toml` (from `${CLAUDE_SKILL_DIR}/templates/shuttle-scores.toml`) using the reference criteria: deadline fit, Time to silicon (earlier chips in hand; without it a later run wins on deadline margin alone), area fit, cost per useful mm², dies delivered, packaging and boards, terms, programme risk and PDK fit. Weights and scores are `[A#]` judgements; mark excluded options with their reason. Run:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/score_options.py" docs/product-research/concept/shuttle-scores.toml
   ```

   and paste the output unedited; never add totals by hand. Exit 1 lists every error (for example weights that do not sum to one).
9. **Select a primary and a backup** on different programmes or runs, as the script ranks them, so one slip does not stop the pilot. If the script reports a tie, break it on a named criterion and record why. If the winner differs from state `shuttle`, or uses a different PDK or pilot kind from `.npu/state.json`, tell the user and propose `npu-state set --shuttle <programme>`, `--pdk <pdk>` or `--pilot <kind>`. That command works only while G1 is open, asks the user for permission, and is logged in `.npu/logs/`. Never edit the state file.
10. **Update the NRE inputs.** Add or correct the Silicon lines (quantity in tiles from the tile fit, slots or mm², with `minimum` for any minimum charge) or the Boards lines, plus the Packaging lines the programme offers, then rerun:

    ```bash
    python3 "${CLAUDE_SKILL_DIR}/../nre-cost-model/scripts/nre_model.py" docs/product-research/concept/nre-inputs.toml
    ```

11. **Record decisions and risks.** Load the `decision-record` skill for the choice (an `ADR-NNNN`) and the `risk-register` skill for deadline, terms and programme risks (`RISK-NNN`), and cite those IDs in the section. If those skills are not available in this context, list the proposed ADR and risks under the selection for the program manager to file.
12. **Write the section** into the existing `docs/product-research/concept/nre-cost-model.md`. Replace only the `## Shuttle options` section, and merge its Sources and Assumptions entries into that file's sections (renumber tags that collide). The host file is versioned: its document control table (Document `{{DOC_PREFIX}}-PR-NRE-COST-MODEL`) is at `0.1` `Draft` after its first write. If this write changes a later version, bump the minor version and add a revision row under `## Revision history`, for example "0.3: shuttle options for TTSKY27a". Never set `Approved`; the gate skill does that at G1. Save the verified table as the dated research note.
13. **In S12**, repeat steps 3 to 12 with the routed die size and the frozen schedule; note what changed since S1.

## Quality checks

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/tile_fit.py" docs/product-research/concept/tile-fit.toml
python3 "${CLAUDE_SKILL_DIR}/scripts/score_options.py" docs/product-research/concept/shuttle-scores.toml
npu-trace validate docs/product-research/concept/nre-cost-model.md
npu-gate check G1 --partial S1      # no_placeholders, docs_versioned and artifacts_exist for the host file
python3 "${CLAUDE_SKILL_DIR}/../nre-cost-model/scripts/nre_model.py" docs/product-research/concept/nre-inputs.toml
grep -n "EXAMPLE" docs/product-research/concept/nre-cost-model.md docs/product-research/concept/shuttle-scores.toml docs/product-research/concept/tile-fit.toml   # must print nothing
```

Then check by reading:

- Every row has a primary URL with a retrieval date, or says `[unverified]`; no `[S#]` tag points at an unverified figure.
- Every deadline is after `as_of` and leaves schedule margin before the planned G8 tapeout review, or the option is excluded with that reason.
- The die-size estimate fits the chosen option's area (or minimum charge), and no programme's typical area was used as the design's size. The tile-fit block matches a fresh script run, and the NRE tile quantity equals its recommendation.
- In fixed mode, the chosen option closes the gap and has an ADR.
- A backup exists on a different run or programme, unless the pilot is `fpga` or `none`; the generated score table matches a fresh script run.
- The chosen option's terms (open-source publication, non-commercial use, chip ownership, shipping region) are stated.
- The host file's document control table and its last revision row agree.

## Pitfalls

- **Forcing a shuttle.** An FPGA or soft-IP pilot is a valid outcome; write "Not applicable" instead of inventing a tape-out.
- **Hindsight and stale lists.** With a past `as_of`, a programme launched later is not an option; with a current one, the reference's figures are a starting list, not quotes.
- **One article's area as the cap.** "Below 2 mm² preferred" on a programme page is a preference; size the die first.
- **Adding up alternatives.** Two sizes of one array are not two savings; put them in one `exclusive_group`.
- **Utilisation twice.** The tile fit applies utilisation to the tile area; do not also inflate the cell area by a placement margin.
- **Sums by hand.** Weighted totals and tile fits come from the scripts; an arithmetic slip changes the choice.
- **Aggregator risk.** Programmes stop: Tiny Tapeout had to recover after Efabless closed in 2025. Keep a backup.
- **Deadline meaning.** Commitment, registration, GDS submission and precheck deadlines differ; Europractice lists registration dates and ChipFoundry lists a commitment date before its tapeout date.
- **Planned runs.** A Tiny Tapeout run listed for a month has no fixed close date yet; re-check before planning backwards from it.
- **Price units.** Per tile, per slot, per tapeout or per mm² with a minimum charge; currencies differ by programme.
- **Terms.** Tiny Tapeout IHP chips are on loan and cannot be sold; IHP Free MPW is for non-commercial work with an open-source licence; open-source runs require publishing the design views.
- **Test shuttles.** Runs marked as test shuttles have no delivery commitment.
- **Inferred PDKs.** Tiny Tapeout run prefixes (IHP, GF, SKY) imply the PDK, but confirm it on the run's own page.

## References

- [references/open-shuttles.md](references/open-shuttles.md): programmes verified on 2026-12-13 and 2026-12-14 with prices, deadlines, delivery estimates, terms, status and `[unverified]` marks; Tiny Tapeout runs; ChipFoundry chipIgnite; IHP Free MPW; die-size estimate method; selection criteria (with time to silicon); re-verification checklist; as-of rules; tile fit.
- Tile geometry per PDK: section 5 of `${CLAUDE_PLUGIN_ROOT}/skills/ppa-budget/references/pdk-anchors.md`.
- [templates/shuttle-options.md](templates/shuttle-options.md), [templates/shuttle-scores.toml](templates/shuttle-scores.toml), [templates/tile-fit.toml](templates/tile-fit.toml) and [templates/tile-fit-fixed.toml](templates/tile-fit-fixed.toml).
- `${CLAUDE_SKILL_DIR}/scripts/score_options.py`: weighted scoring, ranking, primary and backup. `${CLAUDE_SKILL_DIR}/scripts/tile_fit.py`: tile configuration and slots (estimate mode) or gap and ranked fit options (fixed mode). Both use the standard library only.
- The `nre-cost-model` skill (host file and script) and the `decision-record` and `risk-register` skills.
