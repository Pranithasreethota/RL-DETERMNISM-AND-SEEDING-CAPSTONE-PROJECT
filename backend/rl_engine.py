"""
rl_engine.py
------------
A small, self-contained "GridWorld" reinforcement-learning environment used
to demonstrate the concept of DETERMINISM and SEEDING in RL environments.

Why a custom environment instead of Gymnasium/OpenAI Gym?
  - Zero external dependencies (no internet download needed).
  - Full control over every source of randomness, so we can clearly show
    the difference between a properly-seeded (reproducible) run and an
    unseeded (non-reproducible) run.

Two sources of randomness exist in this environment:
  1. The AGENT's action selection (here: a random policy).
  2. The ENVIRONMENT's transition function, which can optionally be
     "stochastic" (the agent's action has a chance to be overridden by a
     random slip, similar to FrozenLake's slippery ice).

seeding_mode:
  - "seeded"   -> both sources of randomness are driven by a local
                  random.Random(seed) instance. Same seed => same
                  trajectory, every single time. This is the correct way
                  to build reproducible RL experiments.
  - "unseeded" -> both sources of randomness use Python's global `random`
                  module without ever calling random.seed(). The global
                  module's internal state keeps advancing between calls,
                  so even though the caller supplies the same "seed"
                  value, it is never actually used -> different
                  trajectories on every run. This mirrors a very common
                  real-world bug in RL codebases.
"""

import random
import hashlib
import json


ACTIONS = {0: "UP", 1: "DOWN", 2: "LEFT", 3: "RIGHT"}


class GridWorldEnv:
    """A minimal NxN grid world: agent starts top-left, goal bottom-right."""

    def __init__(self, size=5, stochastic=False, slip_prob=0.2, seed=None):
        self.size = size
        self.stochastic = stochastic
        self.slip_prob = slip_prob
        self.start = (0, 0)
        self.goal = (size - 1, size - 1)
        self.rng = random.Random(seed)  # only used when seeding_mode == "seeded"
        self.pos = self.start
        self.steps = 0

    def _move(self, pos, action):
        x, y = pos
        if action == 0:      # UP
            y = max(0, y - 1)
        elif action == 1:    # DOWN
            y = min(self.size - 1, y + 1)
        elif action == 2:    # LEFT
            x = max(0, x - 1)
        elif action == 3:    # RIGHT
            x = min(self.size - 1, x + 1)
        return (x, y)

    def step(self, action, rng_source):
        """rng_source is either self.rng (seeded mode) or the global
        `random` module (unseeded mode)."""
        actual_action = action
        if self.stochastic and rng_source.random() < self.slip_prob:
            # the environment "slips" and executes a random action instead
            actual_action = rng_source.choice([0, 1, 2, 3])

        self.pos = self._move(self.pos, actual_action)
        self.steps += 1

        done = self.pos == self.goal or self.steps >= 200
        reward = 10.0 if self.pos == self.goal else -1.0
        return self.pos, actual_action, reward, done


def run_episode(seed, stochastic, slip_prob, seeding_mode, max_steps=40):
    """Runs one full episode and returns the trajectory plus a hash that
    uniquely fingerprints it, so two runs can be compared for equality."""

    env = GridWorldEnv(size=5, stochastic=stochastic, slip_prob=slip_prob, seed=seed)

    if seeding_mode == "seeded":
        env_rng = random.Random(seed)
        policy_rng = random.Random(seed + 1_000_003)  # separate stream, still deterministic
    else:
        # Intentionally IGNORES `seed` -- uses the shared global module,
        # whose state depends on everything that has run before it in
        # this process. This is what "forgetting to seed" looks like.
        env_rng = random
        policy_rng = random

    trajectory = []
    state = env.pos
    total_reward = 0.0

    for i in range(max_steps):
        action = policy_rng.choice([0, 1, 2, 3])
        next_state, actual_action, reward, done = env.step(action, env_rng)
        trajectory.append({
            "step": i,
            "state": list(state),
            "chosen_action": ACTIONS[action],
            "actual_action": ACTIONS[actual_action],
            "slipped": action != actual_action,
            "reward": reward,
            "next_state": list(next_state),
        })
        total_reward += reward
        state = next_state
        if done:
            break

    fingerprint_source = json.dumps(trajectory, sort_keys=True).encode("utf-8")
    traj_hash = hashlib.sha256(fingerprint_source).hexdigest()[:16]

    return {
        "seed_requested": seed,
        "seeding_mode": seeding_mode,
        "stochastic": stochastic,
        "trajectory": trajectory,
        "steps_taken": len(trajectory),
        "total_reward": total_reward,
        "reached_goal": state == env.goal,
        "hash": traj_hash,
    }
