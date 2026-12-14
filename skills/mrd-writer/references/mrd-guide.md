# MRD writing guide

Long-form guidance for the `mrd-writer` skill. No market statistics here; every number you write into `docs/product-research/concept/mrd.md` needs its own `[S#]` or `[A#]` tag.

## 1. Writing a need

A need says what a buyer or user must be able to do, and how well, without choosing the design.

| Weak (spec or vague) | Strong (need) | Why |
| --- | --- | --- |
| 40 INT8 TOPS | Run 8B-class chat offline at conversational speed (target in WL-01) | TOPS is an S3 design choice; speed on a workload is what the buyer feels |
| Low power | Stay inside the battery budget of a thin laptop during sustained chat (WL-05) | "Low" has no test; a workload with an energy target does |
| PCIe Gen4 x4 | Plug into an M.2 slot in current laptops | The interface follows from the need in S3 |
| Fast | Start answering within about a second for a long prompt (WL-02) | Names the metric (TTFT) through the workload |

Rules:

- One need per row; split "and" needs.
- The buyer's language first; numbers either tagged in the cell or held by the referenced `WL-` row.
- Segment column: a segment from market sizing, or `All`.

## 2. Priorities

| Priority | Test | Consequence in S3 |
| --- | --- | --- |
| Must | The buyer would not buy without it | Must be covered by a `PR-` or `REQ-` (checked by `npu-trace matrix`) |
| Should | Important, but a workaround exists | Covered unless a trade-off is recorded in an ADR |
| Could | Welcome, not decisive | First to go when budgets bind |

Keep `Must` for the needs that define the product. If most rows are `Must`, revisit them with the buyer persona.

## 3. Evidence rules

- Allowed: `[S#]` (a source listed in the file), `COMP-<slug>` (from `docs/product-research/competition/competitors.md`), `WL-NN` (from the workload catalogue), `IDEA-NN` (from ideation).
- Several items per cell, separated by commas.
- An `[A#]` assumption alone does not count as evidence; pair it with a source or ID, or move the need to `## Questions for S2`.
- Every referenced ID must exist; `npu-trace validate` and `npu-trace matrix` report dangling references.

## 4. The differentiator test

Ask three questions of each bullet:

1. **So what?** Does it move a buying criterion of a named persona?
2. **Who else?** Can a competitor in the scorecard claim the same today? If yes, it is table stakes.
3. **Proof?** In S1, what evidence makes it plausible? In S2, which scorecard criterion shows `OURS` ahead, and against which `COMP-` IDs?

Write at least three bullets. In S1 they are hypotheses marked for S2; in S2 each surviving bullet cites the scorecard criterion and the `COMP-` IDs.

When the scorecard shows fewer than three leads, do not promote targets to leads. Use axes the scorecard does not score but buyers or adopters weigh, each backed by evidence: openness (published RTL, test vectors and verification), licensing (royalty-free or permissive terms against licensed competitors, `COMP-` evidence), and ecosystem (toolchain, community, teaching material). Mark each as a non-scorecard axis.

## 5. S2 refinement checklist

- [ ] Scorecard and competitive brief read; weighted totals noted.
- [ ] Each differentiator kept (with `COMP-` evidence), rewritten or dropped; at least three remain.
- [ ] Needs that compete on a scored criterion cite the relevant `COMP-` IDs.
- [ ] Priorities revisited; new needs added with new `MR-` IDs only.
- [ ] Questions for S2 answered or carried into S3 as open items.
- [ ] Revision history updated.
- [ ] `npu-trace validate docs/product-research/concept/mrd.md` and `npu-gate check G1` pass.

## 6. After G1

`npu-gate record G1 --decision pass` appends `docs/product-research/concept/mrd.md` to the frozen list. `npu-guard` then denies edits unless an open ECO lists the file. Never edit around the guard; raise an ECO with the reason.

## 7. Adapting to a non-ML SoC

The table, priorities and evidence rules stay. `WL-` IDs point at the use-case catalogue; segments and personas come from that product's market sizing.
