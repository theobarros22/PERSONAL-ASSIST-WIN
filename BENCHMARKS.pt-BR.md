[English](BENCHMARKS.en.md) · **Português (Brasil)**

# Ensaio local do Windows

[Tabela de resultados](BENCHMARKS.md#primeira-medição) · [Medição registrada](benchmarks/speed-baseline.json) · [Projeto](README.pt-BR.md)

Esta amostra pequena verifica o fluxo de pedidos em uma sessão local autenticada. Usa áudio de teste, aplicativo e modelos simulados. Não captura a tela nem controla a entrada física. Não permite estimar a latência com modelos reais. Execute na raiz do projeto com o ambiente virtual ativo.

```powershell
python scripts/bench_speed.py --runs 2 --port 0 --label win
python scripts/bench_report.py --check
```

A medição inicial inclui duas execuções por cenário. Os tempos são milissegundos desde o fim da fala. A tabela mostra a mediana (p50) e o percentil 95 (p95). O relatório original é gerado a partir dos arquivos de medição. Uma nova execução mede a revisão atual.

- **endpoint** — Pedido encerrado pelo detector de fim de fala
- **feedback** — Primeira resposta visível na sobreposição
- **pointer** — Primeira indicação do alvo
- **action** — Confirmação da primeira ação pelo cliente
- **answer** — Primeira resposta escrita
- **done** — Fim da tarefa
- **planner calls** — Chamadas ao planejador por execução
- **frames to model** — Capturas enviadas ao modelo por execução
- **success** — Aplicativo simulado atingiu o estado final esperado

Os cenários cobrem busca, pergunta sobre a tela, rolagem, abertura da barra de busca e clique que aguarda a decisão de segurança.
