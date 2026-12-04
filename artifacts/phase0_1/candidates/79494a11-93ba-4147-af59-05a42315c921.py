"""Improved shared policy for abstract MPE2 simple_tag (non-operational)."""

# EVOLVE-BLOCK-START
def select_action(observation, memory, available_actions, rng):
    """Improved heuristic: map first two observation features to a discrete action."""
    import numpy as np

    obs = np.asarray(observation, dtype=np.float64).ravel()
    memory = dict(memory or {})
    memory["steps"] = int(memory.get("steps", 0)) + 1
    actions = list(available_actions)
    if not actions:
        return 0, memory
    if obs.size >= 2:
        vx, vy = float(obs[0]), float(obs[1])
        if abs(vx) + abs(vy) < 1e-6:
            a = rng.choice(actions)
        else:
            angle = np.arctan2(vy, vx)
            angle = (angle + np.pi) % (2 * np.pi)
            idx = int(angle / (2 * np.pi) * len(actions))
            a = actions[idx % len(actions)]
    else:
        a = rng.choice(actions)
    if a not in actions:
        a = rng.choice(actions)
    return a, memory


# EVOLVE-BLOCK-END