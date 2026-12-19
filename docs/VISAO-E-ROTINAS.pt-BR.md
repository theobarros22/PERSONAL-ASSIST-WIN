[English](VISAO-E-ROTINAS.md) · **Português (Brasil)**

# Visão, voz e rotinas no Windows

Base observada em 16/12/2026 · `2112113` · [Contrato de paridade](PARIDADE.pt-BR.md) · [Casos Windows](CASOS-WINDOWS.md)

**V1 implementada no Live.** Depois de uma ação, [check](../src/freefall/live/agent.py#L633) exige uma imagem recebida mais de 150 ms após o retorno do comando. Se nenhum quadro atender ao critério em 1,2 s de espera, a resposta é inconclusiva, sem chamar o avaliador nem repetir a ação. No ensaio local, espere `check.1.model_received = []` e nenhuma resposta para 1,0 s, depois `check.2.model_received = [2]` e `yes` para 2,3 s. A tabela registra o diagnóstico original.

**Origem das imagens.** Com `capture.origin`, o cliente informa `generation` e `reused` junto à sequência. Uma leitura nova pode repetir os mesmos pixels. Se qualquer janela da composição vier do cache, a geração fica igual e a imagem não comprova o resultado da ação. O motor aguarda os metadados correspondentes antes de liberar os pixels e desconta o tempo conhecido entre captura e envio. Clientes antigos continuam compatíveis, sem prova da origem. A fila do sistema, o transporte e uma troca de alvo com retorno entre observações ainda podem afetar a confirmação.

**V2 no filtro de janela.** No modo privado, a consulta de acessibilidade do cliente Windows volta a enumerar as janelas visíveis do processo autorizado e converte as áreas para pixels do último recorte. Lista vazia ou inválida invalida aquela resolução. O filtro retém os quadros até uma confirmação válida. Passados 2 s, o bloqueio é definitivo para esse ensaio, mesmo sem novos quadros. O diagnóstico deve indicar verdadeiro, falso, verdadeiro. O filtro adicional é instalado pelo ensaio privado em `bench_live.py`. A captura nativa continua responsável pela máscara. A enumeração pode mudar entre consultas. Uma janela real minimizada sem nova consulta ou quadro continua pendente de validação.

**A2 no resolvedor do Live.** A [etapa de acessibilidade](../src/freefall/live/resolve.py) passa a comparar os papéis da UI Automation do Windows (`button`, `field`) além dos papéis `AX*` do macOS, ignora caixa e acentos e entende palavras de papel e ordinais em português (`campo`, `botão`, `segundo`, `último`). Vence o elemento cujo nome inteiro é o que o usuário disse, desconsiderando apenas palavras de preenchimento ("aperte o botão Voltar" → "Voltar") e dicas de atalho ("Negrito (Ctrl+B)"). O resolvedor recusa, e nem o seletor nem o modelo visual podem adivinhar, quando dois elementos habilitados têm o mesmo nome, quando o único correspondente está desativado ou quando só um rótulo de comando mais longo corresponde ("Salvar como" para "Salvar", "Enviar cópia" para "Enviar"). O modelo do Live recebe o motivo e a instrução de perguntar ao usuário. Nos 96 pedidos rotulados das 32 árvores reais do Windows 11 em [`real_ui_trees.json`](../benchmarks/fixtures/real_ui_trees.json), o acerto na primeira ação desta etapa passou de 59,4% (33 cliques errados) para 95,8% (3 cliques errados e 1 recusa de clique esperado): `PYTHONPATH=src python benchmarks/resolver_first_action.py`. O cabeçalho de uma coluna de lista agora vence as células da própria coluna que repetem o nome dele (um botão e duas ou mais células com o mesmo identificador de automação logo abaixo, dentro da largura dele): "click Tamanho" no Explorer clica no cabeçalho em vez de recusar por empate, e o acerto sobe para 96,9% (nenhuma recusa de clique esperado, cliques errados continuam 3). Qualquer outro empate continua recusado. Os cliques errados restantes são deliberados: um campo é alvo válido nesta etapa (o conjunto o trata como não clicável para o clique instantâneo) e um identificador de automação ("File" no menu "Arquivo") continua valendo. Medição local e sintética, sem captura, modelo ou entrada. A revalidação de janela e elemento antes do passo seguinte não muda.

As medições são locais e sintéticas. O ensaio usa dados simulados, sem captura de tela, chamadas a provedores ou injeção de comandos.

## Repetir antes de alterar o produto

Com o ambiente do [README](../README.pt-BR.md) pronto, execute na raiz em PowerShell. A primeira ferramenta descreve o comportamento atual, inclusive defeitos. Saída 0 significa que o diagnóstico terminou. A segunda também exige igualdade entre os pixels produzidos pelos dois caminhos.

```powershell
$env:PYTHONPATH = "$PWD\src"
$env:FREEFALL_WINDOWS_E2E = "0"
& .\.venv\Scripts\python.exe scripts\probe_windows.py
if ($LASTEXITCODE) { throw "Falha no ensaio Python" }
New-Item -ItemType Directory -Force .scratch | Out-Null
rustc --edition=2021 -O -A dead_code scripts\ensaio_video.rs -o .scratch\ensaio_video.exe
if ($LASTEXITCODE) { throw "Falha na compilação" }
& .\.scratch\ensaio_video.exe
if ($LASTEXITCODE) { throw "Falha no ensaio de pixels" }
```

### Achados e resultados esperados

| Caso | Resultado observado em [probe_windows.py](../scripts/probe_windows.py) | Critério de aceite |
| --- | --- | --- |
| V1 · [Verificação visual](../src/freefall/live/agent.py#L633) | Ação em 2,0 s. Após espera simulada sem imagem nova, o avaliador recebeu o quadro de 1,0 s. O controle positivo recebeu o de 2,3 s. O avaliador fictício sempre responde sim. | No primeiro caso, zero avaliações e resultado inconclusivo. No segundo, avaliar somente o quadro posterior. Cobrir atraso do reconhecimento do comando, troca de alvo e interrupção. |
| V2 · [Janela autorizada](../src/freefall/privacy.py#L105) | Mesmo JPEG sintético 128 × 80. O filtro permitiu, recebeu lista vazia de janelas e permitiu de novo. Após reaprender a região também permitiu. | Esperar verdadeiro, falso, verdadeiro. Invalidar só a geometria afetada, reter até confirmação e bloquear após o prazo. Testar outras dimensões, minimização e retorno. O ensaio isola o filtro utilizado em [bench_live.py](../src/freefall/bench_live.py#L504). Não demonstra exposição real na captura nativa. |
| A1 · [Lote Live](../src/freefall/live/agent.py#L567) | Para 12 e 13 pedidos o despachante falso recebeu 12 e ambos retornaram sucesso. | Validar o lote inteiro antes da primeira ação. Aceitar 12, recusar 13 com zero despachos e erro explícito. Testar texto multilinha, lista, cancelamento e reentrega. Conferir desenho separadamente. |
| A2 · [Rótulo em português](../src/freefall/live/resolve.py#L155) | Há apenas “Salvar como”. Tanto “Salvar” quanto “Salvar como” retornaram esse botão. | Aceitar o alvo exato. Pedir esclarecimento para substituição, empate ou controle desativado. Testar “Enviar” e “Enviar cópia”, caixa, acentos, ordem da lista e painel sobreposto. A etapa seguinte precisa revalidar janela e elemento. |
| R1 · [Rotina](../src/freefall/server/routines.py#L73) | O último passo com autorização e `skipped=True` terminou em `done`, igual ao controle normal. Foi simulada a resposta do despachante. | Interromper, preservar o último ponto confirmado e não contar o passo omitido. Repetir com interrupção no meio de dois passos e verificar zero envios posteriores. |
| W1 · [Caminho local](../src/freefall/open_links.py#L29) | A validação de links recusou um caminho absoluto com letra de unidade. | Separar caminho de unidade do esquema de URL na classificação e na validação. Conservar as restrições de destino, exigir confirmação de efeitos sensíveis e testar as duas barras, caminho relativo à unidade e protocolo desconhecido. |

## Vídeo da tela · P03, P06, P09 e P10

[Protótipo Rust](../scripts/ensaio_video.rs) versus [redimensionamento atual](../clients/windows/src/frame.rs#L133). Pixels BGRA determinísticos, compilação otimizada, duas rodadas de aquecimento e 30 amostras por método com ordem alternada. Cópia de entrada fora do cronômetro. Comparação byte a byte em 2 × 2, 38 × 14 e 3840 × 2160. Saídas idênticas em todos os pares medidos.

| 3840 × 2160 → 1920 × 1080 | Mediana | p95 |
| --- | ---: | ---: |
| Redimensionamento atual | 45,6176 ms | 103,3344 ms |
| Média inteira por canal em blocos de 2 × 2 | 9,1092 ms | 25,5538 ms |

Na repetição com os arquivos desta branch a mediana passou de 52,1542 para 11,7577 ms e o p95 de 128,3666 para 30,5899 ms. As duas rodadas indicam ganho de 4,4 a 5 vezes **apenas na etapa de redução**. Havia outros testes em paralelo na primeira rodada. A captura, o JPEG, a transmissão, o modelo e a resposta do aplicativo ficaram fora da medição. Repetir em máquina ociosa e medir de ponta a ponta. Preservar o caminho geral para dimensões ímpares, escalas diferentes ou imagens pequenas. Testar transparência e bordas. O [cliente](../clients/core/src/runner.rs) tem sua própria cadência de atualização. Esta medição não permite inferir FPS.

**Duas decisões diferentes sobre os mesmos pixels.** Em 1920 × 1080, 100 ms após uma tela preta, o [filtro de mudança](../src/freefall/capture/gate.py#L43) ignorou quadrados brancos de 32 e 64 px (0,1259 e 0,5040) e aceitou o de 128 px (2,0144). A função `diff_box` do Live localizou **os três**. Nenhuma das duas indicou mudança no controle estático. Testar texto de progresso, cursor, ruído JPEG e tema escuro antes de mudar o limite global. Reutilizar o cálculo local quando cabível.

### Fila de implementação proposta

Cada linha é um PR independente ou uma série curta. V1 concluída dentro dos limites descritos acima. A1 concluída: `act` e `draw` recusam inteiro um lote com mais de 12 linhas, com zero despachos e erro explícito. Classificação da W1 concluída: letra de unidade (`C:\x`, `C:/x`, `D:arquivo`) é caminho local, não esquema de URL, em Python e no brain Rust; o cliente Windows ainda não tem lançador de apps, pastas ou arquivos. Linha 2, falha das tarefas: quando a tarefa de áudio, de quadros ou de eventos do [LiveAgent](../src/freefall/live/agent.py) termina sozinha (erro no socket do provedor, fluxo de eventos que acaba sem `closed`), o Live encerra uma única vez, com `live.state` `on: false` e o motivo em `error` e `last_error`, as chamadas de ferramenta em curso são canceladas e uma chamada que chegue depois nunca roda. Antes, o Live ficava ligado, surdo, cego ou sem agir, sem nenhum erro registrado. Separar silêncio de indisponibilidade da transcrição continua em aberto. Não misturar as mudanças do cliente de bandeja ou do leitor L1 com estes ensaios.

| Ordem | Mudança | Teste que decide a entrega |
| --- | --- | --- |
| 1 · P03/P09 | V1 e depois V2. Separar imagem recém-capturada de imagem em cache em [capture.rs](../clients/windows/src/win/capture.rs). Propagar origem e geração da captura até a verificação. | Um quadro antigo reenviado com sequência nova continua inelegível. Tela estática com captura saudável não dispara falha. Ao perder a janela, suspender a sessão e informar o motivo. |
| 2 · P07/P08 | A1, A2 e R1 em mudanças isoladas. Tratar falha nas tarefas de áudio, vídeo e eventos em [LiveAgent](../src/freefall/live/agent.py#L277). | Simular falha em cada tarefa, encerramento normal e cancelamento simultâneo. Uma transição para desligado, fila vazia e nenhuma ação tardia. Separar silêncio de indisponibilidade da transcrição. |
| 3 · P03/P10 | Integrar a redução exata por dois após comprovar igualdade. Depois medir reutilização da imagem de cada janela por ciclo e do buffer JPEG. | Verificar identidade da janela, manter pretos os intervalos entre regiões, comparar bytes e p95. Confirmar consumo de memória e tempo entre aquisição e resposta. |
| 4 · P05/P10 | Medir 16 contra 64 **mapeamentos de coordenadas** em [session.rs](../clients/core/src/session.rs#L60). Guardar metadados com geração e prazo, sem guardar imagens adicionais. | Resposta lenta após 17 e 65 quadros. Mudança de monitor, DPI, janela, foco ou processo invalida o alvo. Exigir nova observação antes de agir. Aumentar o limite sozinho amplia o risco de usar geometria vencida. |
| 5 · P06/P11 | Ensinar por demonstração. Gravar apenas eventos autorizados, converter alvos em rótulos e parâmetros editáveis, mostrar prévia em português e pedir confirmação para salvar. | Exemplo em editor fictício — abrir exportação, escolher perfil e acompanhar progresso. Excluir segredos e campos protegidos antes de persistir. Sem gesto bruto quando não houver alvo estável. Permitir apagar e cancelar. |
| 6 · P11 | Retomar rotinas por versão do plano, alvo e modo. Antes do envio registrar pendência. Avançar após confirmação e verificar o efeito antes de concluir. Agendamento fica para depois. | Queda antes/depois do envio e depois da confirmação. Se a resposta se perder, exigir revisão humana. Nunca repetir exportação ou envio incerto. Sem sessão autorizada, PC bloqueado ou rotina alterada, não executar. |
| 7 · P05/P12 | W1 e leitura estruturada de páginas. Primeiro usar acessibilidade do Windows. Integração opcional com navegador isolado apenas com consentimento, em modo leitura inicial. | Ler uma aula de teste com títulos e ordem corretos, ignorar campos protegidos, parar ao trocar de guia. Nenhuma abertura automática do navegador pessoal. Preservar a L1 offline. |
| 8 · P02/P10 | Provedor alternativo opcional somente antes da primeira saída e para falha transitória. Revalidar autorização de compartilhamento, destino e orçamento. | Simular indisponibilidade, resposta parcial e erro de autenticação. Só a primeira situação pode mudar de provedor. Exibir custos medidos, estimados e desconhecidos separadamente. |

**Já existe na base.** Atualização da geometria dos monitores a cada ciclo, espera por nova tabela de elementos, deduplicação por identificador de chamada, composição por linhas e bloqueio de gravação das notas. Preservar. Para a deduplicação, repetir o mesmo identificador durante e depois de uma chamada, depois emitir o mesmo conteúdo com outro identificador. Esperar um efeito no primeiro grupo e novo efeito apenas para a nova intenção.

**Como medir avanço.** Contabilizar sucesso a partir do estado final independente do aplicativo fictício. Registrar separadamente comandos emitidos, confirmados, omitidos, efeitos duplicados, tempo até o primeiro acerto, p50/p95 e custo por tarefa realmente concluída. Rodar ao menos 30 pares sob carga comparável. Uma execução rápida no alvo errado conta como erro.

## Prompt para o agente executor

> Valide a V2 em janela de teste autorizada, com minimização, restauração, múltiplos monitores e mudança de escala. Verifique se a última consulta chega quando a captura para. Não injete entrada. Registre limites antes de ampliar a cobertura.
