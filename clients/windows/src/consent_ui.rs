//! The consent UI of the Windows client: the questions the session asks
//! ([`Consent`]) shown as the overlay's card, with the agent's pointer and a
//! small tag saying what it does. Only the decisions live here, tested on any
//! OS; the drawing is `win::overlay` (vendored from carbongotfound/reach).
//!
//! Every way out that is not a click on Approve is a no: Deny, the wait
//! running out, Esc twice, or the overlay failing to start.

use std::time::{Duration, Instant};

use freefall_client_core::consent::{Consent, Stopped};
use freefall_client_core::plan::PlannedEvent;

/// What the consent UI needs from the screen (the overlay on Windows).
pub trait Screen {
    /// Show question `id` with `text` on the card. False when nothing can be
    /// shown (the overlay is not running): the answer is then no.
    fn ask(&mut self, id: u32, text: &str) -> bool;
    /// The user's click on question `id`, if any: Some(true) is Approve.
    fn answer(&mut self, id: u32) -> Option<bool>;
    /// Take the card down without an answer (no, timed out, stopped).
    fn withdraw(&mut self, id: u32);
    /// Show the agent's pointer at (x, y) screen pixels; `kind` as in
    /// [`action_kind`].
    fn pointer(&mut self, x: i32, y: i32, kind: &str);
    /// A step with no place on screen (a key press, typing).
    fn doing(&mut self, kind: &str);
    /// The run's state: thinking, done, stopped, error, idle.
    fn status(&mut self, state: &str, text: &str);
    /// Handle of the foreground window when observable (`None` in fakes
    /// without window tracking). A change while a confirmation card is open
    /// invalidates the card so an approval cannot land on another window.
    fn foreground_window(&mut self) -> Option<isize> {
        None
    }
}

/// The text of the drive question.
pub const DRIVE_QUESTION: &str =
    "Let Skydiver for Windows use your mouse and keyboard until this run ends? Esc twice stops it.";

/// How often a waiting question checks for a click and for Esc twice.
const POLL: Duration = Duration::from_millis(30);

pub struct OverlayConsent<S: Screen> {
    screen: S,
    next_id: u32,
    /// The clock and the pause between polls (fakes in tests).
    now: Box<dyn FnMut() -> Instant>,
    sleep: Box<dyn FnMut(Duration)>,
}

impl<S: Screen> OverlayConsent<S> {
    pub fn new(screen: S) -> Self {
        Self::with_clock(screen, Box::new(Instant::now), Box::new(std::thread::sleep))
    }

    pub fn with_clock(screen: S, now: Box<dyn FnMut() -> Instant>, sleep: Box<dyn FnMut(Duration)>) -> Self {
        OverlayConsent {
            screen,
            next_id: 0,
            now,
            sleep,
        }
    }

    pub fn screen(&self) -> &S {
        &self.screen
    }

    /// Show `text` and wait for Approve; anything else within `wait` is no.
    /// When `watch_foreground` is true and the screen reports the foreground
    /// window, a window/focus change while the card is open withdraws the card
    /// and denies the request.
    fn question(&mut self, text: &str, wait: Duration, stopped: Stopped, watch_foreground: bool) -> bool {
        self.next_id = self.next_id.wrapping_add(1).max(1);
        let id = self.next_id;
        let initial_fg = if watch_foreground {
            self.screen.foreground_window()
        } else {
            None
        };
        if stopped() || !self.screen.ask(id, text) {
            return false;
        }
        let deadline = (self.now)() + wait;
        loop {
            if stopped() || (self.now)() >= deadline {
                break;
            }
            if initial_fg.is_some() && self.screen.foreground_window() != initial_fg {
                break;
            }
            if let Some(yes) = self.screen.answer(id) {
                if yes
                    && ((self.now)() >= deadline
                        || stopped()
                        || (initial_fg.is_some() && self.screen.foreground_window() != initial_fg))
                {
                    self.screen.withdraw(id);
                    return false;
                }
                // The pill goes back to "Thinking" on a yes; the card goes on a no.
                if yes {
                    self.screen.status("thinking", "");
                } else {
                    self.screen.withdraw(id);
                }
                return yes;
            }
            if (self.now)() >= deadline {
                break;
            }
            (self.sleep)(POLL);
        }
        self.screen.withdraw(id);
        false
    }
}

/// The card's text for a confirmation: the brain's summary and how long it waits.
pub fn confirm_text(summary: &str, wait: Duration) -> String {
    let summary = summary.trim();
    let summary = if summary.is_empty() { "Continue" } else { summary };
    format!(
        "{summary} (no answer in {} s means no)",
        wait.as_secs_f64().ceil() as u64
    )
}

/// What the overlay shows for the events of one drive command: where the
/// pointer goes and its kind (click, double click, drag, scroll, move), or,
/// with no pointer move, what is typed or pressed.
pub fn action_kind(events: &[PlannedEvent]) -> Option<(Option<(i32, i32)>, String)> {
    let at = events.iter().find_map(|e| match e {
        PlannedEvent::MouseMove { x, y } => Some((x.round() as i32, y.round() as i32)),
        _ => None,
    });
    let downs = events
        .iter()
        .filter(|e| matches!(e, PlannedEvent::MouseDown { .. }))
        .count();
    let moves = events
        .iter()
        .filter(|e| matches!(e, PlannedEvent::MouseMove { .. }))
        .count();
    let kind = if downs >= 2 {
        "click".to_string()
    } else if downs == 1 && moves > 1 {
        "move".to_string() // a drag
    } else if downs == 1 {
        "click".to_string()
    } else if events.iter().any(|e| matches!(e, PlannedEvent::Scroll { .. })) {
        "scroll".to_string()
    } else if events.iter().any(|e| matches!(e, PlannedEvent::Unicode { .. })) {
        "type".to_string()
    } else if let Some(key) = events.iter().find_map(|e| match e {
        PlannedEvent::KeyDown { key } => Some(key.clone()),
        _ => None,
    }) {
        let keys: Vec<String> = events
            .iter()
            .filter_map(|e| match e {
                PlannedEvent::KeyDown { key } => Some(key.clone()),
                _ => None,
            })
            .collect();
        format!("key:{}", if keys.len() > 1 { keys.join(" + ") } else { key })
    } else if at.is_some() {
        "move".to_string()
    } else {
        return None;
    };
    Some((at, kind))
}

impl<S: Screen> Consent for OverlayConsent<S> {
    fn allow_drive(&mut self, wait: Duration, stopped: Stopped) -> bool {
        self.question(DRIVE_QUESTION, wait, stopped, false)
    }

    fn confirm(&mut self, summary: &str, wait: Duration, stopped: Stopped) -> bool {
        self.question(&confirm_text(summary, wait), wait, stopped, true)
    }

    fn acting(&mut self, events: &[PlannedEvent]) {
        match action_kind(events) {
            Some((Some((x, y)), kind)) => self.screen.pointer(x, y, &kind),
            Some((None, kind)) => self.screen.doing(&kind),
            None => {}
        }
    }

    fn status(&mut self, state: &str, text: &str) {
        self.screen.status(state, text);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use freefall_client_core::lines::Button;
    use std::cell::{Cell, RefCell};
    use std::rc::Rc;

    #[derive(Default, Clone)]
    struct Fake {
        log: Rc<RefCell<Vec<String>>>,
        /// Polls before the answer comes, and the answer.
        answer_after: Rc<Cell<Option<(u32, bool)>>>,
        /// Optional sequence of foreground window handles returned on each check;
        /// when empty, falls back to `foreground`.
        foreground: Rc<Cell<Option<isize>>>,
        foreground_seq: Rc<RefCell<std::collections::VecDeque<Option<isize>>>>,
        up: bool,
    }

    impl Screen for Fake {
        fn ask(&mut self, id: u32, text: &str) -> bool {
            self.log.borrow_mut().push(format!("ask {id} {text}"));
            self.up
        }
        fn answer(&mut self, _id: u32) -> Option<bool> {
            match self.answer_after.get() {
                Some((0, yes)) => Some(yes),
                Some((n, yes)) => {
                    self.answer_after.set(Some((n - 1, yes)));
                    None
                }
                None => None,
            }
        }
        fn withdraw(&mut self, id: u32) {
            self.log.borrow_mut().push(format!("withdraw {id}"));
        }
        fn pointer(&mut self, x: i32, y: i32, kind: &str) {
            self.log.borrow_mut().push(format!("pointer {x},{y} {kind}"));
        }
        fn doing(&mut self, kind: &str) {
            self.log.borrow_mut().push(format!("doing {kind}"));
        }
        fn status(&mut self, state: &str, _text: &str) {
            self.log.borrow_mut().push(format!("status {state}"));
        }
        fn foreground_window(&mut self) -> Option<isize> {
            if let Some(next) = self.foreground_seq.borrow_mut().pop_front() {
                self.foreground.set(next);
                return next;
            }
            self.foreground.get()
        }
    }

    /// A consent UI on a fake clock that advances by each sleep.
    fn ui(fake: Fake) -> OverlayConsent<Fake> {
        let t0 = Instant::now();
        let elapsed = Rc::new(Cell::new(Duration::ZERO));
        let e2 = elapsed.clone();
        OverlayConsent::with_clock(
            fake,
            Box::new(move || t0 + elapsed.get()),
            Box::new(move |d| e2.set(e2.get() + d)),
        )
    }

    #[test]
    fn approve_is_the_only_yes() {
        let fake = Fake {
            up: true,
            ..Default::default()
        };
        fake.answer_after.set(Some((3, true)));
        let mut c = ui(fake.clone());
        assert!(c.allow_drive(Duration::from_secs(30), &mut || false));
        fake.answer_after.set(Some((0, false)));
        assert!(!c.confirm("Press Send", Duration::from_secs(3), &mut || false));
        let log = fake.log.borrow();
        assert_eq!(log[0], format!("ask 1 {DRIVE_QUESTION}"));
        assert_eq!(log[1], "status thinking");
        assert_eq!(log[2], "ask 2 Press Send (no answer in 3 s means no)");
        assert_eq!(log[3], "withdraw 2");
    }

    #[test]
    fn no_answer_in_time_is_no() {
        let fake = Fake {
            up: true,
            ..Default::default()
        };
        let mut c = ui(fake.clone());
        assert!(!c.confirm("Delete the file", Duration::from_secs(2), &mut || false));
        assert_eq!(fake.log.borrow().last().unwrap(), "withdraw 1");
        // An answer after the deadline is too late.
        fake.answer_after.set(Some((1000, true)));
        assert!(!c.confirm("Delete the file", Duration::from_secs(2), &mut || false));
    }

    #[test]
    fn esc_twice_or_no_overlay_is_no() {
        let fake = Fake {
            up: true,
            ..Default::default()
        };
        fake.answer_after.set(Some((5, true)));
        let mut c = ui(fake.clone());
        let mut polls = 0;
        assert!(!c.confirm("Pay", Duration::from_secs(10), &mut || {
            polls += 1;
            polls > 2
        }));
        assert_eq!(fake.log.borrow().last().unwrap(), "withdraw 1");
        let down = Fake::default(); // ask() returns false: nothing on screen
        down.answer_after.set(Some((0, true)));
        assert!(!ui(down).allow_drive(Duration::from_secs(30), &mut || false));
    }

    #[test]
    fn the_pointer_follows_drive_steps() {
        let mv = |x: f64, y: f64| PlannedEvent::MouseMove { x, y };
        let down = PlannedEvent::MouseDown { button: Button::Left };
        let up = PlannedEvent::MouseUp { button: Button::Left };
        assert_eq!(
            action_kind(&[mv(10.4, 20.6), down.clone(), up.clone()]),
            Some((Some((10, 21)), "click".into()))
        );
        assert_eq!(
            action_kind(&[mv(1.0, 1.0), down.clone(), mv(50.0, 50.0), up.clone()]),
            Some((Some((1, 1)), "move".into()))
        );
        assert_eq!(
            action_kind(&[PlannedEvent::Unicode { text: "oi".into() }]),
            Some((None, "type".into()))
        );
        assert_eq!(
            action_kind(&[
                PlannedEvent::KeyDown { key: "control".into() },
                PlannedEvent::KeyDown { key: "t".into() },
                PlannedEvent::KeyUp { key: "t".into() },
                PlannedEvent::KeyUp { key: "control".into() },
            ]),
            Some((None, "key:control + t".into()))
        );
        assert_eq!(action_kind(&[PlannedEvent::Sleep { ms: 5 }]), None);

        let fake = Fake::default();
        let mut c = ui(fake.clone());
        c.acting(&[mv(5.0, 6.0), down, up]);
        c.acting(&[PlannedEvent::Scroll { dx: 0, dy: 3 }]);
        assert_eq!(*fake.log.borrow(), ["pointer 5,6 click", "doing scroll"]);
    }

    #[test]
    fn confirm_text_says_what_and_how_long() {
        assert_eq!(
            confirm_text("  ", Duration::from_millis(2500)),
            "Continue (no answer in 3 s means no)"
        );
    }

    #[test]
    fn p08_card_rendering_preserves_summary_and_caps_countdown_to_10s() {
        use freefall_client_core::consent::confirm_wait;

        let wait = confirm_wait(60.0);
        assert_eq!(wait, Duration::from_secs(10));
        for summary in [
            "Enviar mensagem para contato-ficticio@example.com (nao pode ser desfeita)",
            "Apagar arquivo relatorio-ficticio.txt permanentemente",
            "Efetuar pagamento de R$ 150,00 para Loja Ficticia",
        ] {
            let rendered = confirm_text(summary, wait);
            assert!(rendered.starts_with(summary), "{rendered}");
            assert!(rendered.ends_with("(no answer in 10 s means no)"), "{rendered}");
        }
    }

    #[test]
    fn p08_card_rendering_simulated_clock_withdraws_on_deny_expiry_and_cancel() {
        let fake = Fake {
            up: true,
            ..Default::default()
        };
        let mut c = ui(fake.clone());

        // 1. Explicit denial withdraws card #1.
        fake.answer_after.set(Some((0, false)));
        assert!(!c.confirm("Enviar mensagem", Duration::from_secs(10), &mut || false));
        assert_eq!(fake.log.borrow().last().unwrap(), "withdraw 1");

        // 2. Simulated-clock expiry withdraws card #2 without real sleep.
        fake.answer_after.set(None);
        assert!(!c.confirm("Apagar arquivo", Duration::from_secs(10), &mut || false));
        assert_eq!(fake.log.borrow().last().unwrap(), "withdraw 2");

        // 3. Cancellation (Esc twice) withdraws card #3 even if Approve was queued later.
        fake.answer_after.set(Some((10, true)));
        let mut checks = 0;
        assert!(!c.confirm("Efetuar pagamento", Duration::from_secs(10), &mut || {
            checks += 1;
            checks > 1
        }));
        assert_eq!(fake.log.borrow().last().unwrap(), "withdraw 3");

        // 4. Positive control: explicit Approve returns true and moves pill back to thinking.
        fake.answer_after.set(Some((1, true)));
        assert!(c.confirm("Enviar mensagem", Duration::from_secs(10), &mut || false));
        assert_eq!(fake.log.borrow().last().unwrap(), "status thinking");
    }

    #[test]
    fn stolen_focus_during_confirm_withdraws_and_blocks_approval() {
        let fake = Fake {
            up: true,
            ..Default::default()
        };
        let mut c = ui(fake.clone());

        // 1. Focus stolen by another window (100 -> 200) while waiting: withdraws and denies.
        fake.foreground_seq
            .borrow_mut()
            .extend([Some(100), Some(100), Some(200)]);
        fake.answer_after.set(Some((2, true)));
        assert!(!c.confirm("Enviar mensagem", Duration::from_secs(10), &mut || false));
        assert_eq!(fake.log.borrow().last().unwrap(), "withdraw 1");

        // 2. Focus lost completely (100 -> 0) right as Approve lands: withdraws and denies.
        fake.foreground_seq.borrow_mut().extend([Some(100), Some(100), Some(0)]);
        fake.answer_after.set(Some((0, true)));
        assert!(!c.confirm("Apagar arquivo", Duration::from_secs(10), &mut || false));
        assert_eq!(fake.log.borrow().last().unwrap(), "withdraw 2");

        // 3. Positive control: foreground stays on the same window -> Approve succeeds.
        fake.foreground_seq.borrow_mut().clear();
        fake.foreground.set(Some(100));
        fake.answer_after.set(Some((1, true)));
        assert!(c.confirm("Enviar mensagem", Duration::from_secs(10), &mut || false));
        assert_eq!(fake.log.borrow().last().unwrap(), "status thinking");

        // 4. Session-level allow_drive does not cancel on window transitions before session start.
        fake.foreground_seq.borrow_mut().extend([Some(100), Some(200)]);
        fake.answer_after.set(Some((1, true)));
        assert!(c.allow_drive(Duration::from_secs(30), &mut || false));
    }

    #[test]
    fn repeated_denied_action_gets_fresh_id_and_never_reuses_decision() {
        let fake = Fake {
            up: true,
            ..Default::default()
        };
        let mut c = ui(fake.clone());
        let summary = "Efetuar pagamento de R$ 150,00 para Loja Ficticia";

        fake.answer_after.set(Some((0, false)));
        assert!(!c.confirm(summary, Duration::from_secs(10), &mut || false));

        fake.answer_after.set(Some((0, false)));
        assert!(!c.confirm(summary, Duration::from_secs(10), &mut || false));

        fake.answer_after.set(Some((0, true)));
        assert!(c.confirm(summary, Duration::from_secs(10), &mut || false));

        // After an earlier yes, repeating the same summary still requires a fresh decision.
        fake.answer_after.set(Some((0, false)));
        assert!(!c.confirm(summary, Duration::from_secs(10), &mut || false));

        let log = fake.log.borrow();
        let expected_text = format!("{summary} (no answer in 10 s means no)");
        assert_eq!(log[0], format!("ask 1 {expected_text}"));
        assert_eq!(log[1], "withdraw 1");
        assert_eq!(log[2], format!("ask 2 {expected_text}"));
        assert_eq!(log[3], "withdraw 2");
        assert_eq!(log[4], format!("ask 3 {expected_text}"));
        assert_eq!(log[5], "status thinking");
        assert_eq!(log[6], format!("ask 4 {expected_text}"));
        assert_eq!(log[7], "withdraw 4");
    }

    #[test]
    fn emergency_stop_overrides_immediate_approval_and_withdraws() {
        let fake = Fake {
            up: true,
            ..Default::default()
        };
        let mut c = ui(fake.clone());
        fake.answer_after.set(Some((0, true)));
        let mut checks = 0;
        // Not stopped before ask(), stopped on the poll right as Approve is checked.
        assert!(!c.confirm("Apagar arquivo", Duration::from_secs(10), &mut || {
            checks += 1;
            checks >= 3
        }));
        assert_eq!(fake.log.borrow().last().unwrap(), "withdraw 1");
    }
    #[test]
    fn expired_confirmation_rejects_an_already_queued_approval() {
        let fake = Fake {
            up: true,
            ..Default::default()
        };
        fake.answer_after.set(Some((0, true)));
        let mut c = ui(fake.clone());
        assert!(!c.confirm("Send", Duration::ZERO, &mut || false));
        assert_eq!(fake.log.borrow().last().unwrap(), "withdraw 1");
    }
}
