# Unified computational discovery — initial vertical slice

This research branch implements an owner-requested, standalone computational
research slice. It does not implement the full agent-centered learning vision,
modify CoAgentics, enable arbitrary generated Python, or reopen general
discovery or generated policy execution. Those existing HOLD boundaries remain.

## Research question

Can native OpenEvolve discover shorter correct computational structures?
The eight-wire sorting-network benchmark changes the actual ordered compare/swap
operations, rather than fitting coefficients. Its seed is a correct 28-comparator
insertion network. Training uses 128 binary inputs; correctness dominates
fitness, then comparator count. Post-run review uses the other 128 binary inputs,
all 256 binary inputs and four integer examples. Exhaustive binary verification
supports correctness of a comparator network via the zero-one principle.
No improvement is claimed until a real recorded native run supports it.

The existing scalar benchmark remains a positive integration control. The
fixed A/B regression remains a separate scientific control, not a discovery engine.

## One discovery workspace

The existing Studio shell opens Program discovery. The benchmark, run,
candidate and observation selection own one experiment context across World,
Computational Engineering and Experimental Evidence. All source is inert text.
The World displays trusted replay outputs, an actual comparator sequence and
recorded fitness; Engineering shows native source and known ancestry; Evidence
shows the source identity, manifest and post-run checks. No fabricated links
are introduced. Native checkpoints may omit candidates. The sorting evaluator
records every invocation that reaches its evaluator ledger, with rejected
syntax and scores; failed generation attempts before evaluator invocation are
not claimed. Historical scalar runs without a pinned evaluator are inspectable
as source but do not have verified replay in this surface.

The same native adapter launches both fixed allowlisted benchmarks. There is
no new simulator, model provider, database or evolutionary framework. New
manifests record benchmark, model, budget and evaluator/config/seed hashes.
Held-out review is shown only after a completed run with matching evaluator.
This is deterministic replay with the same trusted evaluator, not independent
implementation validation. Hashes detect mismatch, not authenticity.

## Acceptance (pending execution)

- Fixture checks validate baseline correctness, rejection, held-out separation,
  manifest gating, missing ancestry and attempt recording.
- Browser fixture exercises shared selection across all three perspectives.
- Run native OpenEvolve against a real local Ollama model, preserve actual
  candidate evidence, compare with the seed, and report results, including
  unsuccessful searches. No synthetic evolutionary results qualify.
- Verify complete CI and live browser behavior before merging.
- Reconcile the larger research roadmap separately: richer computational
  representations, composition and individual/collective research are not yet
  established by this initial non-operational algorithm-discovery slice.
