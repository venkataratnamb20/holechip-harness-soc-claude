# Hole-N1 edge NLP inference NPU

This project uses the `npu` Claude Code plugin. The plugin owns the flow; this file holds project facts only.

- Profile: edge. PDK: IHP SG13G2 (open). Flow: open.
- State lives in `.npu/state.json`; change it only through `npu-state` and `npu-gate`.
- Phase 1 documents live in `docs/business/`, `docs/competition/` and `docs/requirements/`.
- Every number in a Phase 1 document carries an `[S#]` source or an `[A#]` assumption tag.
- Frozen paths change only through an ECO: `npu-state eco open --path <path> --reason "..."`.
