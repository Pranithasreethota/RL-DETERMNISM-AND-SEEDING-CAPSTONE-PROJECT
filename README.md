# AIML-216 — Reinforcement Learning Environment Determinism and Seeding

A final-year project that demonstrates, hands-on, why **seeding** matters for
building **reproducible** reinforcement-learning experiments — with a working
backend (FastAPI) and a browser frontend (HTML/CSS/JS), running as one app.

No internet access or heavy ML libraries (no Gymnasium/PyTorch) are required —
the environment (a small GridWorld) is implemented from scratch in plain
Python so the whole project installs and runs in under a minute.

---

## 1. What the project does

- A 5x5 **GridWorld**: an agent starts top-left and tries to reach the
  bottom-right goal, taking random UP/DOWN/LEFT/RIGHT actions.
- The grid can optionally be **stochastic** ("slippery"): each step has a
  chance the environment overrides the agent's action with a random one.
- **Determinism Test tab**: run the *same* seed multiple times back-to-back
  and compare a SHA-256 hash of the full trajectory.
  - `seeded` mode → all hashes match, every time (correct engineering).
  - `unseeded` mode → hashes usually differ between runs, even though a
    "seed" value was supplied — this reproduces a common real bug where a
    seed parameter exists but the code never actually uses it.
- **Seed Sweep tab**: run several *different* seeds once each, showing that
  different seeds legitimately give different outcomes — determinism means
  *"same seed → same result"*, not *"every seed → same result"*.
- Every run is visualised as a path on a grid canvas plus a step-by-step
  table (state, action, whether the environment slipped, reward).

## 2. Project structure

```
AIML-216-RL-Determinism/
├── backend/
│   ├── main.py         # FastAPI app: API routes + serves the frontend
│   └── rl_engine.py     # GridWorld environment + episode runner
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
├── .vscode/
│   └── launch.json      # Press F5 in VS Code to run the server
├── requirements.txt
└── README.md
```

## 3. How to run it in VS Code

1. Unzip the project and open the folder in VS Code
   (`File → Open Folder…`).
2. Open a terminal in VS Code (`` Ctrl+` ``) and create a virtual
   environment (recommended):
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS / Linux:
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the app (from the project root):
   ```bash
   uvicorn backend.main:app --reload
   ```
   or simply press **F5** in VS Code (uses the included `.vscode/launch.json`).
5. Open your browser at:
   ```
   http://127.0.0.1:8000
   ```
   Both the frontend and backend are served by this single process — there
   is nothing else to start.

## 4. Suggested experiments to write up in your report

1. Run the Determinism Test with `seeding_mode = seeded`, `stochastic` on,
   `runs = 5`. Confirm all 5 hashes match.
2. Switch to `seeding_mode = unseeded`, keep everything else the same, run
   again. Show that the hashes now differ, and explain *why* (global
   `random` module state vs. a local seeded `Random` instance).
3. Use the Seed Sweep tab with seeds `1..10` to show the spread of rewards
   across seeds, and discuss why RL papers report results averaged over
   multiple seeds rather than a single run.
4. Extend `rl_engine.py`: add NumPy-based randomness or a second stochastic
   element and show the same seeded/unseeded contrast holds.

## 5. Possible extensions (for a stronger submission)

- Swap the custom GridWorld for `gymnasium` (e.g. `FrozenLake-v1`) once
  internet access is available, and compare `env.reset(seed=...)` behaviour
  before/after Gymnasium's own seeding API changes across versions.
- Add a "diff view" that highlights the exact step at which an unseeded run
  first diverges from the first run.
- Persist run history to a small SQLite file and add a history tab.
- Add PyTorch/NumPy seeding (`torch.manual_seed`, `np.random.seed`) to show
  determinism across an actual neural-network policy, not just a random one.
