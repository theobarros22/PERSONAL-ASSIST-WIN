[English](README.md) · **Português (Brasil)**

# Identidade visual do Skydiver for Windows

[Voltar à apresentação](../../README.pt-BR.md)

![Skydiver for Windows. Sua voz, sua tela, no seu ritmo.](capa.svg)

| Símbolo | Uso | Desenho |
| --- | --- | --- |
| <img src="skydiver-for-windows.svg" width="80" alt="P em forma de balão com onda sonora"> | [Assistente](skydiver-for-windows.svg) | O P forma um balão de conversa. As três barras representam a voz. |
| <img src="leitor.svg" width="80" alt="Livro aberto com três ondas de fala"> | [Leitura Inteligente](leitor.svg) | O livro aberto e o contraste em âmbar distinguem o leitor do assistente. |

Os pictogramas de [leitura](leitura.svg), [voz](voz.svg), [tela](tela.svg) e [controle](controle.svg) acompanham rótulos escritos. Quando o texto já contém o significado, use `alt=""` no ícone. Quando a figura for o único conteúdo de um link, descreva o destino.

## Para quem for integrar ao Windows

Os SVGs são as fontes editáveis. A capa é uma ilustração, não uma captura de tela. A integração na bandeja, no instalador e nos executáveis ainda está pendente.

- Preserve a proporção quadrada e os cantos transparentes dos dois símbolos. Use o símbolo completo, sem texto adicional.
- Gere um ICO por aplicativo a partir do seu SVG. Inclua 16, 20, 24, 32, 40, 48, 64, 96, 128 e 256 px com canal alfa. Mantenha os arquivos gerados na saída do build.
- Confira os tamanhos pequenos em fundos claros e escuros. Teste o Explorador, a barra de tarefas, a área de notificação do assistente e atalhos com escala de 100%, 125%, 150% e 200%.
- Preserve o nome acessível de cada aplicativo. Não dependa apenas da cor para comunicar estado, permissão ou falha.
