# Ideation method for chip products

Long-form guidance for the `product-ideation` skill. Nothing in this file is a market statistic; any number you write into `docs/product-research/concept/ideation.md` needs its own `[S#]` or `[A#]` tag.

## 1. Problem framing questions

Answer each in one or two sentences before generating ideas:

1. **Who** has the pain? Name the end user and the buyer separately (for chips they are rarely the same person: the buyer is an OEM, a module maker or an SoC team that licenses IP).
2. **What do they do today?** The workaround: cloud inference, a discrete GPU, an integrated NPU with CPU fallback, a DSP, or doing without.
3. **Why does that fall short?** Use buyer metrics: latency (time to first token), throughput (tokens per second), energy (tokens per joule, battery life), cost (BOM, cloud cost), privacy, availability offline.
4. **Why silicon?** What a new chip or IP block changes that software on existing silicon cannot. If the honest answer is "nothing", stop and say so.
5. **Why us, why now?** Model trends, new open models, a standards change, an ecosystem opening (for example open PDKs and shuttles lowering pilot cost).

## 2. Jobs-to-be-done (JTBD)

Write each job as: **When** (situation), **I want to** (motivation), **so I can** (expected outcome).

- Write jobs for at least the end user and the buyer.
- Keep jobs solution-free: "summarise a document offline", not "run Llama on an NPU".
- A good job suggests a metric (offline means no network; "while on battery" means energy per token).

## 3. Idea generation grid

Cross the three axes and keep the cells that make sense for the brief and for `profile`, `pilot` and `business_model` in `npu-state show --json`.

**Segments come from the brief.** List the users, markets or settings the brief names (or clearly implies), group them into two to five segments, and say which default segments the brief rules out. The NLP NPU defaults below are a starting grid only.

| Axis | Values |
| --- | --- |
| Segment (NLP NPU defaults) | On-device LLM (PC, phone, edge box); speech (recognition, synthesis, wake word plus intent); translation (text, speech to speech); embedded NLP (intent parsing, summarisation, search on microcontroller-class devices) |
| Segment (other accelerators) | Vision CNN or ViT (cameras, robots, inspection); keyword spotting and audio events; sensing and anomaly detection (industrial, wearables); research platforms (architecture exploration, teaching) |
| Form factor | Discrete chip; M.2 or PCIe module; USB accelerator; chiplet; IP core licensed into an SoC; open-source RTL; FPGA bitstream or overlay |
| Business model | Chip or module sales (units × ASP); IP licence plus royalty; design services; open-source release (adoption, ecosystem); academic (teaching, research output); internal (cost avoided, strategic control) |

The `embedded` profile means microcontroller-class power, area and cost: ideas that need external DRAM or watts of power do not fit it.

Prompts that widen the list:

- **Substitute:** replace the host CPU fallback with on-chip non-GEMM units (softmax, norms, activations, RoPE).
- **Combine:** speech recognition plus a small language model in one part.
- **Adapt:** take a vision-NPU product shape and re-aim it at transformers.
- **Eliminate:** a DRAM-less part for models small enough to live in on-chip SRAM.
- **Reverse:** move a cloud-only feature (live translation, meeting summaries) onto the device.

At least six ideas; at least one per derived segment; the business models the brief allows.

## 4. Anchored rubric (1–5)

Score the **production** product. Note pilot feasibility (open PDK, shuttle tile) separately in the rationale. Use 2 and 4 for cases between the anchors.

### Value: how much the buyer gains and will pay

| Score | Anchor |
| --- | --- |
| 1 | Nice to have. No budget owner; users manage fine today. |
| 3 | Clear pain for a named segment with a buyer; benefit moderate or the segment narrow. |
| 5 | Acute, frequent pain in a large or fast-growing segment (cite it); buyer has budget now; benefit measurable on a buyer metric. |

### Value for open-source, academic and internal projects

When `business_model` is `open-source`, `academic` or `internal`, nobody pays per unit, so Value measures adoption and strategic value instead of willingness to pay.

| Score | Anchor |
| --- | --- |
| 1 | No named adopter; the design would not be used beyond the team. |
| 3 | A named community, course or internal group would adopt it; benefit moderate (cost avoided, teaching or research output). |
| 5 | Broad adoption is likely (designs, tape-outs, users or courses, cited where possible), or it secures a strategic capability (supply, security, research lead) the sponsor values highly. |

### Feasibility: can this team build and ship it

| Score | Anchor |
| --- | --- |
| 1 | Needs process, IP, memory or packaging the team cannot access, or a team many times larger. |
| 3 | Doable on the deferred commercial track with licensed interface IP and a mainstream node; the pilot (shuttle tile or FPGA) proves the core engine. |
| 5 | Buildable with the open flow and available IP; the pilot retires most of the technical risk. |

With a past `as_of`, judge feasibility with the processes, tools and programmes available then.

### Differentiation: how clearly better, and how hard to copy

| Score | Anchor |
| --- | --- |
| 1 | Me-too; incumbents ship it today at similar or better metrics. |
| 3 | Better on one buyer metric (tokens per joule, time to first token, cost) or serves a niche nobody targets. |
| 5 | Better on the top buyer metric by a margin hard to close in one product cycle, plus a moat (software, ecosystem, IP). |

## 5. Score and decision rules

- **Score** = Value × Feasibility × Differentiation (1–125). The product punishes a single weak criterion, which is what a chip program needs. If the team prefers a weighted mean, state the weights in `## Scoring` and use the same formula for every row.
- **Pursue:** the best one or two ideas, every criterion at least 3, consistent with the profile. More than two dilutes S1.
- **Park:** close to the cut, held back by one criterion at 2 that new evidence could lift. Write the trigger that would reopen it (for example "if S2 finds no competitor below the power target").
- **Drop:** any criterion at 1, a profile mismatch, or dominated by another idea on all three criteria.
- **Ties:** prefer synergy with ideas already pursued (one architecture, several products), then stronger evidence.

## 6. Evidence for the rationale

- Market pull: analyst unit forecasts or company filings, tagged `[S#]`; for non-revenue models, adoption counts (designs, tape-outs, users, courses).
- Competitor gaps: `docs/research/` notes now, `COMP-` IDs after S2.
- Technical pull: the workloads the idea needs (later `WL-` IDs) and the roofline argument (memory-bound decode, compute-bound prefill).
- Constraints: shuttle and PDK limits from the `shuttle-selection` reference.

## 7. Adapting to a non-ML SoC

Keep the Idea table and the rubric; change the grid:

| Product type | Segments | Typical jobs |
| --- | --- | --- |
| Secure microcontroller | Payments, IoT identity, automotive keys, medical devices | Store keys safely; pass certification; update firmware securely |
| Sensor-fusion SoC | Wearables, drones, industrial monitoring | Run all day on a coin cell; fuse sensors at low latency |
| Networking SoC | Home gateways, industrial Ethernet | Meet line rate within a power budget; certify for a standard |
| Teaching or research SoC | University courses, research groups, hobbyist tape-outs | Read and modify the whole design; tape it out cheaply; reuse it next year |
| CNN or vision accelerator | Cameras, robots, inspection, research platforms | Run the target networks within a power or speed-up goal; integrate with an existing host |

## 8. Common failure modes

- Ideas that are features, not products.
- A rubric applied loosely, so every idea scores 4 or 5.
- Scoring the pilot tile instead of the product it de-risks.
- Market numbers without sources.
- Renumbering or deleting ideas that other files already cite.
