# Software Engineering Intern take-home: Retirement What-If Explorer

At Argus, we build interactive financial tools where responsiveness and numerical
trust both matter. Fast interfaces are useless if _the numbers silently drift,
and exact models are painful to use if every interaction stalls_.

This repository contains a starter **Retirement What-If Explorer**: a Python
(FastAPI) simulation engine and a minimal Next.js (React + TypeScript +
Tailwind CSS) frontend shell.

A household enters their baseline retirement plan (starting balances across
cash, bonds, and equities; annual spending; inflation; target asset weights;
and horizon) and explores **120 what-if adjustments** (spending changes,
allocation shifts, and equity glidepaths) evaluated across **2,000 Monte Carlo
return paths** to see which options meet their retirement success target and how
each option compares to their current plan.

## The problem

Right now, the starter app only exposes a bare "Run What-If Exploration" button
that dumps the top 15 rows, and clicking it takes roughly **20–30 seconds**
before anything renders.

We want an interactive What-If Explorer that actually feels immediate to use:
adjusting baseline assumptions, filtering or comparing options, and inspecting
individual what-ifs **without changing the answers**.

## Your task

1. **Design and build a responsive interactive What-If Explorer UI** in `web/`
   (Next.js, React, TypeScript, Tailwind CSS) backed by the FastAPI service in
   `backend/`. We care about **UX/UI taste, clarity, and affordances**: design
   an interface that makes retirement trade-offs (survival probability,
   spending impact, median ending wealth, downside P10 tail, and shortfall)
   immediately legible and intuitive to explore.
   - **Core:**
     - Edit key baseline plan parameters (e.g., annual spending, starting
       balances, target equity share, success threshold) with clear controls
       and affordances, seeing updated results without the UI freezing or
       displaying stale responses. Note that
       `target_cash_share + target_bond_share + target_equity_share` must sum to
       `1.0` (e.g., adjust bond share when equity share changes, keeping cash
       fixed), and omitting `options` in `POST /api/explore` regenerates the
       default catalog for the plan's `horizon_years`.
     - Explore, filter, sort, and compare all 120 what-if options against the
       baseline plan (deltas in success rate, median ending balance, downside
       P10 balance, shortfall, and target-threshold status), and click an option
       to inspect its comparison details.
   - **Optional (if you want to go further):** build a custom single-option
     what-if builder backed by `POST /api/preview`.
2. **Make the experience feel instant while preserving exact starter outputs.**
   Before changing engine code, measure where time is actually going. Identify
   the model's behavioral invariants and build the verification and benchmarking
   checks needed to prove that your faster implementation reproduces the
   reference outputs across all 120 options and edge cases.
3. **Document your evidence and trade-offs** in `FINDINGS.md`.

Prioritize a cohesive, fast, verified product experience (think: thoughtful visual
hierarchy, intuitive interactive affordances, snappy uncached recalculation,
and solid correctness proof) rather than unrelated infrastructure (no
authentication, database, or deployment setup needed).

## Setup

Requires Python 3.11+ with [`uv`](https://docs.astral.sh/uv/) and Node.js 20+
with [`pnpm`](https://pnpm.io/) (`corepack enable` if `pnpm` is not installed
globally). Run the commands below from `Software Engineering Intern/`.

### Backend (`backend/`)

```sh
cd backend
uv sync --frozen
uv run pytest -q
uv run uvicorn app.main:app --reload --port 8000
```

- API at http://localhost:8000, OpenAPI docs at http://localhost:8000/docs.
- Starter endpoints:
  - `GET /api/health` — liveness check.
  - `GET /api/defaults` — default household plan, what-if catalog (optional `?horizon_years=`), scenario count, and seed.
  - `POST /api/explore` — evaluates and ranks all what-if options against the base plan.
  - `POST /api/preview` — evaluates a single what-if option against the base plan.

### Frontend (`web/`)

In a second terminal:

```sh
cd web
pnpm install --frozen-lockfile
pnpm dev
```

- Frontend at http://localhost:3000.
- Set `NEXT_PUBLIC_API_URL` if you run the backend on a different port.

## Notes on verification

`backend/tests/test_smoke.py` only runs a tiny 5-scenario smoke check and basic
validation checks. Passing it does **not** prove correctness, invariant
preservation, or equivalence on the full 2,000-scenario workload. We
intentionally leave the profiling, benchmarking, and equivalence checks for you
to build because we want to see your engineering judgment in how you measure
performance and verify correctness. Keep your verification tests runnable via
`uv run pytest`.

Keep the existing HTTP endpoints (`/api/defaults`, `/api/explore`, `/api/preview`)
backward-compatible so reviewers can test your server directly. You may refactor
internal Python modules, add endpoints, or add dependencies; justify any added
dependency (including startup/build overhead and operational trade-offs) in
`FINDINGS.md`. Preserve the exact numerical outputs of the starter engine.

## Deliverables

Put `FINDINGS.md` next to this README and commit your work on a branch.

**Default: submit a pull request in your own fork** and email its link to
[aman@getargus.tech](mailto:aman@getargus.tech). **DO NOT OPEN A PR HERE!**
Alternatively, email a git patch (`git format-patch main`) or ZIP archive. If
something in the starter setup is unclear or broken, reply to your invitation
email.

Include in `FINDINGS.md`:

1. **Baseline measurements.** Where the time went before you changed anything
   (captured profiling/timing data, workload, and machine/environment details).
2. **Invariants and correctness proof.** The simulation invariants you
   identified, how you verified that your optimized code matches the original
   across all 120 options, and the exact command(s) to reproduce your check.
3. **Before/after numbers.** End-to-end API and UI responsiveness numbers before
   and after each major optimization step. Report **uncached** latency for a
   modified `HouseholdPlan` (not just repeated calls to the default plan),
   alongside any warm-cache timings if you add caching.
4. **What you rejected and what comes next.** Approaches you considered or tried
   and ruled out (and why), remaining limitations, and what you would change if
   this needed to handle **10x the scenarios (20,000 paths)** or a much larger
   option catalog.

Your invitation email states the submission deadline. We assess your product
and UI/UX judgment, engineering evidence, verification rigor, and working core.
Note briefly what you prioritized and what you chose to leave undone.

## On AI assistance

AI assistance is welcome for code, UI scaffolding, and investigation. We are
interested in the evidence behind your measurements, how you verify your
changes, and your understanding of their limitations. Briefly disclose what
assistance you used and what you personally checked.

Write `FINDINGS.md` yourself: your evidence, your numbers, your rejected
approaches, in your own words. Do not delegate its authorship to an AI tool.
Be prepared to walk through your code, live-test your UI, and reason about
extensions to the model in our follow-up conversation.
