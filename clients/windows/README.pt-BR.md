[English](README.md) · **Português (Brasil)**

# Skydiver for Windows

O cliente Windows: o núcleo Rust compartilhado (`../core`) mais backends reais
do Windows. Um único binário, `freefall-windows`, conversa com o brain pelo
WebSocket de loopback.

```
freefall-windows [--brain ws://127.0.0.1:8765/v1/session]
                 [--text "..." | --voice-file request.wav | --listen SECONDS]
                 [--mode dry-run|background|guide|drive] [--private APP] [--seconds N]
freefall-windows --fake ...      # backends simulados, qualquer SO: nada capturado ou tocado
```

**Aplicativo de bandeja (aperte para falar).** `freefall-windows --tray [--mode MODE]
[--brain URL]` coloca um ícone na área de notificação. Segure **Ctrl+Espaço**,
diga o que você quer e solte: a gravação roda como uma solicitação, em seu próprio
processo `freefall-windows --voice-file` (a mesma linha de comando acima,
com seu aviso de captura, sobreposição de consentimento e Esc duas vezes), e a resposta,
ou o motivo da falha, volta como uma notificação. Um toque abaixo de 300 ms é
ignorado e uma solicitação roda por vez. Clique com o botão direito no ícone para escolher o
modo (Segundo plano por padrão) ou sair. Se nada responder em uma
URL de loopback do brain, o aplicativo de bandeja inicia o brain uma vez, com `FREEFALL_PYTHON`,
o `brain\python\python.exe` do instalador ou o `.venv\Scripts\python.exe` de um checkout,
registra os logs em `%LOCALAPPDATA%\Freefall\brain.log`
e o encerra ao Sair. O brain roda em um job do Windows vinculado à bandeja, então ele
também para quando a bandeja é encerrada de qualquer outra forma (uma falha, Gerenciador de Tarefas).

**Segurança da conexão local.** Atualize e reinicie o cliente e o motor juntos.
A bandeja só usa o motor que ela iniciou. Se a porta estiver ocupada, feche sua
outra instância ou escolha uma porta livre e reinicie a bandeja. Pela linha
de comando, ainda é possível usar um motor compatível iniciado manualmente.
Antes de enviar credenciais, o cliente verifica o processo conectado, o horário
de criação e o usuário do Windows contra a identidade local da sessão. Os
pedidos da bandeja também verificam a identificação daquela inicialização.
O motor cria os arquivos de sessão, identidade e controle com acesso exclusivo
do proprietário. Arquivos antigos de portas sem uso permanecem inalterados.
A proteção separa contas. Programas com a mesma conta ou privilégios de
administrador continuam dentro do limite de confiança.

**Modelo e chaves de API.** O menu **Modelo** da bandeja oferece estes provedores (OpenAI por padrão; Anthropic, Gemini, OpenRouter,
DeepSeek, Local com Ollama, o plano ChatGPT, Demo). Ao escolher um, a opção é salva
e reinicia o brain que a bandeja iniciou com `--provider` e apenas as chaves
de que esse brain precisa: a do provedor, mais a chave da OpenAI, que o brain usa
para fala para texto. `--tray --provider NAME` fixa um provedor para uma única execução.
As chaves ficam no Gerenciador de Credenciais do Windows, por usuário e apenas neste PC
(`Freefall:OPENAI_API_KEY` e assim por diante): **Definir chave ...** no menu, ou
`freefall-windows --set-key openai`, solicita a chave em um console com
o eco desativado. A chave nunca é aceita na linha de comando. `--keys` lista
quais chaves estão salvas (nunca seus valores) e `--delete-key PROVIDER`
remove uma. Uma chave já definida no ambiente é usada quando nenhuma está
salva.

**Voz.** `--listen 15` abre o microfone padrão, grava sua solicitação
por até 15 segundos (Enter envia antes) e o fecha novamente; o cliente
informa quando o microfone está ligado e desligado. `--voice-file` envia um arquivo WAV
em vez disso (qualquer taxa, mono ou estéreo, PCM ou float de 8 a 32 bits). De qualquer forma, o
áudio vai para o brain: PCM16 24 kHz
mono, depois `input.audio.end`; o brain o transcreve com sua configuração `--stt`
e planeja a partir do que você disse. Sem fala, ou sem chave de fala para texto,
a execução é encerrada com o motivo do brain em vez de ficar aguardando. O microfone é
lido antes de o brain ser contatado e antes de qualquer quadro ser compartilhado. O Windows
precisa permitir que aplicativos da área de trabalho usem o microfone (Configurações > Privacidade e segurança
> Microfone).

Dry-run é o padrão. Tela cheia é o escopo de captura padrão; `--private
APP` (o nome do executável, ex.: `notepad`) vincula a sessão à instância em execução
mais ao topo desse aplicativo (pid mais hora de criação do processo). O cliente
imprime o que compartilha antes do primeiro quadro, e o Windows desenha sua borda amarela
de captura ao redor enquanto a execução durar. Esc duas vezes para tudo.

Os resultados de comandos e as respostas vão para stdout. O código de saída é 0 quando a tarefa
é concluída, quando você a interrompeu com Esc duas vezes ou quando não houve `--text`
(uma verificação de conexão); 1 quando o brain interrompeu a tarefa, `--seconds` acabou
primeiro ou a execução falhou (ausência de brain, por exemplo), com o motivo em stderr; 2 para argumentos inválidos, incluindo um
`--text` em branco.

Se todo script de build falhar no Windows com `LNK1104: cannot open file
...build_script_build-*.exe`, o caminho do checkout é longo demais: arquivos em
`clients\target` adicionam cerca de 130 caracteres, e o linker não consegue abrir caminhos
acima de 260. Clone para um caminho mais curto ou aponte o Cargo para uma pasta curta durante a
sessão:

```powershell
$env:CARGO_TARGET_DIR = "C:\ft"
```

## O que cada parte faz

| Parte | API do Windows | Decisões (testadas em qualquer SO) |
|---|---|---|
| Identidade do processo, lista de janelas | `OpenProcess` + `GetProcessTimes` (processos encerrados são recusados), `EnumWindows`, `IsWindowVisible`, `IsIconic`, `DWMWA_CLOAKED`, `DWMWA_EXTENDED_FRAME_BOUNDS` | `winlist.rs` |
| Captura, tela cheia | Item de monitor Windows.Graphics.Capture, leitura de staging D3D11, WIC JPEG | `frame.rs` (recorte, redução de escala para 1920 de largura) |
| Captura, modo Privado | um item de captura por janela de nível superior do alvo, composto sobre preto; nenhuma janela ou falha na captura de janela significa nenhum quadro; `Frame.owner` é o alvo | `frame.rs` (composição), `winlist.rs` (ordem de pintura) |
| Acessibilidade | `IUIAutomation`, `ElementFromHandleBuildCache` nas janelas do alvo, uma solicitação de cache (visão de controle, subárvore) | `uia.rs` (`to_ax`, mapeamento de retângulos, relocalização de um elemento) |
| Campos seguros | `IsPassword` em cache; o valor nunca entra na solicitação de cache e é lido depois apenas para campos comuns, nunca para um campo de senha nem abaixo de um; nunca se age sobre um campo de senha por elemento | `uia.rs` (`reads_value`, `plan_act`) |
| Ação, segundo plano | `InvokePattern`, `TogglePattern`, `SelectionItemPattern`, `ExpandCollapsePattern`, `ValuePattern.SetValue`, `SetFocus`; linhas brutas como mensagens postadas nas próprias janelas do alvo (`WindowFromPoint` verificado contra o alvo; teclas vão para a janela de foco da thread do alvo ou, quando o Windows não relata nenhuma porque o aplicativo está em segundo plano, para a janela do cursor de texto, a janela ativa e depois a janela mais ao topo). O ponteiro nunca se move. Atalhos com modificadores precisam do modo drive. | `uia.rs` (`plan_act`), `background.rs`, `winlist.rs` (`first_window`) |
| Ação, drive | `SendInput`, cada registro marcado com `EVENT_TAG` em `dwExtraInfo`; o texto digitado vai um caractere por chamada com uma pausa de 15 ms (uma rajada única perdia e repetia caracteres no Bloco de Notas do Windows 11), mais curta para linhas com mais de 801 caracteres para que todas as pausas de uma linha fiquem dentro de 12 s (6 ms no limite de 2,000 caracteres); antes de cada caractere após o primeiro, uma tecla ou botão pressionado pelo usuário, uma rolagem, hooks perdidos, um modificador pressionado ou outra janela à frente interrompe a linha e solta as teclas mantidas pressionadas; recusado enquanto o usuário mantiver Shift, Ctrl, Alt ou Win esquerdo ou direito pressionado (teclas que o próprio agente mantém pressionadas são desconsideradas); no modo Privado, cada ponto e pressionamento deve estar na janela do alvo e as teclas só saem enquanto ela estiver à frente; pontuação via `VkKeyScanExW` no layout em primeiro plano | `keys.rs` (`drive`, `pace_typing`, `modifier_guard`, `require_on_target`) |
| Teclas e botões mantidos pressionados | o que o agente mantém pressionado (`hold control`, `hold mouse`) é rastreado e solto com Esc duas vezes, tomada de controle, `release all`, um `SendInput` que o Windows interrompe antes do fim (incluindo um caractere deixado pela metade) e ao sair; `computer.input.nack` lista o que foi solto | núcleo `plan::Held`, `Input::release_all`; `keys.rs` |
| Microfone (`--listen`) | modo compartilhado WASAPI no dispositivo de captura padrão, `AUTOCONVERTPCM` para PCM16 24 kHz mono, aberto apenas enquanto uma solicitação é gravada | núcleo `audio.rs` (leitura de WAV, mixagem, reamostragem, o limite de 120 s do brain) |
| Esc duas vezes, tomada de controle | `WH_KEYBOARD_LL` e `WH_MOUSE_LL` em sua própria thread, nunca consumindo entrada; a sessão consulta ambos entre mensagens do brain e antes de cada comando; se o loop de hooks falhar (`GetMessageW` retornar -1), a sessão para como se Esc tivesse sido pressionado duas vezes | `hooks.rs`, núcleo `safety.rs`, `session.rs` (`poll_user`) |

Esc duas vezes interrompe a sessão em todos os modos. A tomada de controle (entrada do usuário interrompendo
o agente) se aplica enquanto comandos são executados ou o agente mantém uma tecla ou botão pressionado,
e não nos modos segundo plano ou guia: o restante do
lote nunca é executado e as teclas mantidas pressionadas são soltas.

Esc duas vezes pode não chegar ao Skydiver for Windows enquanto uma janela executando como administrador
tiver o foco: o Windows não repassa a entrada destinada a uma janela elevada para os hooks
de um processo não elevado. Clique primeiro em uma janela normal ou feche o
terminal que está executando `freefall-windows`. O cliente avisa sobre isso antes do primeiro quadro.

## Consentimento: modo drive e confirmações

Uma sobreposição na tela pergunta antes de o agente usar seu mouse e teclado reais.
Trata-se de uma única janela transparente a cliques, sempre no topo, que nunca toma o foco e fica
fora da captura de tela, de modo que o brain nunca a vê. Ela mostra o próprio ponteiro do
agente com um pequeno rótulo ("Clicando", "Digitando", "Precisa do seu OK", "Concluído") e,
quando uma pergunta está aguardando, um cartão com **Aprovar** e **Negar**.

- `--mode drive` pergunta uma vez, antes de qualquer coisa ser compartilhada: "Permitir que o Skydiver for Windows use seu
  mouse e teclado até o fim desta execução?" Sem resposta em 30 segundos, Negar ou
  Esc duas vezes encerra a execução sem nada compartilhado e sem nada tocado.
- Cada passo arriscado que o brain sinaliza (`confirm.request`: enviar, excluir,
  pagar, entrar em conta) mostra seu resumo no cartão. A espera é a contagem regressiva do brain,
  de no máximo 10 segundos. Qualquer coisa diferente de Aprovar é não.
- Enquanto uma pergunta estiver na tela, mover o mouse até o cartão e clicar nele é a
  resposta, não uma tomada de controle; Esc duas vezes ainda para tudo.

A sobreposição é `src/win/overlay` (desenho incorporado de
[carbongotfound/reach](https://github.com/carbongotfound/reach), MIT, veja
[THIRD_PARTY.md](THIRD_PARTY.pt-BR.md)); o que ela decide fica em `src/consent_ui.rs`,
testado em qualquer SO. As correções do modo drive acima passaram em `tests/e2e_windows.rs` em uma
área de trabalho real do Windows 11 (2026-12-16). A própria sobreposição ainda não foi executada em
uma área de trabalho real: ela compila para Windows e suas decisões são testadas
com simuladores.

A sessão envia `platform: "windows"` em `session.create`, então o brain planeja
atalhos com ctrl (`cmd` é a tecla Windows ali), a trava de segurança confirma
Shift+Delete e verifica outras combinações quanto a risco, e o texto digitado passa pelas
regras de negação de shell do Windows.

Coordenadas: o cliente é ciente de DPI por monitor (v2), portanto pontos globais são
pixels físicos e cada tela informa escala 1. A captura em tela cheia usa
o monitor principal (tela 1). Na inicialização, `--private APP` escolhe o monitor
que exibe a maior parte da janela visível mais ao topo do aplicativo. Ele permanece nesse
monitor durante a sessão. Se você mover o aplicativo para outro monitor, inicie
uma nova sessão lá.

## Leitura Inteligente: `freefall-reader` (L1)

Um leitor local, separado do cliente: cole um texto, escolha uma voz
instalada e ouça frase por frase, com a frase atual destacada.

```powershell
cargo build --release --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader
.\clients\target\release\freefall-reader.exe          # abre a janela
.\clients\target\release\freefall-reader.exe --vozes  # lista as vozes instaladas
.\clients\target\release\freefall-reader.exe --medir  # mede tempos, sem som
```

- **Uso.** Cole o texto no campo *Texto da aula*, escolha *Idioma*, *Voz* e
  *Velocidade* (0,75x, 1,0x, 1,25x, 1,5x) e pressione **Ouvir**. **Pausar /
  Continuar** mantém a posição, **Repetir frase** recomeça a frase atual,
  **Próxima** avança, **Parar** (ou Esc) interrompe e volta ao início. Mudar
  voz ou velocidade durante a leitura recomeça a frase atual com a nova
  escolha. Fechar a janela silencia o áudio e libera o player.
- **Teclado e leitores de tela.** Só controles padrão do Windows. Tab segue
  texto, idioma, voz, velocidade e os cinco botões; Alt mais a letra
  sublinhada vai direto ao controle. O destaque é a seleção do campo (cor do
  sistema, segue o alto contraste), repetido em *Frase atual* e em
  "Frase X de Y" (texto, não só cor), e nunca muda o foco. A linha de estado
  é uma live region educada: ações e erros são anunciados uma vez; o avanço
  automático de frase, não. Ciente de DPI por monitor (200%).
- **Voz.** `Windows.Media.SpeechSynthesis` gera a frase atual em memória e
  `Windows.Media.Playback.MediaPlayer` toca. Só uma frase por vez, numa
  thread de áudio própria, com um player por frase; cada ordem tem um número
  de geração e eventos de gerações antigas são descartados. A velocidade é o
  `SpeakingRate` do sintetizador (a API aceita 0,5 a 6,0). As vozes são as
  OneCore instaladas no Windows (Configurações > Hora e idioma > Fala); as
  vozes "naturais" do Narrador não aparecem nesta API. Sem voz pt-BR, a
  janela avisa como instalar; nada é baixado ou ativado sozinho. Escolher
  uma voz brasileira para um texto em inglês muda a pronúncia, não traduz.
- **Texto.** Até 100.000 caracteres Unicode (não bytes). Acima disso, ou com
  caractere NUL, a janela explica e não lê nada: não há corte silencioso. A
  segmentação separa parágrafos e frases e preserva números decimais
  (2.5, 3,50), URLs, abreviações (Dr., Sra., pág.) e siglas (U.S.A.); frases
  com mais de 500 caracteres são divididas numa pausa ou num espaço. O
  limite de 200 caracteres da árvore de acessibilidade não se aplica aqui.
- **Privacidade.** Sem rede, sem chave, sem brain, sem token. O texto é lido
  literalmente (sem SSML), fica só na memória deste processo e não vai para
  log, disco, área de transferência ou outro programa. O leitor não lê a área
  de transferência por conta própria, não captura a tela, não simula teclado
  ou mouse e não registra atalhos globais.
- **Código.** `src/bin/reader.rs` (entrada), `src/reader/mod.rs` (texto,
  estados e testes, compila em qualquer SO), `src/reader/voice.rs` (voz) e
  `src/reader/window.rs` (janela). `build.rs` embute, só neste binário, o
  manifesto dos Common Controls 6 (visual atual dos controles).
  `cargo test --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader`
  roda os testes da lógica em qualquer SO, offline.

## Testes e instalação

Consulte os [comandos do projeto](../../README.pt-BR.md) e o [plano Windows](../../docs/WINDOWS.pt-BR.md). O teste de desktop exige ambiente dedicado e autorização. A CI usa o cliente simulado para o protocolo e uma máquina descartável para validar o MSI.

O instalador em `packaging/build-msi.ps1` empacota o cliente e o brain com CPython 3.13 e dependências verificadas. O atalho do menu Iniciar abre o lançador em modo de simulação. O leitor L1 é compilado separadamente. Não execute dois brains na mesma porta.
