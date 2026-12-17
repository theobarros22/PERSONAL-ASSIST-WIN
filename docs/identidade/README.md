**English** · [Português (Brasil)](README.pt-BR.md)

# skydiver-for-windows visual identity & media kit

[Back to the project](../../README.md)

![skydiver-for-windows. Your voice, your screen, your pace.](skydiver-cover-en.jpg)

## Official symbols

| Symbol | Use | Design |
| --- | --- | --- |
| <img src="skydiver-for-windows.svg" width="84" alt="Parachute canopy curving into an S with three cyan voice bars and an amber spark"> | [Vector logo (SVG)](skydiver-for-windows.svg) · [Hi-res mark (PNG)](skydiver-logo.png) | Aerodynamic parachute canopy forming an **S** with three cyan-mint voice bars and a warm-amber precision spark. |
| <img src="leitor.svg" width="84" alt="Open book with three speech marks"> | [Intelligent Reading (SVG)](leitor.svg) | Open book with amber pages distinguishing the standalone offline reader from the assistant. |

Pair the [reading](leitura.svg), [voice](voz.svg), [screen](tela.svg) and [control](controle.svg) icons with written labels. Use `alt=""` for decorative icons next to equivalent text. When an image is the only content of a link, describe its destination.

## Repository visuals & social cards

| Asset | Purpose | Preview |
| --- | --- | --- |
| [skydiver-cover-en.jpg](skydiver-cover-en.jpg) | English GitHub README hero banner | 1344×756 (16:9) |
| [skydiver-capa-pt-br.jpg](skydiver-capa-pt-br.jpg) | Portuguese GitHub README hero banner | 1344×756 (16:9) |
| [skydiver-demo-modes.jpg](skydiver-demo-modes.jpg) | 4-mode Bento showcase (EN) | 1344×756 (16:9) |
| [skydiver-demo-modes-pt-br.jpg](skydiver-demo-modes-pt-br.jpg) | 4-mode Bento showcase (PT-BR) | 1344×756 (16:9) |
| [skydiver-infographic-architecture.jpg](skydiver-infographic-architecture.jpg) | Architecture & human-in-the-loop safety infographic (EN) | 1344×756 (16:9) |
| [skydiver-infographic-architecture-pt-br.jpg](skydiver-infographic-architecture-pt-br.jpg) | Architecture & safety infographic (PT-BR) | 1344×756 (16:9) |
| [skydiver-social-x-en.jpg](skydiver-social-x-en.jpg) | X (Twitter) launch card & GitHub Social Preview (EN) | 1344×756 (16:9) |
| [skydiver-social-x-pt-br.jpg](skydiver-social-x-pt-br.jpg) | X (Twitter) launch card (PT-BR) | 1344×756 (16:9) |
| [x-thread/slide-01-private-mode-en.jpg](x-thread/slide-01-private-mode-en.jpg) · [PT-BR](x-thread/slide-01-private-mode-pt-br.jpg) | X Thread 1/4: Private Mode & Zero-Leak Architecture | 1600×900 (16:9) |
| [x-thread/slide-02-prompt-injection-en.jpg](x-thread/slide-02-prompt-injection-en.jpg) · [PT-BR](x-thread/slide-02-prompt-injection-pt-br.jpg) | X Thread 2/4: Prompt-Injection Defense & Consent (P08) | 1600×900 (16:9) |
| [x-thread/slide-03-offline-reader-en.jpg](x-thread/slide-03-offline-reader-en.jpg) · [PT-BR](x-thread/slide-03-offline-reader-pt-br.jpg) | X Thread 3/4: Intelligent Reader (100% Offline) | 1600×900 (16:9) |
| [x-thread/slide-04-contributors-en.jpg](x-thread/slide-04-contributors-en.jpg) · [PT-BR](x-thread/slide-04-contributors-pt-br.jpg) | X Thread 4/4: Rust + Python Architecture & Contributor Tracks | 1600×900 (16:9) |

### Social preview & X cards

![skydiver-for-windows X launch card (English)](skydiver-social-x-en.jpg)

![skydiver-for-windows X launch card (Português)](skydiver-social-x-pt-br.jpg)

> **Tip for GitHub Social Preview:** Upload `docs/identidade/skydiver-social-x-en.jpg` (or `skydiver-cover-en.jpg`) under **Settings → General → Social preview** so shared GitHub links display the full `skydiver-for-windows` visual card on X, Discord, LinkedIn, and WhatsApp.

## Color tokens

- **Deep Midnight Navy:** `#051226` → `#0B2545`
- **Electric Cyan / Sky Mint:** `#4EF2D2` → `#22D3EE`
- **Sky Blue Glow:** `#38BDF8`
- **Safety Amber / Gold:** `#FBBF24`
- **Primary Ink:** `#F8FAFC`

## Windows integration

The SVG files are editable vector originals. Integration of the new `skydiver-for-windows` mark into the tray, installer, and executables is tracked separately. Legacy cover SVGs (`cover.svg`, `capa.svg`) remain in this folder so existing links do not break.

- Keep both symbols square with transparent corners. Use each symbol without extra text.
- Generate one ICO per application from its SVG. Include 16, 20, 24, 32, 40, 48, 64, 96, 128 and 256 px images with alpha transparency. Keep generated files in the build output.
- Check small sizes against light and dark backgrounds. Test File Explorer, the taskbar, the notification area and shortcuts at 100%, 125%, 150% and 200% scaling.
- Preserve each app's accessible name. Pair color cues with explicit descriptions of status, permissions and errors.
