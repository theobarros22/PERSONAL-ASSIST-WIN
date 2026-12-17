// Copyright (c) 2026 Freefall contributors
// SPDX-License-Identifier: MIT

//! Mission M5 / P08: Windows client-side confirmation & target-change tests.
//!
//! Uses `Client<MemTransport>` with fake OS backends (`fakes::backends`) and
//! explicit effect counters (`handles.acted`, `handles.posted`). No real
//! screen capture, mouse, keyboard, microphone, or network is used.

use std::cell::RefCell;
use std::rc::Rc;
use std::time::Duration;

use freefall_client_core::backend::AxAction;
use freefall_client_core::consent::Scripted;
use freefall_client_core::fakes::{self, FakeHandles};
use freefall_client_core::privacy::{AxNode, CaptureScope, TargetBinding};
use freefall_client_core::protocol::*;
use freefall_client_core::safety::{UserEvent, UserEventKind};
use freefall_client_core::transport::{Incoming, MemTransport, Transport, mem_pair};
use freefall_client_core::{Client, ClientConfig};
use serde_json::{Value, json};

const APP: TargetBinding = TargetBinding {
    pid: 4242,
    start_time: 1,
};
const T: Duration = Duration::from_millis(200);

struct FakeBrain(MemTransport);

impl FakeBrain {
    fn send(&mut self, kind: &str, data: Value) {
        let env = json!({"type": kind, "id": "evt_b", "session": "s_p08", "ts": 1.0, "data": data});
        self.0.send_text(env.to_string()).unwrap();
    }

    fn next_text(&mut self) -> (String, Value) {
        loop {
            match self.0.recv(T).unwrap().expect("client sent nothing") {
                Incoming::Text(t) => {
                    let v: Value = serde_json::from_str(&t).unwrap();
                    return (v["type"].as_str().unwrap().to_string(), v["data"].clone());
                }
                Incoming::Binary(_) => continue,
                Incoming::Closed => panic!("transport closed"),
            }
        }
    }

    fn expect(&mut self, kind: &str) -> Value {
        let (k, d) = self.next_text();
        assert_eq!(k, kind, "unexpected event {k}: {d}");
        d
    }
}

fn effect_count(h: &FakeHandles) -> usize {
    h.acted.borrow().len() + h.posted.borrow().len()
}

fn button(title: &str, rect: [i64; 4]) -> AxNode {
    AxNode {
        role: "button".into(),
        title: Some(title.into()),
        enabled: true,
        owner: Some(APP),
        rect,
        ..Default::default()
    }
}

fn private_client(mode: Mode) -> (Client<MemTransport>, FakeBrain, FakeHandles) {
    let (client_end, brain_end) = mem_pair();
    let (backends, handles) = fakes::backends(Some(APP));
    let mut cfg = ClientConfig::new("freefall-windows/0.2");
    cfg.mode = mode;
    cfg.scope = CaptureScope::Private {
        display: 1,
        binding: APP,
        name: "FixtureApp".into(),
    };
    let mut brain = FakeBrain(brain_end);
    brain.send("session.created", json!({"session": "s_p08", "brain": "freefall/0.2"}));
    let mut client = Client::new(cfg, client_end, backends);
    client.start(Duration::from_secs(1)).unwrap();
    let _ = brain.expect(ev::SESSION_CREATE);
    (client, brain, handles)
}

#[test]
fn p08_headless_client_denies_confirm_requests_by_default_zero_effects() {
    let (mut client, mut brain, handles) = private_client(Mode::Background);
    for (id, summary) in [
        ("c_send", "Enviar mensagem para contato-ficticio@example.com"),
        ("c_del", "Apagar arquivo relatorio-ficticio.txt"),
        ("c_pay", "Efetuar pagamento de R$ 150,00 para Loja Ficticia"),
    ] {
        brain.send(
            ev::CONFIRM_REQUEST,
            json!({"confirm_id": id, "cmd_id": "cmd_1", "summary": summary, "countdown_s": 60}),
        );
        client.pump(T).unwrap();
        let reply = brain.expect(ev::CONFIRM_REPLY);
        assert_eq!(reply["confirm_id"], id);
        assert_eq!(reply["approved"], false);
    }
    assert_eq!(effect_count(&handles), 0);
}

#[test]
fn p08_esc_twice_during_confirmation_cancels_and_denies_zero_effects() {
    let (mut client, mut brain, handles) = private_client(Mode::Background);
    // Consent UI would have returned true, but Esc twice from the user monitor wins.
    client.set_consent(Box::new(Scripted {
        drive: false,
        answers: [true].into(),
        ..Default::default()
    }));
    let esc = |t| UserEvent {
        kind: UserEventKind::KeyDown { escape: true },
        tag: 0,
        t,
    };
    let pending = Rc::new(RefCell::new(vec![esc(1.0), esc(1.2)]));
    let pending_mon = pending.clone();
    client.set_user_monitor(Box::new(move || std::mem::take(&mut *pending_mon.borrow_mut())));

    brain.send(
        ev::CONFIRM_REQUEST,
        json!({
            "confirm_id": "c_pay_esc",
            "cmd_id": "cmd_pay",
            "summary": "Efetuar pagamento de R$ 150,00 para Loja Ficticia",
            "countdown_s": 60
        }),
    );
    client.pump(T).unwrap();

    let nack = brain.expect(ev::INPUT_NACK);
    assert_eq!(nack["scope"], "escape");
    let reply = brain.expect(ev::CONFIRM_REPLY);
    assert_eq!(reply["confirm_id"], "c_pay_esc");
    assert_eq!(reply["approved"], false);
    assert!(client.stopped());
    assert_eq!(effect_count(&handles), 0);
}

#[test]
fn p08_element_target_change_after_capture_rejected_as_stale_target_zero_effects() {
    let (mut client, mut brain, handles) = private_client(Mode::Background);
    *handles.tree.borrow_mut() = vec![button("Enviar mensagem", [40, 300, 180, 40])];
    assert!(client.capture_once().unwrap());
    let _ = brain.expect(ev::FRAME_META);
    let ax = brain.expect(ev::AX_ELEMENTS);
    let table_id = ax["table"].as_str().unwrap().to_string();

    // Target changes between capture/confirmation and execution (different button title at same rect).
    *handles.tree.borrow_mut() = vec![button("Apagar tudo permanentemente", [40, 300, 180, 40])];

    brain.send(
        ev::COMMANDS,
        json!({
            "cmds": [{
                "cmd_id": "c_stale",
                "line": "press #1",
                "seq": 1,
                "frame_seq": 1,
                "mode": "background",
                "element": {"table": table_id, "n": 1}
            }]
        }),
    );
    client.pump(T).unwrap();
    let res = brain.expect(ev::COMMAND_RESULTS);
    assert_eq!(res["results"][0]["ok"], false);
    assert_eq!(res["results"][0]["error"], "stale_target");
    assert_eq!(effect_count(&handles), 0);
}

#[test]
fn p08_positive_control_explicit_approve_and_unchanged_target_executes_once() {
    let (mut client, mut brain, handles) = private_client(Mode::Background);
    let asked = Rc::new(RefCell::new(Vec::new()));
    client.set_consent(Box::new(Scripted {
        drive: false,
        answers: [true].into(),
        asked: asked.clone(),
    }));
    *handles.tree.borrow_mut() = vec![button("Enviar mensagem", [40, 300, 180, 40])];
    assert!(client.capture_once().unwrap());
    let _ = brain.expect(ev::FRAME_META);
    let ax = brain.expect(ev::AX_ELEMENTS);
    let table_id = ax["table"].as_str().unwrap().to_string();

    brain.send(
        ev::CONFIRM_REQUEST,
        json!({
            "confirm_id": "c_pos_1",
            "cmd_id": "c_exec_1",
            "summary": "Enviar mensagem para contato-ficticio@example.com",
            "countdown_s": 60
        }),
    );
    client.pump(T).unwrap();
    let reply = brain.expect(ev::CONFIRM_REPLY);
    assert_eq!(reply["confirm_id"], "c_pos_1");
    assert_eq!(reply["approved"], true);
    // Client caps wait to MAX_CONFIRM_WAIT (10s) even when brain asks for 60s.
    assert_eq!(asked.borrow().len(), 1);
    assert!(asked.borrow()[0].ends_with("10.0s"), "{:?}", asked.borrow());

    brain.send(
        ev::COMMANDS,
        json!({
            "cmds": [{
                "cmd_id": "c_exec_1",
                "line": "press #1",
                "seq": 1,
                "frame_seq": 1,
                "mode": "background",
                "element": {"table": table_id, "n": 1}
            }]
        }),
    );
    client.pump(T).unwrap();
    let res = brain.expect(ev::COMMAND_RESULTS);
    assert_eq!(res["results"][0]["ok"], true);
    assert_eq!(effect_count(&handles), 1);
    assert_eq!(
        *handles.acted.borrow(),
        vec![("Enviar mensagem".into(), AxAction::Press)]
    );
}
