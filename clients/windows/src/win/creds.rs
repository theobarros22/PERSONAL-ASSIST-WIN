//! API keys in Windows Credential Manager: one generic credential per key,
//! named `Freefall:<ENV NAME>`, readable only by this Windows user and kept
//! on this PC (CRED_PERSIST_LOCAL_MACHINE: not copied to other PCs with a
//! roaming profile). The macOS app keeps the same keys in the Keychain.
//!
//! The console prompt reads the key with echo off, so it is never shown on
//! screen, written to the shell history or put on a command line.

use std::io::{BufRead, IsTerminal, Write};

use windows::Win32::Foundation::ERROR_NOT_FOUND;
use windows::Win32::Security::Credentials::{
    CRED_FLAGS, CRED_PERSIST_LOCAL_MACHINE, CRED_TYPE_GENERIC, CREDENTIALW, CredDeleteW, CredFree, CredReadW,
    CredWriteW,
};
use windows::Win32::System::Console::{
    CONSOLE_MODE, ENABLE_ECHO_INPUT, GetConsoleMode, GetStdHandle, STD_INPUT_HANDLE, SetConsoleMode,
};
use windows::core::{HSTRING, PWSTR};

use crate::providers::{self, KeyCommand, Provider};

fn target(env: &str) -> HSTRING {
    HSTRING::from(format!("Freefall:{env}"))
}

/// The saved key for `env` (OPENAI_API_KEY, ...), None when none is saved.
pub fn read(env: &str) -> Result<Option<String>, String> {
    // No null placeholder: CredReadW writes the pointer, and it is only read
    // after the call succeeded, then checked again with `as_ref`.
    let mut out = std::mem::MaybeUninit::<*mut CREDENTIALW>::uninit();
    // SAFETY: CredReadW fills `out` on success; we copy the blob out and
    // free it with CredFree exactly once.
    unsafe {
        if let Err(e) = CredReadW(&target(env), CRED_TYPE_GENERIC, None, out.as_mut_ptr()) {
            if e.code() == ERROR_NOT_FOUND.to_hresult() {
                return Ok(None);
            }
            return Err(format!("Credential Manager: {e}"));
        }
        let cred = out.assume_init();
        let Some(c) = cred.as_ref() else {
            return Err("Credential Manager returned no credential".into());
        };
        // A credential saved with no secret has a null blob: from_raw_parts
        // needs a non-null pointer even for zero bytes.
        let bytes = if c.CredentialBlob.is_null() || c.CredentialBlobSize == 0 {
            Vec::new()
        } else {
            std::slice::from_raw_parts(c.CredentialBlob, c.CredentialBlobSize as usize).to_vec()
        };
        CredFree(cred as *const _);
        String::from_utf8(bytes)
            .map(Some)
            .map_err(|_| format!("the saved {env} is not text; save it again"))
    }
}

pub fn write(env: &str, key: &str) -> Result<(), String> {
    let name = target(env);
    let mut user: Vec<u16> = "Freefall".encode_utf16().chain([0]).collect();
    let mut blob = key.as_bytes().to_vec();
    let cred = CREDENTIALW {
        Flags: CRED_FLAGS(0),
        Type: CRED_TYPE_GENERIC,
        TargetName: PWSTR(name.as_ptr() as *mut u16),
        CredentialBlobSize: blob.len() as u32,
        CredentialBlob: blob.as_mut_ptr(),
        Persist: CRED_PERSIST_LOCAL_MACHINE,
        UserName: PWSTR(user.as_mut_ptr()),
        ..Default::default()
    };
    // SAFETY: every pointer in `cred` points into locals alive for the call;
    // CredWriteW copies what it keeps.
    let r = unsafe { CredWriteW(&cred, 0) }.map_err(|e| format!("Credential Manager: {e}"));
    blob.fill(0);
    r
}

/// Ok(false) when there was nothing to delete.
pub fn delete(env: &str) -> Result<bool, String> {
    // SAFETY: a plain call with a NUL-terminated name.
    match unsafe { CredDeleteW(&target(env), CRED_TYPE_GENERIC, None) } {
        Ok(()) => Ok(true),
        Err(e) if e.code() == ERROR_NOT_FOUND.to_hresult() => Ok(false),
        Err(e) => Err(format!("Credential Manager: {e}")),
    }
}

fn has_non_empty_env(env: &str) -> bool {
    std::env::var(env).is_ok_and(|v| !v.trim().is_empty())
}

/// Is a key for `env` available to the brain: saved here, or already set in
/// this process's environment?
pub fn available(env: &str) -> bool {
    has_non_empty_env(env) || matches!(read(env), Ok(Some(ref v)) if !v.trim().is_empty())
}

/// One line from the console with echo off; from a pipe as is.
fn read_secret(prompt: &str) -> Result<String, String> {
    let stdin = std::io::stdin();
    let mut line = String::new();
    if !stdin.is_terminal() {
        stdin.lock().read_line(&mut line).map_err(|e| e.to_string())?;
        return Ok(line);
    }
    eprint!("{prompt}");
    let _ = std::io::stderr().flush();
    // SAFETY: the console's own input handle; the mode is put back below.
    unsafe {
        let handle = GetStdHandle(STD_INPUT_HANDLE).map_err(|e| e.to_string())?;
        let mut mode = CONSOLE_MODE(0);
        GetConsoleMode(handle, &mut mode).map_err(|e| e.to_string())?;
        SetConsoleMode(handle, mode & !ENABLE_ECHO_INPUT).map_err(|e| e.to_string())?;
        let r = stdin.lock().read_line(&mut line);
        let _ = SetConsoleMode(handle, mode);
        eprintln!();
        r.map_err(|e| e.to_string())?;
    }
    Ok(line)
}

fn set(p: &Provider) -> Result<String, String> {
    let env = p.key_env.ok_or("this provider needs no key")?;
    eprintln!("{} API key ({}).", p.name, p.key_hint);
    eprintln!("It is saved in Windows Credential Manager for this user only and is not shown while you paste.");
    let key = providers::clean_key(&read_secret("Paste the key and press Enter: ")?)?;
    write(env, &key)?;
    Ok(format!(
        "Saved the {} key ({} characters). The tray uses it the next time it starts the brain.",
        p.name,
        key.len()
    ))
}

/// Run a key command; the text to print, or the error.
pub fn run(cmd: KeyCommand) -> Result<String, String> {
    match cmd {
        KeyCommand::Set(p) => set(p),
        KeyCommand::Delete(p) => {
            let env = p.key_env.ok_or("this provider needs no key")?;
            Ok(if delete(env)? {
                format!("Deleted the saved {} key.", p.name)
            } else {
                format!("No {} key was saved.", p.name)
            })
        }
        KeyCommand::List => {
            let mut out = Vec::new();
            for p in providers::PROVIDERS.iter().filter(|p| p.key_env.is_some()) {
                let env = p.key_env.unwrap_or_default();
                let state = match read(env)? {
                    Some(v) if !v.trim().is_empty() => "saved",
                    _ if has_non_empty_env(env) => "from the environment",
                    _ => "not set",
                };
                out.push(format!("{:<11} {state}", p.name));
            }
            Ok(out.join("\n"))
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicU64, Ordering};

    static SEQ: AtomicU64 = AtomicU64::new(0);

    struct CredGuard(String);

    impl CredGuard {
        fn unique(label: &str) -> Self {
            let n = SEQ.fetch_add(1, Ordering::Relaxed);
            Self(format!("FREEFALL_TEST_CRED_{}_{}_{}", std::process::id(), label, n))
        }
    }

    impl Drop for CredGuard {
        fn drop(&mut self) {
            let _ = delete(&self.0);
        }
    }

    #[test]
    fn roundtrip_write_read_overwrite_and_delete_in_credential_manager() {
        let guard = CredGuard::unique("roundtrip");
        let name = &guard.0;

        assert_eq!(read(name).unwrap(), None);
        assert!(!available(name));
        assert!(!delete(name).unwrap());

        write(name, "sk-test-chave-αβγ-123").unwrap();
        assert_eq!(read(name).unwrap().as_deref(), Some("sk-test-chave-αβγ-123"));
        assert!(available(name));

        write(name, "sk-test-updated-456").unwrap();
        assert_eq!(read(name).unwrap().as_deref(), Some("sk-test-updated-456"));

        assert!(delete(name).unwrap());
        assert_eq!(read(name).unwrap(), None);
        assert!(!available(name));
        assert!(!delete(name).unwrap());
    }

    #[test]
    fn empty_or_whitespace_credential_is_not_available() {
        let guard = CredGuard::unique("blank");
        let name = &guard.0;

        write(name, "   ").unwrap();
        assert_eq!(read(name).unwrap().as_deref(), Some("   "));
        assert!(
            !available(name),
            "whitespace-only credential must not count as available"
        );
    }
}
