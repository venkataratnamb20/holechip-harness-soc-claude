# Concept brief: Project Lynx

**Concept date:** 2017

## Problem and opportunity

Deep-learning inference is moving out of the data centre and into consumer and IoT devices: smart cameras, home assistants, drones and small robots. An SoC team that wants neural-network inference today has three poor options. It can license a closed, royalty-bearing accelerator, design one from scratch, or run the models slowly on the CPU or GPU. Each accelerator vendor has its own programming model, so software does not carry over from one chip to the next.

The sponsor, a large and established processor company, wants to publish a free, open and standard inference accelerator architecture. Anyone should be able to drop it into an SoC. The goal is to grow an ecosystem around one architecture and make it the default way to run convolutional networks at the edge.

## Target users and deployment

- SoC architects at chip companies, start-ups and universities who integrate an inference block next to an application processor.
- First product point: the smallest, cheapest variant, for cost-sensitive IoT devices where die area and DRAM bandwidth are scarce and the accelerator shares system memory with the host. Larger variants for premium devices will come later from the same architecture.
- Workloads: image classification and detection networks, inference only. Training stays in the data centre.

## Constraints known at concept time

- Open RTL, documentation, verification environment and Linux driver, under a permissive licence with a patent grant.
- Configurable and scalable, so integrators can trade area against performance.
- Delivered as soft IP: it must run in simulation and on FPGA and synthesise in any ASIC process. No foundry is assumed.
- Simple, standard bus interfaces so it fits existing SoC interconnects, with the host CPU doing the scheduling.
- Budget: funded internally as an ecosystem investment, not sold per unit.

## What success looks like

Third parties tape out chips that contain it. An FPGA reference flow and the driver work end to end. The smallest variant fits comfortably in a low-cost IoT SoC. The architecture becomes the reference point for edge inference.
