# Persona Lifecycle

This document describes the lifecycle and storage conventions for personas in the dynamic persona MoE RAG system.

## States and Transitions

Personas can exist in the following states:

- **Active**: Currently participating in inference cycles. Located in `src/personas/active/`.
- **Stable**: Proven performers that are not currently active but can be quickly activated. Located in `src/personas/stable/`.
- **Experimental**: Newly created or modified personas being tested. Located in `src/personas/experimental/`.
- **Pruned**: Underperforming personas that have been archived. Located in `src/personas/pruned/tier_1/` or `src/personas/pruned/tier_2/` based on performance tier.

## Movement Between States

- Personas start in the experimental state when first created.
- Based on performance metrics, personas can be promoted to active or stable states.
- Underperforming personas are demoted from active to stable, then to experimental, and finally pruned.
- Pruned personas are moved to tiered folders (tier_1 for recoverable, tier_2 for permanently archived) instead of being deleted.
- Personas can be reactivated from stable or experimental states back to active if needed.

## Metadata Accumulation

Each persona JSON file accumulates metadata over time, including:
- Historical performance metrics
- Activation counts
- Last used timestamps
- Modification history
- Evaluation scores from previous inference cycles

This metadata helps inform future promotion, demotion, and pruning decisions.