# Personal Assist Win

Assistente de voz, tela e leitura para Windows x64. O cliente nativo em Rust conversa com o motor Python local pelo endereço de loopback. A leitura em voz alta também funciona de forma independente.

**Estado** • Versão de desenvolvimento. O [plano Windows](docs/WINDOWS.md) separa os recursos existentes dos testes que ainda exigem um PC. A [CI](.github/workflows/ci.yml) roda exclusivamente em Windows.

## Comece aqui

**[Contrato de paridade](docs/PARIDADE.md)** · [478 casos para comprovar no Windows](docs/CASOS-WINDOWS.md). Ainda não substitua sua instalação de uso diário.

- [Medição do fluxo simulado no Windows](BENCHMARKS.md)
- [Instruções para o agente executor](AGENTS.md)
- [Cliente, bandeja, voz e consentimento](clients/windows/README.md)
- [Contrato da sessão](protocol/README.md)
- [Plano da Leitura Inteligente](docs/superpowers/plans/2026-12-16-leitura-inteligente.md)
- [Prompt do Claude Code para validar a L1](docs/superpowers/plans/leitura-inteligente/PROMPT-COMPLETO-CLAUDE-CODE-L1.md)
- [Testes manuais e acessibilidade](docs/superpowers/plans/leitura-inteligente/VALIDACAO.md)

## Preparar um ambiente de desenvolvimento

Use PowerShell, Git, Python 3.13 x64, Rust 1.98.1 MSVC com as ferramentas de compilação C++ e Windows SDK. Execute no disco de projetos, em uma pasta nova. O acesso ao repositório é privado.

```powershell
git clone https://github.com/theobarros22/PERSONAL-ASSIST-WIN.git
Set-Location PERSONAL-ASSIST-WIN
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe scripts/windows_lock.py check-lock --target windows
```

## Testar sem controlar o computador

```powershell
$env:FREEFALL_WINDOWS_E2E = "0"
$env:FREEFALL_PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
$env:PYTHONUTF8 = "1"
& $env:FREEFALL_PYTHON -m pytest -q -p no:cacheprovider
cargo test --locked --manifest-path clients/Cargo.toml --workspace
```

O teste de desktop permanece desativado. Alguns testes usam um modelo falso, outros simulam interfaces. Confira os casos ignorados antes de informar cobertura.

## Compilar o leitor e o assistente

```powershell
cargo build --release --locked --manifest-path clients/Cargo.toml -p freefall-windows --bin freefall-reader --bin freefall-windows
.\clients\target\release\freefall-reader.exe --vozes
```

Com o diretório de saída padrão, abra `clients\target\release\freefall-reader.exe`, cole um texto de teste, escolha uma voz instalada e inicie a leitura. Para usar a bandeja, consulte o [guia do cliente](clients/windows/README.md). Use um ambiente de teste separado. O assistente pode enviar conteúdo a provedores conforme o modo escolhido.

O MSI instala o cliente e o motor. O leitor L1 é um executável separado. Os nomes internos de alguns binários, módulos, chaves e variáveis permanecem por compatibilidade. A marca do produto, a distribuição e o desenvolvimento são deste repositório.

[Licença MIT](LICENSE) · [Avisos de terceiros](clients/windows/THIRD_PARTY.md)
