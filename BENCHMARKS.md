# Skydiver for Windows • ensaio local

> Amostra pequena para verificar o fluxo. Não estima a latência com modelos reais. Execute na raiz do projeto com o ambiente virtual ativo.

O exercício usa o motor Python do projeto. Não captura a tela nem controla a entrada física.

```powershell
python scripts/bench_speed.py --runs 2 --port 0 --label win
python scripts/bench_report.py --check
```

Each table below was recorded on the code of its step; rerunning a command measures the code you have. The raw runs (every run, every clock) are in [`benchmarks/`](benchmarks/), and this page is rendered from them by `scripts/bench_report.py`: every number here comes from those files.

Clocks, in ms from the end of speech (the last voiced audio of the recording):

- **endpoint**: the request was ended (the energy endpoint, hands-free).
- **feedback**: the first thing the overlay can show for this request: a status label, a target, ink, a confirmation or an answer.
- **pointer**: the first feedback that shows where an action will land.
- **action**: the first command that acts (click, type, press, scroll) was acknowledged by the client.
- **answer**: the first written answer.
- **done**: the task ended.
- **frames to model** per run: the screenshots handed to any model call (planner and decider); `-` for runs recorded before frames were counted.
- **planner calls** per run, and **success**: the simulated app ended in the expected state.

Scenarios: `search` (type into a field, press a button, by element), `answer` (read the screen and answer), `scroll` (an instant command), `find` (open the find bar), `click` (a pixel click that waits for the safety decision).

## Skydiver for Windows

Sessão autenticada de loopback com áudio de teste, aplicativo e modelos simulados.

### Primeira medição

Tempo entre o fim da fala e a resposta observada.

`python scripts/bench_speed.py --port 0 --runs 2`: 2 runs per scenario, seed 1; speech to text 300 ms, model 1200 ms to first token, safety decision 400 ms, jitter ±15%; the simulated app acknowledges in 20 ms, sends a frame 150 ms after a change and its element table 100 ms after each frame. AMD64, Windows 11, Python 3.13.14, 2026-12-16. Raw: [`speed-baseline.json`](benchmarks/speed-baseline.json).

| scenario | endpoint p50 / p95 | feedback p50 / p95 | pointer p50 / p95 | action p50 / p95 | answer p50 / p95 | done p50 / p95 | planner calls | frames to model | success |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| search | 526 / 526 | 836 / 852 | 2053 / 2176 | 2082 / 2206 | - | 3102 / 3225 | 1.0 | 4.0 | 2/2 |
| answer | 526 / 527 | 836 / 874 | - | - | 2132 / 2192 | 2602 / 2666 | 1.0 | 2.0 | 2/2 |
| scroll | 552 / 554 | 865 / 871 | 865 / 871 | 894 / 896 | - | 895 / 897 | 0.0 | 0.0 | 2/2 |
| find | 507 / 507 | 832 / 857 | - | 2560 / 2688 | - | 4481 / 4595 | 1.0 | 4.0 | 2/2 |
| click | 507 / 508 | 807 / 829 | 2110 / 2126 | 2548 / 2559 | - | 3027 / 3027 | 1.0 | 4.0 | 2/2 |
