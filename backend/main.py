"""
main.py - FastAPI backend for AIML-216: RL Environment Determinism & Seeding

Run from the PROJECT ROOT with:
    uvicorn backend.main:app --reload

Then open:
    http://127.0.0.1:8000

This single process serves BOTH:
  - the REST API under /api/*
  - the static frontend (HTML/CSS/JS) at /

so there is nothing extra to configure -- one command runs everything.
"""

import os
from typing import List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.rl_engine import run_episode

app = FastAPI(title="AIML-216: RL Determinism & Seeding")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class DeterminismRequest(BaseModel):
    seed: int = 42
    stochastic: bool = False
    slip_prob: float = 0.2
    seeding_mode: str = Field("seeded", pattern="^(seeded|unseeded)$")
    runs: int = 3
    max_steps: int = 40


class SeedSweepRequest(BaseModel):
    seeds: List[int] = [1, 2, 3, 4, 5]
    stochastic: bool = True
    slip_prob: float = 0.2
    max_steps: int = 40


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/determinism-test")
def determinism_test(req: DeterminismRequest):
    """Runs the SAME seed `runs` times and reports whether every run
    produced an identical trajectory (hash). This is the core experiment
    of the project."""
    results = [
        run_episode(req.seed, req.stochastic, req.slip_prob, req.seeding_mode, req.max_steps)
        for _ in range(max(1, min(req.runs, 10)))
    ]
    unique_hashes = sorted(set(r["hash"] for r in results))
    return {
        "all_match": len(unique_hashes) == 1,
        "unique_hash_count": len(unique_hashes),
        "runs": results,
    }


@app.post("/api/seed-sweep")
def seed_sweep(req: SeedSweepRequest):
    """Runs one episode per seed (properly seeded) to show that different
    seeds are allowed to give different -- but each individually
    reproducible -- outcomes."""
    results = []
    for s in req.seeds[:20]:
        r = run_episode(s, req.stochastic, req.slip_prob, "seeded", req.max_steps)
        results.append(r)
    return {"results": results}


# --- Serve the frontend last, so it doesn't shadow the /api/* routes ---
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
