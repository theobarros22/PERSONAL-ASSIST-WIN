# Conversa local sobre uma janela no Windows / Local window conversation

Este piloto recebe uma pergunta falada, reconhece a fala com Whisper local, lê a janela selecionada com OCR do Windows e reproduz a resposta em pt-BR. O modo local seleciona texto visível relacionado à pergunta. O modo opcional por ChatGPT pede confirmação antes de enviar a pergunta e a imagem.

This pilot transcribes a spoken question locally, reads text in one selected window with Windows OCR, and speaks the answer in Brazilian Portuguese. Optional ChatGPT vision requires confirmation before sharing the question and image.

## Reproduzir no Windows

Parta de um clone em um disco de dados, com o ambiente Python do README, Rust e suporte de OCR e voz pt-BR do Windows. Execute a partir da raiz. Use a mesma unidade para dependências, temporários e modelo.

```powershell
New-Item -ItemType Directory -Force .scratch/tmp | Out-Null
$env:TEMP = (Resolve-Path .scratch/tmp).Path
$env:TMP = $env:TEMP
$env:UV_CACHE_DIR = "$PWD/.scratch/uv"
$env:HF_HOME = "$PWD/.scratch/hf"
$env:PYTHONUTF8 = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"
$python = (Resolve-Path .venv/Scripts/python.exe).Path
uv pip install --python $python --target .scratch/stt faster-whisper==1.2.1
$env:PYTHONPATH = "$PWD/.scratch/stt;$PWD/src"
& $python -B -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-base', revision='ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66', local_dir='.scratch/whisper-base')"
$env:HF_HUB_OFFLINE = "1"
cargo build --release --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin skydiver-talk
Get-Process | Where-Object MainWindowHandle -ne 0 | Select-Object Id,ProcessName
```

Com uma única janela visível do aplicativo alvo, execute `& $python -B -m freefall.talk NOME PID`. Troque NOME e PID pelos valores da lista. Pressione Enter, fale após o aviso, confira a transcrição e pressione Enter para ler a janela localmente. Digite S apenas se quiser compartilhar a imagem com o ChatGPT.

## Resultado no PC com L:

- O piloto reconheceu a fala, leu a agenda fictícia e respondeu com a reunião de fotografia às 15 horas na sala 47. O usuário confirmou que ouviu claramente a resposta em português.
- Quatro capturas iniciais ficaram sem transcrição aproveitável. Uma repetição posterior chegou à resposta correta e falhou na reprodução. O piloto mantém a resposta em texto quando a voz falha.
- O teste de visão pelo ChatGPT excedeu o prazo. A rodada aprovada usou o OCR local do Windows.
- O ensaio usou captura privada da janela e buffers em memória, com registro apenas de etapas e níveis de sinal.
- A conversa roda como piloto separado da bandeja e do MSI.

### Reteste da reprodução

A versão de correção reaproveita a segmentação do leitor, espera o fim de cada frase e permite uma nova tentativa quando o dispositivo ou o player falha antes do início. O Windows compilou a versão release em L:. O OCR local identificou os dados da agenda fictícia e o leitor concluiu duas respostas consecutivas. Esse ensaio usou uma pergunta escrita. Nas duas tentativas pelo microfone, o sinal ficou abaixo do necessário para transcrever. O reteste com fala após a correção permanece pendente.

## Spoken end-to-end retest

On the Windows test PC, the local test launcher showed a recording button and a countdown. The real microphone captured the spoken question (PCM peak 15060), local Portuguese transcription returned text, private capture and local OCR returned the test agenda, and the Portuguese speech process exited successfully. The reply matched all three expected markers: meeting at 15:00, room 47, and photography. The successful attempt logged `GUI_TRANSCRIBED` and `GUI_PLAYBACK_OK agenda=True`; the launcher stored no recording or screenshot.

An earlier attempt was transcribed but stopped at private capture while two copies of the test agenda were open. Closing the stale test copy restored capture of the intended window.
