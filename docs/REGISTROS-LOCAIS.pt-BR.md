[English](REGISTROS-LOCAIS.md) · **Português (Brasil)**

# Registros locais de sessão

O motor pode guardar um registro JSONL com os tempos de cada sessão. Ele fica neste PC e vem **desligado por padrão** em `run` e `serve`.

## Como ligar

Use a chave que já existia. Qualquer uma basta:

- `log_sessions = true` na configuração do usuário (`~/.config/freefall/config.toml`) ou `FREEFALL_LOG_SESSIONS=1`;
- `--runs-dir <pasta>` em `run` ou `serve`.

Um `freefall.toml` na pasta de trabalho não consegue ligar o registro, mudar o local nem alterar a retenção.

## Onde fica

| Como foi ligado | Pasta | Nome do arquivo |
| --- | --- | --- |
| `--runs-dir`, `runs_dir` ou `FREEFALL_RUNS_DIR` | a pasta escolhida, usada como foi informada | `<sessão>.jsonl` |
| só `log_sessions` | **Windows:** `%LOCALAPPDATA%\Freefall\runs`; outros sistemas: `<data_dir>/runs` | `freefall-run-<sessão>.jsonl` |

A pasta não depende mais de onde o comando foi iniciado. `./runs` só é usada se você a informar.

## O que é gravado

Números, booleanos e rótulos fixos, como `status`, `mode`, `provider` e `backend`. Um comando guarda só o verbo (`type`, `click`). Texto digitado, pedidos de tarefa, prompts, respostas do modelo, respostas faladas, erros, caminhos e textos de configuração viram `"[redacted]"`. Quadros, áudio e teclas nunca foram gravados.

**Replay:** `skydiver-for-windows replay` continua mostrando turnos, status e a tabela de tempos. O texto que aparecia antes (resposta do modelo, resumo da execução, linha completa do comando) agora aparece como `[redacted]` ou só como o verbo. Sem argumento, o replay abre o registro mais recente do `runs_dir` escolhido ou da pasta gerida.

## Permissões no Windows

- O app cria `%LOCALAPPDATA%\Freefall\runs` com uma ACL protegida que tem uma única entrada, para a sua conta. Cada arquivo de registro recebe a mesma ACL na criação, antes de qualquer gravação. O motor relê a ACL pelo identificador aberto.
- `%LOCALAPPDATA%\Freefall` é compartilhada com a bandeja (`brain.log`) e mantém a ACL dela.
- Numa pasta escolhida que já existe, a pasta mantém a ACL dela e cada novo arquivo continua exclusivo da conta. Uma pasta escolhida que ainda não existe é criada com acesso exclusivo.
- Se a proteção não puder ser confirmada, o motor não grava nada. Isso vale para um volume que ignora ACLs, uma pasta `runs` gerida que já existe com outra ACL, um link ou junção, ou a falta de `LOCALAPPDATA`. Ele mostra `warning: session log disabled: ...` e não procura outra pasta. Para resolver, apague ou corrija a pasta você mesmo. O app nunca altera uma ACL existente.
- Bits de modo como `0600` e `0700` não comprovam nada no Windows. Eles só são usados em outros sistemas.

## Retenção

Os novos registros da **pasta gerida** são apagados depois de `runs_retention_days` (padrão **7**; `0` guarda todos). A limpeza roda quando um novo registro gerido é aberto. Ela só mexe em arquivos comuns chamados `freefall-run-*.jsonl`, que estejam diretamente nessa pasta e tenham um único vínculo. Nunca são apagados:

- registros numa pasta escolhida por você;
- registros gravados antes desta mudança, inclusive um `./runs` antigo. Apague-os manualmente se não precisar deles, porque podem conter texto digitado;
- outros arquivos, subpastas, links simbólicos, junções e arquivos com vínculos físicos.
