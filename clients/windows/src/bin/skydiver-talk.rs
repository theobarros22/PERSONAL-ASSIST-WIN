// Copyright (c) 2026 Freefall contributors
// SPDX-License-Identifier: MIT
#[cfg(windows)]
#[allow(dead_code)]
#[path = "../reader/mod.rs"]
mod reader;
#[cfg(not(windows))]
fn main() {
    std::process::exit(2)
}
#[cfg(windows)]
fn main() -> Result<(), String> {
    use freefall_client_core::{backend::Capture, privacy::*};
    use freefall_windows::win;
    use reader::voice;
    use std::{
        io::{Read, Write},
        time::Duration,
    };
    win::init()?;
    let mut args = std::env::args().skip(1);
    let mut out = std::io::stdout().lock();
    match args.next().as_deref() {
        Some("mic") => {
            let pcm = win::mic::record(Duration::from_secs(6), &std::sync::atomic::AtomicBool::new(false))?;
            out.write_all(&pcm).map_err(|e| e.to_string())
        }
        Some("frame") => {
            let name = args.next().ok_or("app")?;
            let pid = args.next().ok_or("pid")?;
            let t = win::find_target(&name)?;
            if t.pid.to_string() != pid {
                return Err("Outra instancia. Confira a janela.".into());
            }
            let mut cap = win::capture::WinCapture::new(Some(t))?;
            let scope = CaptureScope::Private {
                display: 1,
                binding: t,
                name,
            };
            let bounds = cap.display_bounds(1).ok_or("monitor")?;
            let plan = plan_capture(&scope, bounds, &cap.windows()).map_err(|e| format!("{e:?}"))?;
            let f = cap.grab(1, &plan)?;
            if f.owner != Some(t) || f.reused {
                return Err("Captura insegura".into());
            }
            writeln!(out, "{} {}", f.width, f.height)
                .and_then(|_| out.write_all(&f.jpeg))
                .map_err(|e| e.to_string())
        }
        Some("say") => {
            let mut text = String::new();
            std::io::stdin()
                .take(4096)
                .read_to_string(&mut text)
                .map_err(|e| e.to_string())?;
            let id = voice::voices()
                .map_err(|e| e.to_string())?
                .0
                .into_iter()
                .find(|v| v.language.eq_ignore_ascii_case("pt-BR"))
                .ok_or("Instale uma voz pt-BR")?
                .id;
            let (tx, rx) = std::sync::mpsc::channel();
            let engine = voice::Engine::start(
                move |event| {
                    let _ = tx.send(event);
                },
                1.0,
            );
            let sentences = reader::segments(&text).map_err(|_| "Texto de resposta inválido")?;
            let mut generation = 0;
            for sentence in sentences {
                'attempt: for attempt in 0..2 {
                    generation += 1;
                    engine.speak(voice::Request {
                        generation,
                        text: text[sentence.clone()].to_owned(),
                        voice_id: id.clone(),
                        rate: 1.0,
                    });
                    let deadline = std::time::Instant::now() + Duration::from_secs(30);
                    let mut started = false;
                    loop {
                        match rx.recv_timeout(deadline.saturating_duration_since(std::time::Instant::now())) {
                            Ok(voice::Event::Started(g)) if g == generation => started = true,
                            Ok(voice::Event::Ended(g)) if g == generation => break 'attempt,
                            Ok(voice::Event::Failed(g, failure)) if g == generation => {
                                if !started
                                    && attempt == 0
                                    && matches!(failure, reader::Failure::Playback | reader::Failure::Device)
                                {
                                    continue 'attempt;
                                }
                                return Err(format!("Falha na voz: {failure:?}"));
                            }
                            Err(_) => return Err("Tempo esgotado na reprodução da fala".into()),
                            _ => {}
                        }
                    }
                }
            }
            Ok(())
        }
        _ => Err("mic | frame APP PID | say".into()),
    }
}
