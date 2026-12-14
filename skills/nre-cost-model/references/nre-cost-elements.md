# NRE cost elements, people plan and model reference

Long-form guidance for the `nre-cost-model` skill. This file holds no prices: shuttle prices come from the `shuttle-selection` reference (with retrieval dates), and everything else is a quote or a tagged assumption in your own project.

## 1. Scenarios and pilot kinds

The first scenario follows `pilot` in `npu-state show --json`; give every scenario a `kind`.

| Kind | Pilot or product | What it costs | Evidence quality to expect |
| --- | --- | --- | --- |
| `open-shuttle` | A shuttle tile or MPW area on an open PDK (Tiny Tapeout, IHP Free MPW, Europractice open-source runs, wafer.space) | Silicon (tiles, slots or mm² with a minimum charge), dev kits or boards, packaging on request, people, compute | Published programme prices, dated |
| `fpga` | An FPGA prototype instead of a tape-out | Boards, vendor or open FPGA tools, people, compute; no Silicon line | Board list prices; tool licence terms |
| `commercial-shuttle` | An MPW on a commercial PDK, under NDA | Silicon per mm² or per block, PDK access, commercial EDA if the flow needs it, people | Foundry or aggregator quotes |
| `none` | Soft IP with no tape-out | People, verification, compute, release engineering | Team estimates |
| `production` (optional) | The production chip on the deferred commercial track | Mask set, engineering wafers, commercial EDA, interface IP, package, ATE | Order-of-magnitude assumptions until quotes exist |

State whether the scenarios are alternatives (pick one pilot) or steps of one program (pilot, then production). For a program, the cumulative NRE is the sum of the steps taken. Add a production scenario only when the brief plans a product chip.

### Recurring rounds and minimum charges

- **Recurring rounds.** A course or programme that tapes out every year (or every shuttle) is one scenario with a tagged `rounds` value; lines that repeat each round carry `per_round = true` (tiles, dev kits, shipping), one-off lines do not (course preparation, the tile template).
- **Minimum charges.** MPW services often bill a minimum area (or a minimum block). Give the line its real `quantity` and a tagged `minimum`; the script charges the larger and prints "(minimum ... charged)" when the minimum binds.

## 2. Categories

The script accepts exactly these categories. List every one in every scenario, using a tagged zero where the cost is truly zero.

- **Silicon**: shuttle tiles or slots, MPW area (per mm², with any minimum charge), extra dies, full mask set and engineering wafers for production. Quantity units: tiles, slots, mm², wafers.
- **EDA tools**: licences. The open flow (Yosys, OpenROAD or LibreLane, KLayout, Magic, Netgen, Verilator, cocotb) is a tagged zero; commercial tools on the deferred track are priced per seat-month or per project.
- **IP licences**: interface and memory IP (PCIe, LPDDR controller and PHY, SRAM compilers), processor cores, security IP. Open IP has no licence fee, but its integration and verification effort goes into People.
- **Packaging**: sample packaging for the pilot (often on request from the programme), package design and tooling for production.
- **Test**: bench test equipment the team must buy for the pilot; ATE test program, probe card and load board on the deferred track.
- **Qualification**: reliability qualification campaigns, chiefly AEC-Q100 for automotive parts (stress tests, test hardware, lots and reports at a temperature grade); zero for non-automotive pilots, and on the deferred track otherwise. Price from a test-house quote or as a tagged estimate.
- **Boards**: bring-up and evaluation boards (design, fabrication, assembly), dev kits offered by the shuttle.
- **Compute**: CI, flow runs, simulation and regression compute, cloud or on-premises.
- **People**: people-months by role times one loaded monthly cost (salary, benefits, overhead, equipment).
- **Other**: shipping, travel, certification fees, legal review of shuttle terms.

## 3. People plan method

1. List the sub-stages the scenario covers (a pilot runs S0 to S14; production adds commercial signoff, qualification and ramp on the deferred track).
2. For each sub-stage, take the responsible roles from the plan's RACI (for example `rtl-designer`, `dv-engineer`, `physical-design-engineer`, `validation-engineer`).
3. Estimate people-months per role and sub-stage as a team judgement, tagged `[A#]`; record who estimated and on what basis (a similar past block, a published open-source tapeout log).
4. Sum per role and per scenario, and use one loaded monthly cost `[A#]` unless the team has role-specific rates.
5. Put the table under `## People plan`; put the total people-months into the `People` line of the inputs file.

## 4. What "open" changes, and what it does not

- Removes: EDA licence fees, PDK NDAs, IP fees for open IP.
- Keeps: people (usually the largest pilot cost), compute, boards, packaging, shipping, and the learning curve of a new flow.
- Adds: shuttle-specific constraints (tile or slot area, IO count, schedule fixed by the programme) and terms (open-source publication of the design, ownership or resale limits on the chips).

## 5. Production (deferred track) elements

Mask set, engineering wafers, commercial EDA, interface IP, package design, ATE program and hardware, qualification (S15 on the deferred track) and production test development. Without a quote, enter each as an `[A#]` estimate labelled as such, with a low and high value for the sensitivity table. Never present an estimate as a quote.

## 6. Contingency

Each scenario carries a contingency fraction as an `[A#]` assumption. Justify it by maturity: a first pilot on a new flow carries more uncertainty than a repeat run; a production estimate without quotes carries more than one with quotes.

## 7. Break-even, payback and cost per adopter

With unit revenue (`business_model` `commercial`):

- Unit margin = ASP − unit cost (both tagged; ASP from market sizing).
- Break-even volume = ceil(total NRE ÷ unit margin), as the script computes.
- Years of SOM volume = break-even volume ÷ (SOM value ÷ ASP). A result longer than the product's life is a finding for the business case, not a rounding detail.
- Break-even ignores the time value of money and the cost of capital; say so when the result is used for a go/no-go.

For an IP licensor (`ip-licensing`):

- Fee licensees = ceil(total NRE ÷ licence fee): how many licensees the fees alone need.
- NRE left = max(0, total NRE − licence fee × expected licensees); royalty-bearing units = ceil(NRE left ÷ royalty per unit), as the script computes from `[scenario.licensing]`.
- Compare the licensees with the licence-fee SOM and the units with the royalty SOM (licensee shipments) from market sizing; royalties arrive only after licensees ship, so state the lag.

Without unit revenue (`open-source`, `academic`, `internal`):

- **Cost per adopter** = total NRE ÷ adopters (designs, tape-outs, users, student teams, internal product lines), from an `[scenario.adoption]` block with the adoption SOM as the count.
- Compare it with the licence, royalty or kit cost an adopter would otherwise pay (the displaced value from market sizing), or with the cost per user of the alternative the sponsor would fund.
- Payback does not apply; do not add an invented price to make it compute.

### Automotive (`automotive` true)

- Add a `Qualification` line for the AEC-Q100 campaign at the temperature grade the market needs (Grade 0 is -40 °C to 150 °C, Grade 1 -40 °C to 125 °C, Grade 2 -40 °C to 105 °C, Grade 3 -40 °C to 85 °C; All About Circuits, 2020-05-29, https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/).
- Functional-safety work (ISO 26262: safety analysis, safety manual, assessment) goes into People, and any external assessment into Other.
- Automotive products are supported for longer than consumer parts: size the people plan and the break-even horizon for the lifetime the market sizing assumes, stated as `[A#]`.

## 8. `nre_model.py` reference

```text
python3 nre_model.py INPUTS.toml [--json]
```

| Exit | Meaning |
| --- | --- |
| 0 | Success (unused-tag warnings, if any, go to stderr) |
| 1 | Invalid inputs; every error is listed |
| 2 | File unreadable or invalid TOML |

| Table | Keys |
| --- | --- |
| `[meta]` | `currency` (three letters, default USD) |
| `[tags]` | `S1 = "source with URL and retrieval date"`, `A1 = "assumption with reasoning"` |
| `[fx]` (optional) | `EUR = { value = rate to meta.currency, tag = "A#" }` |
| `[[scenario]]` | `id` (lower-case slug), `name`, tagged `contingency` (fraction), optional `kind` (`open-shuttle`, `commercial-shuttle`, `fpga`, `none`, `production`), optional tagged `rounds` (whole number of at least one) |
| `[[scenario.line]]` | `category` (one of the categories in section 2), `item`, tagged `quantity`, tagged `unit_cost`, optional `currency`, optional tagged `minimum`, optional `per_round = true` (needs `rounds`) |
| `[scenario.economics]` (optional) | tagged `asp`, tagged `unit_cost` (both in meta.currency) |
| `[scenario.adoption]` (optional) | `label` (one adopter, such as `tape-out`), tagged `count` (above zero) |
| `[scenario.licensing]` (optional, `ip-licensing`) | tagged `licence_fee` (per licensed design, above zero), tagged `licensees` (whole number; needs `licence_fee`), tagged `royalty` (per licensee unit, above zero); at least one of `licence_fee` and `royalty` |

A tagged value is `{ value = 1.0, tag = "A1" }`, or `{ value = 1.0, tag = ["S1", "A1"] }` when a source and an assumption both stand behind it.

Output: per scenario a cost table (line cost = charged quantity × unit cost × rate × rounds for per-round lines, with the tags behind it), subtotal, contingency and total; a category roll-up with shares; break-even when economics are given; cost per adopter when an adoption block is given; with a licensing block, the licensees whose fees alone recover the NRE, the NRE left after the expected fees and the royalty-bearing units that recover it; notes (for example Silicon lines in an `fpga` scenario); and a comparison table across scenarios with their kinds.

## 9. Adapting to a non-ML SoC

The categories and method stay. The IP list changes (for example crypto accelerators, secure-element IP, analog front ends), and the people plan follows that SoC's teams.
