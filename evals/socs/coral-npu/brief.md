# Concept brief: Project Wren

**Concept date:** 2025

## Problem and opportunity

Always-on, ambient AI on battery-powered personal devices (earbuds, smartwatches, AR glasses, small IoT sensors) is held back by three problems:

- **Performance gap.** Useful models, now including small language models, do not fit the energy budget of a device that must run all day on a tiny battery.
- **Fragmentation.** Each device family uses a proprietary NPU with its own compiler, so every model must be re-optimised for every chip.
- **User trust.** People want personal data processed on the device and kept secure.

The research arm of a large technology company wants to publish an open NPU architecture based on standards, with a full software stack, which silicon partners can adopt without royalties.

## Target users and deployment

- SoC vendors building processors for wearables, hearables and IoT devices. The first production silicon will come through a partner.
- ML developers who deploy models from the mainstream training frameworks and do not want to hand-tune for each chip.

## Constraints known at concept time

- Built on the open RISC-V instruction set and its standard extensions, not a proprietary ISA. Programmable in plain C with a simple run-to-completion model.
- A compiler path from the mainstream ML frameworks through open compiler infrastructure.
- Released as IP under a royalty-free open-source licence. Partners integrate it into their own SoCs at modern process nodes.
- Energy per inference is the main figure of merit: the design must be suitable for always-on operation from a small battery.
- Target workloads run from sensing, audio and vision models up to small transformer models.
- Scalable to larger configurations later. Security and memory safety are part of the design.

## What success looks like

Partner production silicon ships. Models compile from the main frameworks without hand-tuning. Energy efficiency is clearly suited to always-on ambient sensing. An ecosystem of silicon vendors and developers forms around one open architecture.
