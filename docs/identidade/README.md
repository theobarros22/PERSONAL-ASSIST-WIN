**English** · [Português (Brasil)](README.pt-BR.md)

# Skydiver for Windows visual identity

[Back to the project](../../README.md)

![Skydiver for Windows. Your voice, your screen, your pace.](cover.svg)

| Symbol | Use | Design |
| --- | --- | --- |
| <img src="skydiver-for-windows.svg" width="80" alt="Speech bubble shaped like a P with an audio waveform"> | [Assistant](skydiver-for-windows.svg) | The P forms a speech bubble. Three bars represent the voice. |
| <img src="leitor.svg" width="80" alt="Open book with three speech marks"> | [Intelligent Reading](leitor.svg) | An open book and amber pages distinguish the reader from the assistant. |

Pair the [reading](leitura.svg), [voice](voz.svg), [screen](tela.svg) and [control](controle.svg) icons with written labels. Use `alt=""` for decorative icons next to equivalent text. When an image is the only content of a link, describe its destination.

## Windows integration

The SVG files are editable originals. The cover is an illustration. Integration into the tray, installer and executables is pending.

- Keep both symbols square with transparent corners. Use each symbol without extra text.
- Generate one ICO per application from its SVG. Include 16, 20, 24, 32, 40, 48, 64, 96, 128 and 256 px images with alpha transparency. Keep generated files in the build output.
- Check small sizes against light and dark backgrounds. Test File Explorer, the taskbar, the notification area and shortcuts at 100%, 125%, 150% and 200% scaling.
- Preserve each app's accessible name. Pair color cues with explicit descriptions of status, permissions and errors.
