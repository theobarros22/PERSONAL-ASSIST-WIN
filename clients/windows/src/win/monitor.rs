//! The user-input monitor: WH_KEYBOARD_LL and WH_MOUSE_LL on a thread of its
//! own with a message loop. Every event is passed on (CallNextHookEx); a copy
//! goes to the session through a channel, via [`crate::hooks`]. Esc twice
//! stops everything; other user input while the agent works takes over.

use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::mpsc::{Receiver, Sender, SyncSender, channel, sync_channel};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::{Duration, Instant};

use freefall_client_core::safety::UserEvent;
use windows::Win32::Foundation::{HINSTANCE, LPARAM, LRESULT, WPARAM};
use windows::Win32::System::LibraryLoader::GetModuleHandleW;
use windows::Win32::System::Threading::GetCurrentThreadId;
use windows::Win32::UI::WindowsAndMessaging::{
    CallNextHookEx, DispatchMessageW, GetMessageW, HC_ACTION, KBDLLHOOKSTRUCT, MSG, MSLLHOOKSTRUCT, PM_NOREMOVE,
    PeekMessageW, PostThreadMessageW, SetWindowsHookExW, TranslateMessage, UnhookWindowsHookEx, WH_KEYBOARD_LL,
    WH_MOUSE_LL, WM_QUIT,
};

use crate::hooks::{self, Pumped};

static SINK: OnceLock<Mutex<Option<Sender<UserEvent>>>> = OnceLock::new();
/// Set when GetMessageW fails on the hook thread (the hooks are gone).
static LOST: AtomicBool = AtomicBool::new(false);
static CLOCK: OnceLock<Instant> = OnceLock::new();

fn now() -> f64 {
    CLOCK.get_or_init(Instant::now).elapsed().as_secs_f64()
}

/// Key or button presses and scrolls by the user (not the agent's own
/// tagged input), counted on the hook thread. Drive mode reads it between
/// typed characters to stop a long line at once (`keys::TypingWatch`); the
/// events still go to the session, which decides Esc twice or a takeover.
static USER_INPUT: AtomicU64 = AtomicU64::new(0);

/// The user-input count; `u64::MAX` once the hooks are lost (Esc twice can
/// no longer be seen, so typing stops).
pub fn user_input_count() -> u64 {
    if LOST.load(Ordering::SeqCst) {
        return u64::MAX;
    }
    USER_INPUT.load(Ordering::SeqCst)
}

fn forward(e: Option<UserEvent>) {
    if let Some(e) = &e
        && hooks::counts_as_user_input(e)
    {
        USER_INPUT.fetch_add(1, Ordering::SeqCst);
    }
    if let (Some(e), Some(sink)) = (e, SINK.get())
        && let Ok(guard) = sink.lock()
        && let Some(tx) = guard.as_ref()
    {
        let _ = tx.send(e);
    }
}

unsafe extern "system" fn keyboard(code: i32, wparam: WPARAM, lparam: LPARAM) -> LRESULT {
    if code == HC_ACTION as i32 {
        // SAFETY: for HC_ACTION, lparam points to a KBDLLHOOKSTRUCT.
        let k = unsafe { &*(lparam.0 as *const KBDLLHOOKSTRUCT) };
        forward(hooks::keyboard(wparam.0 as u32, k.vkCode, k.dwExtraInfo, now()));
    }
    // SAFETY: always pass the event on; the monitor never swallows input.
    unsafe { CallNextHookEx(None, code, wparam, lparam) }
}

unsafe extern "system" fn mouse(code: i32, wparam: WPARAM, lparam: LPARAM) -> LRESULT {
    if code == HC_ACTION as i32 {
        // SAFETY: for HC_ACTION, lparam points to an MSLLHOOKSTRUCT.
        let m = unsafe { &*(lparam.0 as *const MSLLHOOKSTRUCT) };
        forward(hooks::mouse(wparam.0 as u32, m.dwExtraInfo, now()));
    }
    // SAFETY: as above.
    unsafe { CallNextHookEx(None, code, wparam, lparam) }
}

pub struct Monitor {
    rx: Receiver<UserEvent>,
    thread: u32,
    stop: Arc<AtomicBool>,
    join: Option<std::thread::JoinHandle<()>>,
}

// A timed-out starter must never leave a detached worker pumping global hooks.
fn activate(ready: SyncSender<Result<u32, String>>, id: u32) -> bool {
    ready.send(Ok(id)).is_ok()
}

impl Monitor {
    /// Install both hooks. One monitor per process.
    pub fn start() -> Result<Monitor, String> {
        LOST.store(false, Ordering::SeqCst);
        let (tx, rx) = channel();
        let sink = SINK.get_or_init(|| Mutex::new(None));
        *sink.lock().map_err(|_| "monitor: poisoned")? = Some(tx);
        now();
        let (ready_tx, ready_rx) = sync_channel::<Result<u32, String>>(0);
        let stop = Arc::new(AtomicBool::new(false));
        let stopping = stop.clone();
        let join = std::thread::Builder::new()
            .name("freefall-input-monitor".into())
            .spawn(move || {
                // SAFETY: hooks are installed and removed on this thread, which
                // runs the message loop they need.
                unsafe {
                    let module = GetModuleHandleW(None).ok().map(|m| HINSTANCE(m.0));
                    let kb = SetWindowsHookExW(WH_KEYBOARD_LL, Some(keyboard), module, 0);
                    let ms = SetWindowsHookExW(WH_MOUSE_LL, Some(mouse), module, 0);
                    let (kb, ms) = match (kb, ms) {
                        (Ok(kb), Ok(ms)) => (kb, ms),
                        (kb, ms) => {
                            if let Ok(h) = kb {
                                let _ = UnhookWindowsHookEx(h);
                            }
                            if let Ok(h) = ms {
                                let _ = UnhookWindowsHookEx(h);
                            }
                            let _ = ready_tx.send(Err("monitor: cannot install the low-level hooks".into()));
                            return;
                        }
                    };
                    // Ensure this thread's Win32 message queue exists before signalling
                    // ready, so an immediate Drop (PostThreadMessageW(WM_QUIT)) never
                    // fails with ERROR_INVALID_THREAD_ID and leaks global hooks.
                    let mut msg = MSG::default();
                    let _ = PeekMessageW(&mut msg, None, 0, 0, PM_NOREMOVE);
                    let accepted = activate(ready_tx, GetCurrentThreadId());
                    while accepted && !stopping.load(Ordering::Acquire) {
                        match hooks::pumped(GetMessageW(&mut msg, None, 0, 0).0) {
                            Pumped::Message => {
                                let _ = TranslateMessage(&msg);
                                DispatchMessageW(&msg);
                            }
                            Pumped::Quit => break,
                            Pumped::Failed => {
                                // Never spin on -1: end the loop and stop the session.
                                LOST.store(true, Ordering::SeqCst);
                                break;
                            }
                        }
                    }
                    let _ = UnhookWindowsHookEx(kb);
                    let _ = UnhookWindowsHookEx(ms);
                }
            })
            .map_err(|e| format!("monitor: {e}"))?;
        let thread = match ready_rx.recv_timeout(Duration::from_secs(5)) {
            Ok(Ok(id)) => id,
            Ok(Err(e)) => {
                let _ = join.join();
                return Err(e);
            }
            Err(_) => return Err("monitor: hook thread did not start".into()),
        };
        Ok(Monitor {
            rx,
            thread,
            stop,
            join: Some(join),
        })
    }

    /// Everything the user did since the last call. If the hook thread died,
    /// Esc twice can no longer be seen: report it as pressed (fail-safe).
    pub fn drain(&self) -> Vec<UserEvent> {
        let mut events: Vec<UserEvent> = self.rx.try_iter().collect();
        if LOST.swap(false, Ordering::SeqCst) {
            events.extend(hooks::hooks_lost(now()));
        }
        events
    }
}

impl Drop for Monitor {
    fn drop(&mut self) {
        if let Some(sink) = SINK.get()
            && let Ok(mut g) = sink.lock()
        {
            *g = None;
        }
        self.stop.store(true, Ordering::Release);
        if self.thread != 0 {
            // SAFETY: ends the hook thread's message loop; it unhooks itself.
            unsafe {
                if PostThreadMessageW(self.thread, WM_QUIT, WPARAM(0), LPARAM(0)).is_err() {
                    // A full queue wakes the worker too. Never join on a failed wake.
                    return;
                }
            }
        }
        if let Some(join) = self.join.take() {
            let _ = join.join();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use freefall_client_core::safety::{EVENT_TAG, UserEventKind};

    static TEST_LOCK: Mutex<()> = Mutex::new(());

    #[test]
    fn timed_out_starter_cannot_activate_a_late_worker() {
        let (tx, rx) = sync_channel(0);
        assert!(rx.recv_timeout(Duration::ZERO).is_err());
        drop(rx);
        assert!(!activate(tx, 42));
    }

    #[test]
    fn failed_wake_signals_stop_without_waiting_for_a_worker() {
        let (_tx, rx) = channel();
        let stop = Arc::new(AtomicBool::new(false));
        let (release, wait) = channel::<()>();
        let (done, observed) = channel();
        let monitor = Monitor {
            rx,
            thread: u32::MAX,
            stop: stop.clone(),
            join: Some(std::thread::spawn(move || {
                let _ = wait.recv();
            })),
        };
        let _guard = TEST_LOCK.lock().unwrap_or_else(|e| e.into_inner());
        let dropper = std::thread::spawn(move || {
            drop(monitor);
            let _ = done.send(());
        });
        let result = observed.recv_timeout(Duration::from_secs(2));
        drop(release);
        dropper.join().unwrap();
        assert!(stop.load(Ordering::Acquire));
        assert!(result.is_ok());
    }

    #[test]
    fn start_and_immediate_drop_unhooks_and_joins_cleanly() {
        let _guard = TEST_LOCK.lock().unwrap_or_else(|e| e.into_inner());
        for _ in 0..2 {
            let mon = Monitor::start().expect("install low-level hooks");
            drop(mon);
        }
        // Re-starting after a stale LOST flag clears it so user_input_count works again.
        LOST.store(true, Ordering::SeqCst);
        assert_eq!(user_input_count(), u64::MAX);
        let mon = Monitor::start().expect("restart after lost");
        assert_ne!(user_input_count(), u64::MAX);
        drop(mon);
    }

    #[test]
    fn forward_counts_only_user_events_and_lost_hook_fails_safe() {
        let _guard = TEST_LOCK.lock().unwrap_or_else(|e| e.into_inner());
        LOST.store(false, Ordering::SeqCst);
        let (tx, rx) = channel();
        let sink = SINK.get_or_init(|| Mutex::new(None));
        *sink.lock().unwrap() = Some(tx);

        let before = user_input_count();
        forward(None);
        forward(Some(UserEvent {
            kind: UserEventKind::KeyDown { escape: false },
            tag: EVENT_TAG,
            t: 1.0,
        }));
        forward(Some(UserEvent {
            kind: UserEventKind::MouseMove,
            tag: 0,
            t: 1.1,
        }));
        assert_eq!(user_input_count(), before, "agent input and mouse move must not count");

        forward(Some(UserEvent {
            kind: UserEventKind::KeyDown { escape: false },
            tag: 0,
            t: 1.2,
        }));
        assert_eq!(user_input_count(), before + 1);

        let received: Vec<UserEvent> = rx.try_iter().collect();
        assert_eq!(received.len(), 3);

        // Simulate GetMessageW failure: user_input_count fails closed and drain emits Esc twice.
        LOST.store(true, Ordering::SeqCst);
        assert_eq!(user_input_count(), u64::MAX);
        let fake = Monitor {
            rx,
            thread: 0,
            stop: Arc::new(AtomicBool::new(false)),
            join: None,
        };
        let events = fake.drain();
        assert_eq!(events.len(), 2);
        assert!(
            events
                .iter()
                .all(|e| matches!(e.kind, UserEventKind::KeyDown { escape: true }))
        );
        assert!(!LOST.load(Ordering::SeqCst));
        assert_ne!(user_input_count(), u64::MAX);
        drop(fake);
    }
}
