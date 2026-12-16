**English** · [Português (Brasil)](BENCHMARKS.pt-BR.md)

# Local Windows benchmark

[Results table](BENCHMARKS.md#primeira-medição) · [Recorded run](benchmarks/speed-baseline.json) · [Project](README.md)

This small sample checks the request flow over authenticated loopback. It uses test audio, a simulated app and simulated models. It never captures your screen or controls physical input. It cannot predict live model latency. Run from the project root with your virtual environment active.

```powershell
python scripts/bench_speed.py --runs 2 --port 0 --label win
python scripts/bench_report.py --check
```

Each scenario runs twice in the recorded baseline. Timings are milliseconds from the end of speech. The table shows the median (p50) and the 95th percentile (p95). The raw report is generated from the run files. A new run measures the current checkout.

- **endpoint** — Request closed by the hands-free detector
- **feedback** — First visible response in the overlay
- **pointer** — First indication of the target
- **action** — Client acknowledgment of the first action
- **answer** — First written response
- **done** — Task ended
- **planner calls** — Planner calls per run
- **frames to model** — Screenshots submitted to model calls per run
- **success** — Simulated app reached its expected final state

Scenarios cover search, screen questions, scrolling, opening the find bar and a click that waits for the safety decision.
