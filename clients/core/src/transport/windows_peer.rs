// Copyright (c) 2026 Freefall contributors
// SPDX-License-Identifier: MIT

//! Verify the exact connected socket, not just the listener on the configured port.

use std::net::{Ipv4Addr, TcpStream};
use std::path::Path;
use windows::Win32::Foundation::{ERROR_INSUFFICIENT_BUFFER, FILETIME, HANDLE, WAIT_TIMEOUT};
use windows::Win32::NetworkManagement::IpHelper::{
    GetExtendedTcpTable, MIB_TCP_STATE_ESTAB, TCP_TABLE_OWNER_PID_CONNECTIONS,
};
use windows::Win32::Networking::WinSock::AF_INET;
use windows::Win32::Security::Cryptography::{BCRYPT_SHA256_ALG_HANDLE, BCryptHash};
use windows::Win32::Security::{
    EqualSid, GetTokenInformation, SECURITY_MAX_SID_SIZE, TOKEN_QUERY, TOKEN_USER, TokenUser,
};
use windows::Win32::System::Threading::{
    GetCurrentProcess, GetProcessTimes, OpenProcess, OpenProcessToken, PROCESS_QUERY_LIMITED_INFORMATION,
    PROCESS_SYNCHRONIZE, WaitForSingleObject,
};
use windows::core::Owned;

#[derive(serde::Deserialize)]
struct Peer {
    pid: u32,
    created: u64,
    owner: Option<String>,
}

pub(super) fn verify(stream: &TcpStream, path: &Path, owner: Option<&str>) -> Result<(), String> {
    let peer: Peer = std::fs::read(path)
        .ok()
        .and_then(|raw| serde_json::from_slice(&raw).ok())
        .ok_or("missing or invalid brain identity; restart the local brain")?;
    if let Some(token) = owner {
        let expected = peer.owner.as_deref().ok_or("not a tray brain")?;
        if token.len() < 32 || fingerprint(token).as_deref() != Some(expected) {
            return Err("the brain does not belong to this tray launch".into());
        }
    }
    let local = stream.local_addr().map_err(|_| "missing local endpoint")?;
    let remote = stream.peer_addr().map_err(|_| "missing peer endpoint")?;
    if local.ip() != Ipv4Addr::LOCALHOST || remote.ip() != Ipv4Addr::LOCALHOST || local.port() == remote.port() {
        return Err("invalid brain endpoints".into());
    }
    // Hold the verified process handle across the kernel's socket snapshot.
    // SAFETY: Windows returns a new owned process handle on success.
    let process = unsafe {
        Owned::new(
            OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_SYNCHRONIZE, false, peer.pid)
                .map_err(|_| "cannot identify the local brain")?,
        )
    };
    if peer.created == 0 || created(*process) != Some(peer.created) || !same_user(*process)
        || socket_pid(remote.port(), local.port()) != Some(peer.pid)
        // SAFETY: zero-timeout liveness check on the still-owned handle.
        || unsafe { WaitForSingleObject(*process, 0) } != WAIT_TIMEOUT
    {
        return Err("unverified local brain; no credentials sent".into());
    }
    Ok(())
}

fn fingerprint(token: &str) -> Option<String> {
    let mut digest = [0; 32];
    // SAFETY: Windows SHA-256 pseudo-handle and valid slices for this synchronous call.
    unsafe { BCryptHash(BCRYPT_SHA256_ALG_HANDLE, None, token.as_bytes(), &mut digest) }
        .ok()
        .ok()?;
    Some(digest.iter().map(|b| format!("{b:02x}")).collect())
}

fn created(process: HANDLE) -> Option<u64> {
    let mut times = [FILETIME::default(); 4];
    let [start, exit, kernel, user] = &mut times;
    // SAFETY: four distinct output fields, handle borrowed for the call.
    unsafe { GetProcessTimes(process, start, exit, kernel, user) }.ok()?;
    Some((u64::from(start.dwHighDateTime) << 32) | u64::from(start.dwLowDateTime))
}

#[repr(C)]
#[derive(Default)]
struct User {
    info: TOKEN_USER,
    space: [u32; SECURITY_MAX_SID_SIZE as usize / 4],
}

fn same_user(process: HANDLE) -> bool {
    // TokenUser writes a pointer into its output buffer. Keep both in place through EqualSid.
    fn query(process: HANDLE, out: &mut User) -> windows::core::Result<()> {
        let mut token = HANDLE::default();
        let mut size = 0;
        // SAFETY: the new token is owned once. The aligned output includes room for the SID.
        unsafe {
            OpenProcessToken(process, TOKEN_QUERY, &mut token)?;
            let token = Owned::new(token);
            GetTokenInformation(
                *token,
                TokenUser,
                Some(std::ptr::from_mut(out).cast()),
                size_of::<User>() as u32,
                &mut size,
            )
        }
    }
    let (mut me, mut peer) = (User::default(), User::default());
    // SAFETY: both SIDs are valid on successful queries and neither buffer has moved.
    unsafe {
        query(GetCurrentProcess(), &mut me).is_ok()
            && query(process, &mut peer).is_ok()
            && EqualSid(me.info.User.Sid, peer.info.User.Sid).is_ok()
    }
}

fn socket_pid(server: u16, client: u16) -> Option<u32> {
    let mut bytes = 4096u32;
    for _ in 0..5 {
        if !(4..=16 * 1024 * 1024).contains(&bytes) {
            return None;
        }
        let mut buf = vec![0u32; (bytes as usize).div_ceil(4)];
        // SAFETY: DWORD-aligned allocation of at least bytes, valid in/out size.
        let rc = unsafe {
            GetExtendedTcpTable(
                Some(buf.as_mut_ptr().cast()),
                &mut bytes,
                false,
                AF_INET.0.into(),
                TCP_TABLE_OWNER_PID_CONNECTIONS,
                0,
            )
        };
        if rc == ERROR_INSUFFICIENT_BUFFER.0 {
            continue;
        }
        if rc != 0 {
            return None;
        }
        return reverse_pid(&buf, server, client);
    }
    None
}

fn reverse_pid(buf: &[u32], server: u16, client: u16) -> Option<u32> {
    // MIB_TCPTABLE_OWNER_PID: count, then six DWORDs per IPv4 row.
    let (&count, data) = buf.split_first()?;
    let rows = data.get(..(count as usize).checked_mul(6)?)?;
    let ip = u32::from_ne_bytes(Ipv4Addr::LOCALHOST.octets());
    let mut matches = rows.chunks_exact(6).filter(|r| {
        r[0] == MIB_TCP_STATE_ESTAB.0 as u32
            && r[1] == ip
            && u16::from_be(r[2] as u16) == server
            && r[3] == ip
            && u16::from_be(r[4] as u16) == client
    });
    let pid = matches.next()?[5];
    (pid != 0 && matches.next().is_none()).then_some(pid)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Read;
    use std::net::TcpListener;
    use std::time::Duration;

    #[test]
    fn reverse_tuple_only_and_no_ambiguity() {
        let ip = u32::from_ne_bytes(Ipv4Addr::LOCALHOST.octets());
        let row = [5, ip, 9300u16.to_be() as u32, ip, 10001u16.to_be() as u32, 42];
        let mut table = vec![1];
        table.extend(row);
        assert_eq!(reverse_pid(&table, 9300, 10001), Some(42));
        assert_eq!(reverse_pid(&table, 10001, 9300), None);
        assert_eq!(reverse_pid(&table, 9300, 10002), None);
        table[0] = 2;
        assert_eq!(reverse_pid(&table, 9300, 10001), None);
        table.extend(row);
        assert_eq!(reverse_pid(&table, 9300, 10001), None);
    }

    #[test]
    fn only_this_process_and_launch_pass_before_any_request_bytes() {
        use windows::Win32::Security::Cryptography::{BCRYPT_USE_SYSTEM_PREFERRED_RNG, BCryptGenRandom};
        // SAFETY: process pseudo-handle and a writable buffer for system randomness.
        let mut seed = [0; 32];
        let start = unsafe {
            BCryptGenRandom(None, &mut seed, BCRYPT_USE_SYSTEM_PREFERRED_RNG)
                .ok()
                .unwrap();
            created(GetCurrentProcess()).unwrap()
        };
        let owner = seed.iter().map(|b| format!("{b:02x}")).collect::<String>();
        let pid = std::process::id();
        let dir = std::env::temp_dir().join(format!("peer-test-{pid}-{start}"));
        std::fs::create_dir(&dir).unwrap();
        let path = dir.join("session.peer");
        let token = path.with_extension("token");
        std::fs::write(&token, fingerprint(&owner).unwrap()).unwrap();
        let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0)).unwrap();
        let addr = listener.local_addr().unwrap();
        let url = format!("ws://{addr}/v1/session");
        let timeout = Duration::from_secs(2);
        let client = TcpStream::connect(addr).unwrap();
        let (_server, _) = listener.accept().unwrap();
        let valid = serde_json::json!({"pid":pid, "created":start, "owner":fingerprint(&owner)});
        std::fs::write(&path, valid.to_string()).unwrap();
        verify(&client, &path, Some(&owner)).unwrap();
        verify(&client, &path, None).unwrap();
        for value in [
            serde_json::json!({"pid":pid,"created":start+1,"owner":valid["owner"]}),
            serde_json::json!({"pid":0,"created":start,"owner":valid["owner"]}),
            serde_json::json!({"pid":pid,"created":start,"owner":fingerprint(&format!("{owner}!"))}),
            serde_json::json!({"pid":pid,"created":start}),
            serde_json::Value::Null,
        ] {
            std::fs::write(&path, value.to_string()).unwrap();
            let socket = TcpStream::connect(addr).unwrap();
            let (mut server, _) = listener.accept().unwrap();
            server.set_read_timeout(Some(timeout)).unwrap();
            assert!(super::super::WsTransport::handshake(&url, socket, timeout, &token, Some(&owner)).is_err());
            assert_eq!(server.read(&mut [0]).unwrap(), 0);
        }
        std::fs::remove_file(&path).unwrap();
        assert!(verify(&client, &path, None).is_err());
        std::fs::remove_file(token).unwrap();
        std::fs::remove_dir(dir).unwrap();
    }
}
