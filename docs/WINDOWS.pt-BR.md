[English](WINDOWS.md) · **Português (Brasil)**

# Plano de trabalho para Windows

A entrega é um aplicativo Windows x64. O critério de conclusão é o uso em um PC com evidências de funcionamento. Use apenas a `main` deste repositório e os PRs deste projeto como fonte de trabalho.

O [contrato de paridade](PARIDADE.pt-BR.md) define os critérios de substituição e a ordem dos PRs. Consulte também o [inventário de casos](CASOS-WINDOWS.md).

Consulte os [ensaios de visão, voz e rotinas](VISAO-E-ROTINAS.pt-BR.md) para reproduzir as lacunas e escolher o próximo PR.

## O que a primeira versão preserva

| Área | Onde conferir | Como detectar regressão |
| --- | --- | --- |
| Brain local, protocolo e proteção de sessão | `src/freefall`, `clients/core/src/transport.rs`, `protocol` | Cliente falso em loopback. Rejeitar credencial ausente ou incorreta antes dos eventos. |
| Voz e bandeja | `clients/windows/src/win/tray.rs`, `win/creds.rs` | Testar com perfil descartável e provedor de demonstração. Confirmar início, reconexão e encerramento do processo certo. |
| Consentimento, pausa e cancelamento | `clients/windows/src/consent_ui.rs`, `win/overlay` | Simular aprovar, negar, expirar, cancelar e perder a conexão. Uma recusa impede a ação. |
| Leitura local | `clients/windows/src/reader` | Repetir [V01 a V06](superpowers/plans/leitura-inteligente/VALIDACAO.pt-BR.md) com texto de teste. O leitor deve funcionar sem brain ou rede. |
| Empacotamento | `clients/windows/packaging`, `scripts/windows_lock.py` | Construir, instalar, verificar menu e remoção só em máquina descartável. Conferir nome, diretório, links e identificador do produto. |

## Ordem de execução

1. **Congelar a base**. Registrar o SHA e os resultados do Python, Rust e MSI. Conferir os casos ignorados em `tests/conftest.py` e os testes de desktop que retornam antecipadamente. Verificar o modo simulado antes de qualquer ação real.
2. **Provar a experiência em Windows**. Validar L1 com NVDA, escala de 200%, alto contraste, voz em inglês, perda do dispositivo e leitura contínua de 30 minutos. Registrar cada caso em separado. Só então passar à leitura de seleção por ação explícita do usuário.
3. **Validar integração**. Conferir que a bandeja abre o brain correto e usa a credencial de sessão. Testar cancelamento e cartão de confirmação com simulações. Não habilitar entrada real sem autorização. Em PR próprio, estudar vincular o token ao processo dono e comprovar isolamento entre perfis.
4. **Preparar a distribuição**. Incluir o leitor no instalador em PR separado, validar atalhos e detectar colisões de PATH. Planejar migração reversível de configurações, credenciais e identificadores técnicos. Só ativar distribuição de atualizações depois de validar assinatura própria e acesso ao canal de versões. O repositório é privado, o atualizador não envia credenciais e a lista de chaves de verificação começa vazia.
5. **Expandir por fluxo validado**. Fechar lacunas de protocolo, acessibilidade e segurança uma por vez. Priorizar estudo de páginas e documentos, OCR sob demanda e retomada da leitura. Separar leitura literal, tradução e explicação. O usuário escolhe o que pode sair do dispositivo.

## Limites e reversão

A nova identidade do MSI separa produto, pasta de instalação, atalhos e componentes. Alguns nomes técnicos, a porta 8765, os identificadores do protocolo e o armazenamento por usuário ainda são compartilháveis. A separação de repositórios não isola dados em tempo de execução. Não instale em paralelo no perfil de uso diário. Use VM ou perfil descartável, uma instância por vez e sem chaves reais.

A versão em uso permanece intocada. Se um teste falhar, encerre somente os processos iniciados no ambiente descartável e descarte esse ambiente. Para desfazer uma mudança integrada, use um PR de reversão. Preserve as configurações, o binário funcional e o histórico do usuário.

## Registro por entrega

Informe SHA, edição do Windows, versão do Python/Rust, comando, contagens de sucesso, falha e exclusão, evidência manual, limitação e próximo passo. Não inclua tokens, áudio, texto pessoal ou capturas do usuário.
