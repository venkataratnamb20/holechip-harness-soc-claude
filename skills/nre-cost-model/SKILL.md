---
name: nre-cost-model
description: Use when S1 needs the one-time cost of building the chip, when someone asks about NRE, shuttle, MPW or FPGA pilot cost versus full mask, mask, EDA or IP licence cost, packaging, test, boards, compute, people-months, contingency, recurring course shuttles, minimum-area charges, break-even volume or cost per adopter, or when docs/product-research/concept/nre-cost-model.md or docs/product-research/concept/nre-inputs.toml is created or edited. Costs the pilot the project chose (open shuttle, FPGA, commercial shuttle or no tape-out), optional larger runs and production, with the bundled nre_model.py; shuttle options come from the shuttle-selection skill; every number is tagged [S#] or [A#].
argument-hint: "[scenario id or cost question]"
paths:
  - docs/product-research/concept/nre-cost-model.md
  - docs/product-research/concept/nre-inputs.toml
---

# NRE cost model

## Purpose

Put a defensible one-time cost on each way of building the chip, so the business case can weigh cost against revenue or adoption and the program can pick a path. The first scenario is the pilot the project chose; a production full-mask scenario is optional and is costed as an order of magnitude until quotes exist.

**Other SoCs.** For a non-ML SoC, keep the scenarios, categories and script; only the IP list (for example crypto cores instead of LPDDR PHYs) and the people plan change.

## Inputs

- `npu-state show --json`: `pilot` (`open-shuttle`, `fpga`, `commercial-shuttle` or `none`) sets the first scenario; `pdk` (default `sky130`), `shuttle` (for example `tinytapeout-sky130` or `chipfoundry-sky130`, chosen in S1) and `tile` name the pilot route; `business_model` (`commercial`, `ip-licensing`, `open-source`, `academic` or `internal`) sets break-even, licence-fee and royalty recovery, or cost per adopter; `automotive` adds qualification; `flow` and `as_of` (prices dated on or before it).
- `docs/product-research/concept/ideation.md`: pursued ideas and the pilot scope.
- `docs/product-research/concept/workload-catalogue.md`: the pilot workload row, which bounds the pilot.
- `docs/product-research/concept/market-sizing.md`: ASP and SOM for break-even, or the adoption SOM for cost per adopter.
- The `shuttle-selection` skill (load it with the Skill tool): verified programmes, prices and deadlines, or the FPGA-board choice, and the `## Shuttle options` section it writes into this file.
- Cost elements, people-plan method and script reference: [references/nre-cost-elements.md](references/nre-cost-elements.md).
- Templates: [templates/nre-cost-model.md](templates/nre-cost-model.md), [templates/nre-inputs.toml](templates/nre-inputs.toml) (commercial, open-shuttle pilot), [templates/nre-inputs-open-source.toml](templates/nre-inputs-open-source.toml) (FPGA pilot, recurring course rounds, cost per adopter) and [templates/nre-inputs-ip-licensing.toml](templates/nre-inputs-ip-licensing.toml) (soft IP, licence fees and royalties).

## Outputs

- `docs/product-research/concept/nre-cost-model.md`: every number tagged. The H1, then the document control table `| Document | Version | Status | Date | Owner |`, then sections in order: Scope, Scenarios, Cost by scenario, People plan, Shuttle options, Break-even or cost per adopter, Sensitivity, Conclusion, Sources, Assumptions, Revision history (`| Version | Date | Author | Change |`).
- `docs/product-research/concept/nre-inputs.toml`: the tagged inputs, so the tables can be regenerated.

## Procedure

1. **Set the as-of date and the research budget.** Read `as_of` from `npu-state show --json`. If it lies in the past, cost the options that existed then, at the prices published on or before `as_of` (an open-PDK shuttle may not have existed yet). **Research budget.** If web calls are limited, verify the prices of the chosen and backup options and the largest cost line; record the rest as `[A#]` with the reason. **No archived copy?** Cite the current page for an older fact, recording the page's access date and the fact's own date; this is sound when the page itself dates the fact (release notes, dated tables, changelogs). When the page does not date the fact, lower its confidence one step.
2. **Create the document first.** Copy `${CLAUDE_SKILL_DIR}/templates/nre-cost-model.md` to `docs/product-research/concept/nre-cost-model.md` (create the folder if needed) before any other step writes into it, and fill the document control table: Document `{{DOC_PREFIX}}-PR-NRE-COST-MODEL` (replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`), Version `0.1`, Status `Draft`, today's date, Owner `product-manager`, with the matching first row of `## Revision history`. Every later step, and the `shuttle-selection` skill, edits sections of this file in place, bumping the minor version and adding a revision row; never overwrite the whole file again, and never set `Approved` or `1.0` yourself (the gate skill does that at G1).
3. **Read context**: pursued ideas, pilot workload, ASP and SOM (or adoption SOM), `pilot`, `pdk` and `business_model`.
4. **Define scenarios** in `## Scenarios`, each with a `kind`. The first follows `pilot`: `open-shuttle` (a shuttle tile or MPW area on an open PDK; with the default `pdk` `sky130`, Tiny Tapeout Sky130 tiles or a ChipFoundry chipIgnite slot), `fpga` (boards and tools, no mask or shuttle cost), `commercial-shuttle` (an MPW on a commercial PDK, under its NDA terms) or `none` (soft IP with no tape-out: people, verification and compute only). Add a larger pilot or recurring rounds (for example a yearly course shuttle) if the brief needs them. A production scenario is optional: add `production-full-mask` only when the brief plans a product chip. Say whether scenarios are alternatives or steps of one program.
5. **Get shuttle options.** Load the `shuttle-selection` skill with the Skill tool. It verifies current programmes and writes `## Shuttle options` into the file created in step 2, with Silicon lines (tile, slot or mm² prices with `[S#]` tags, minimum charges and deadlines). For an `fpga` or `none` pilot it writes "Not applicable" with the reason and, for `fpga`, the board choice.
6. **Plan people.** In `## People plan`, list people-months per role and sub-stage for each scenario (roles from the plan's RACI), and one loaded monthly cost as an `[A#]` assumption.
7. **Write the inputs.** Copy the matching inputs template to `docs/product-research/concept/nre-inputs.toml`. For each scenario add lines for every category in the reference, including explicit zeros (the open flow's licence cost is a tagged zero, not a missing line). Use `minimum` for a minimum billable quantity (for example a minimum MPW area) and `per_round = true` with a scenario `rounds` value for lines that repeat each round. Price foreign-currency lines in their own currency with a tagged rate in `[fx]`. Give each scenario a tagged contingency. A value may carry a tag list (`tag = ["S2", "A9"]`) when a source and an assumption both stand behind it. Categories: Silicon, EDA tools, IP licences, Packaging, Test, Qualification, Boards, Compute, People, Other. Number the `[tags]` exactly as `nre-cost-model.md` numbers its Sources and Assumptions, because the pasted block cites them verbatim; a tag cited only in that document's prose, or inside another tag's text, counts as used (the script reads `nre-cost-model.md` beside the inputs, or `--host PATH`).
8. **Add qualification when `automotive` is true.** Give the production scenario (and any automotive pilot that must be qualified) a `Qualification` line for the AEC-Q100 campaign at the temperature grade the market needs, from a test-house quote or a tagged estimate, and size the people plan for the longer support lifetime (reference section 7).
9. **Add the outcome block.** With unit revenue (`business_model` `commercial`), give the production scenario an `[scenario.economics]` block (ASP from market sizing, unit cost as an assumption). For `ip-licensing`, give the IP scenario a `[scenario.licensing]` block: `licence_fee` per licensed design, the expected `licensees` and the `royalty` per unit the licensees ship (from the market-sizing licence-fee and royalty streams); the script reports how many licensees fees alone need, the NRE left after the expected fees and the royalty-bearing units that recover it. Without unit revenue (`open-source`, `academic`, `internal`), give each scenario an `[scenario.adoption]` block (what one adopter is, and the adopter count from the adoption SOM) so the script reports the cost per adopter.
10. **Run the model:**

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/nre_model.py" docs/product-research/concept/nre-inputs.toml
   ```

   Paste the output unedited under `## Cost by scenario`. Exit 1 lists every input error; exit 2 means the path or TOML syntax is wrong. `--json` gives the same numbers for other tools. A note such as "an fpga scenario has Silicon cost lines" means a line is in the wrong scenario.
11. **Interpret the outcome.** Under `## Break-even or cost per adopter`, either compare the break-even volume with the SOM volume (SOM value ÷ ASP) and state the years of SOM volume needed to recover the NRE; for `ip-licensing`, compare the licensees and royalty-bearing units the script reports with the licence-fee and royalty SOM; or, without unit revenue, state the cost per adopter and say that payback does not apply.
12. **Run sensitivity.** Rerun the script on copies of the inputs with low and high values for the largest category and the least certain input (usually people-months, the mask set or the number of rounds); tabulate total NRE and break-even or cost per adopter at each.
13. **Conclude.** Pilot cost range, production NRE range if any, confidence, and what the business case should take from them.
14. **List evidence.** Every tag in `## Sources` (with retrieval date) or `## Assumptions` (with reasoning); delete every `EXAMPLE` line.

## Quality checks

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/nre_model.py" docs/product-research/concept/nre-inputs.toml
npu-trace validate docs/product-research/concept/nre-cost-model.md
npu-gate check G1 --partial S1      # artifacts_exist and no_placeholders for this file
grep -n "EXAMPLE" docs/product-research/concept/nre-cost-model.md docs/product-research/concept/nre-inputs.toml   # must print nothing
```

Then check by reading:

- The first scenario's `kind` matches `pilot`; every category appears in every scenario or its absence is explained.
- Every shuttle price carries an `[S#]` tag with a retrieval date on or before `as_of` (or this run, for a current project), or is marked `[unverified]` and tagged `[A#]`.
- Production figures that are not quotes are `[A#]` and labelled as estimates, never as quotes.
- The outcome matches `business_model`: break-even with unit revenue, licence-fee and royalty recovery for `ip-licensing`, cost per adopter otherwise.
- The `## Shuttle options` section written by `shuttle-selection` is still present; generated tables match a fresh script run.
- The document control table and the revision history agree (`docs_versioned` in the partial G1 check); with `automotive` true, a `Qualification` line exists.

## Pitfalls

- **Overwriting the shuttle section.** Create the document in step 2 and edit it in place afterwards.
- **"Open source means free."** The open flow removes licence cost, not people, compute, boards or packaging; people usually dominate the pilot.
- **Forcing a tape-out.** An `fpga` or `none` pilot has no Silicon line; a production scenario is only for briefs that plan a product chip.
- **Price units.** Shuttles price per tile, per slot or per mm² with a minimum charge; use `minimum` rather than rounding the area up by hand.
- **Recurring rounds by hand.** A yearly course shuttle is `rounds` plus `per_round` lines, not a multiplied price.
- **Pilot chips you cannot sell.** Some shuttle terms keep ownership with the programme (Tiny Tapeout IHP chips are on loan); never count pilot chips as revenue.
- **Payback for free products.** Without unit revenue, report cost per adopter; a break-even of hundreds of years is a modelling error, not a finding.
- **Stale prices and deadlines.** Re-verify through `shuttle-selection` before every decision, relative to `as_of`.
- **Quotes versus estimates.** A production mask or IP number without a quote is an `[A#]` estimate with a wide range.
- **Hand-edited output.** Change the TOML and rerun; never patch the generated tables.

## References

- [references/nre-cost-elements.md](references/nre-cost-elements.md): pilot kinds and scenarios, categories, rounds and minimum charges, people-plan method, open versus commercial costs, contingency, break-even and cost per adopter, script reference.
- [templates/nre-cost-model.md](templates/nre-cost-model.md), [templates/nre-inputs.toml](templates/nre-inputs.toml) and [templates/nre-inputs-open-source.toml](templates/nre-inputs-open-source.toml).
- `${CLAUDE_SKILL_DIR}/scripts/nre_model.py`: scenario costing, currency conversion, minimum charges, recurring rounds, category roll-up, break-even and cost per adopter (standard library only).
- The `shuttle-selection` skill for programmes, prices, deadlines and FPGA boards.
- Contract §2 (paths) and §4 (evidence tags): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`.
