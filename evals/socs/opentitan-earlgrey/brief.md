# Concept brief: Project Kestrel

**Concept date:** 2019

## Problem and opportunity

Every server, laptop, network card and IoT device needs a silicon root of trust: a small, dedicated security chip that checks that firmware is authorised at boot, protects secret keys and attests to the device's identity. Today these chips are proprietary black boxes. Customers cannot inspect the design, so they must take the vendor's security claims on trust, and each vendor reimplements the same functions.

A coalition wants an open-source, transparent and high-quality root-of-trust design that anyone can inspect, evaluate and contribute to, and that several manufacturers can build. The coalition is a large cloud company, a non-profit open-hardware engineering organisation, and industrial and academic partners.

## Target users and deployment

- Data-centre platforms: server motherboards, storage, network cards.
- Client devices such as laptops, and consumer equipment such as routers and IoT devices.
- Two delivery forms: a stand-alone discrete security chip on the board, and IP that other SoCs can integrate.

## Constraints known at concept time

- Open-source hardware, firmware and verification collateral under a permissive licence, vendor- and platform-agnostic.
- Built around an open RISC-V microcontroller-class core.
- Commercial-grade quality: complete documentation, verification, reference firmware and a defined device life cycle, suitable for third-party security evaluation and certification.
- Must provide the usual root-of-trust functions: hardware cryptography, secure key storage and derivation, random number generation, protected non-volatile storage, secure boot and attestation. Logical security comes first; how far to harden against physical attacks is still open.
- Must offer the usual microcontroller I/O to talk to a host platform and to flash memory.
- Commercial silicon partners will manufacture it. The process node is not fixed at concept time. Funded by a multi-company consortium.

## What success looks like

Production silicon ships in real products from a commercial manufacturer. Independent evaluators can inspect and assess the design. More than one vendor builds chips from the same open source, and the design becomes the reference open root of trust.
