# Defective Phase 1 fixture

Every document here breaks one or more Phase 1 contract rules on purpose, so tests (and skill authors) can see what each validator and gate check reports. Do not copy these documents as examples; copy `../phase1_good/` instead.

Defects by file:

- `.npu/state.json`: G0 and G1 are marked waived but `.npu/gates/` holds no gate records.
- `config/toolchain.lock`: Python 3.10 (G0 needs 3.11 or later).
- `docs/business/ideation.md`: malformed ID, score out of range, no `Pursue` decision.
- `docs/business/market-sizing.md`: placeholder text and numbers without evidence tags.
- `docs/business/nre-cost-model.md`: missing.
- `docs/business/workload-catalogue.md`: malformed ID and a blank Source.
- `docs/business/mrd.md`: bad priority, assumption used as evidence, only two differentiators.
- `docs/competition/competitors.md`: blank cells, unknown confidence, source without URL or tag.
- `docs/competition/scorecard.md`: weights sum to 1.20, no OURS column, score above 10, no weighted totals.
- `docs/competition/competitive-brief.md`: a TODO.
- `docs/requirements/prd.md`: Source points at a REQ, unknown priority.
- `docs/requirements/srs.md`: no "shall", bad owner, unmeasurable acceptance, bad verification, duplicate ID, dangling PR reference.
- `docs/requirements/ppa-budget.md`: references a REQ that does not exist, a child budget above the parent's headroom, and a parent block that does not exist.
- `docs/requirements/power-states.md`: a lone `?` cell.
- `docs/requirements/interfaces.md`: a template example row left in.
- `docs/requirements/target-spec-sheet.md`: status `Datasheet`, unknown category, a row without values, an orphan row.
- `docs/requirements/traceability.md`: stale.
- `docs/program/risk-register.md`: likelihood out of range.
