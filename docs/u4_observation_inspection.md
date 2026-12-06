# U4 — Shared observation inspection

U3 baseline 760bb97, CI 47675083247: all three jobs passed. U4 defines protocol-discriminated observation identities using the selected record identity, content hash and native observation coordinates. Representation and stationary sensing use a shared readout and bounded index navigation. View controls only select existing recorded observations; no new computation, controller, physical trajectory or cross-protocol clock is introduced.

The representation model selector is deliberately separate from observation identity. A sensing observation identifies condition, seed, recorded sample and channel, not its presentation geometry. Existing owners remain authoritative. Full migration of legacy observations, persisted instrument archive loading and server-side canonical identity services are deferred. New Playwright coverage verifies identity continuity and index selection in both protocols; CI is required before acceptance.
