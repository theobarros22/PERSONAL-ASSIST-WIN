[English](README.md) · **Português (Brasil)**

# Identidade visual e kit de mídia do skydiver-for-windows

[Voltar à apresentação](../../README.pt-BR.md)

![skydiver-for-windows. Sua voz, sua tela, no seu ritmo.](skydiver-capa-pt-br.jpg)

## Símbolos oficiais

| Símbolo | Uso | Desenho |
| --- | --- | --- |
| <img src="skydiver-for-windows.svg" width="84" alt="Paraquedas formando um S com três barras de voz em ciano e faísca âmbar"> | [Logo vetorial (SVG)](skydiver-for-windows.svg) · [Marca em alta resolução (PNG)](skydiver-logo.png) | Velame de paraquedas aerodinâmico que forma um **S**, com três barras de voz ciano-menta e faísca de precisão âmbar. |
| <img src="leitor.svg" width="84" alt="Livro aberto com três ondas de fala"> | [Leitura Inteligente (SVG)](leitor.svg) | Livro aberto com páginas em âmbar que distingue o leitor offline independente do assistente. |

Os pictogramas de [leitura](leitura.svg), [voz](voz.svg), [tela](tela.svg) e [controle](controle.svg) acompanham rótulos escritos. Quando o texto já contém o significado, use `alt=""` no ícone. Quando a figura for o único conteúdo de um link, descreva o destino.

## Capas, infográficos e cards para o X

| Arquivo | Uso | Dimensão |
| --- | --- | --- |
| [skydiver-capa-pt-br.jpg](skydiver-capa-pt-br.jpg) | Capa principal do README em português | 1344×756 (16:9) |
| [skydiver-cover-en.jpg](skydiver-cover-en.jpg) | Capa principal do README em inglês | 1344×756 (16:9) |
| [skydiver-demo-modes-pt-br.jpg](skydiver-demo-modes-pt-br.jpg) | Vitrine Bento dos 4 modos (PT-BR) | 1344×756 (16:9) |
| [skydiver-demo-modes.jpg](skydiver-demo-modes.jpg) | Vitrine Bento dos 4 modos (EN) | 1344×756 (16:9) |
| [skydiver-infographic-architecture-pt-br.jpg](skydiver-infographic-architecture-pt-br.jpg) | Infográfico de arquitetura e travas de segurança (PT-BR) | 1344×756 (16:9) |
| [skydiver-infographic-architecture.jpg](skydiver-infographic-architecture.jpg) | Infográfico de arquitetura e travas de segurança (EN) | 1344×756 (16:9) |
| [skydiver-social-x-pt-br.jpg](skydiver-social-x-pt-br.jpg) | Card de lançamento para o X (PT-BR) | 1344×756 (16:9) |
| [skydiver-social-x-en.jpg](skydiver-social-x-en.jpg) | Card de lançamento para o X e Social Preview do GitHub (EN) | 1344×756 (16:9) |
| [x-thread/slide-01-private-mode-pt-br.jpg](x-thread/slide-01-private-mode-pt-br.jpg) · [EN](x-thread/slide-01-private-mode-en.jpg) | Thread X 1/4: Modo Privado e Arquitetura Zero-Vazamento | 1600×900 (16:9) |
| [x-thread/slide-02-prompt-injection-pt-br.jpg](x-thread/slide-02-prompt-injection-pt-br.jpg) · [EN](x-thread/slide-02-prompt-injection-en.jpg) | Thread X 2/4: Defesa contra Prompt Injection e Permissão (P08) | 1600×900 (16:9) |
| [x-thread/slide-03-offline-reader-pt-br.jpg](x-thread/slide-03-offline-reader-pt-br.jpg) · [EN](x-thread/slide-03-offline-reader-en.jpg) | Thread X 3/4: Leitor Inteligente (100% Offline) | 1600×900 (16:9) |
| [x-thread/slide-04-contributors-pt-br.jpg](x-thread/slide-04-contributors-pt-br.jpg) · [EN](x-thread/slide-04-contributors-en.jpg) | Thread X 4/4: Arquitetura Rust + Python e Trilhas de Contribuição | 1600×900 (16:9) |

### Cards para publicação no X e Social Preview

![Card de lançamento skydiver-for-windows para o X em português](skydiver-social-x-pt-br.jpg)

![Card de lançamento skydiver-for-windows para o X em inglês](skydiver-social-x-en.jpg)

> **Dica para o GitHub Social Preview:** envie `docs/identidade/skydiver-social-x-en.jpg` (ou `skydiver-social-x-pt-br.jpg`) em **Settings → General → Social preview** do repositório para que qualquer link compartilhado no X, Discord, LinkedIn ou WhatsApp exiba o card completo do `skydiver-for-windows`.

## Paleta oficial

- **Azul-marinho noturno:** `#051226` → `#0B2545`
- **Ciano elétrico / menta:** `#4EF2D2` → `#22D3EE`
- **Azul celeste:** `#38BDF8`
- **Âmbar de segurança / foco:** `#FBBF24`
- **Tipografia principal:** `#F8FAFC`

## Para quem for integrar ao Windows

Os SVGs são as fontes vetoriais editáveis. A integração da nova marca `skydiver-for-windows` na bandeja, no instalador e nos executáveis segue em etapa separada. Os SVGs de capa anteriores (`cover.svg`, `capa.svg`) permanecem nesta pasta para não quebrar links históricos.

- Preserve a proporção quadrada e os cantos transparentes dos dois símbolos. Use o símbolo completo, sem texto adicional.
- Gere um ICO por aplicativo a partir do seu SVG. Inclua 16, 20, 24, 32, 40, 48, 64, 96, 128 e 256 px com canal alfa. Mantenha os arquivos gerados na saída do build.
- Confira os tamanhos pequenos em fundos claros e escuros. Teste o Explorador, a barra de tarefas, a área de notificação do assistente e atalhos com escala de 100%, 125%, 150% e 200%.
- Preserve o nome acessível de cada aplicativo. Não dependa apenas da cor para comunicar estado, permissão ou falha.
