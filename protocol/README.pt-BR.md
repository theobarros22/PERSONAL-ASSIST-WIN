[English](README.md) · **Português (Brasil)**

# Protocolo do Skydiver for Windows

O [contrato v1](freefall-protocol.v1.json) define as mensagens entre o cliente Rust e o brain Python. A sessão usa loopback, autorização Bearer e a plataforma `windows`. Preserve os identificadores, a direção dos eventos e a validação de consentimento. Campos de compatibilidade não definem escopo de produto.

Ao alterar o contrato, atualize juntos o schema, o brain, `clients/protocol`, o cliente e os testes. Execute `python -m pytest tests/test_protocol_spec.py` e `cargo test --locked --manifest-path clients/Cargo.toml --workspace`. Inclua casos de rejeição, cancelamento e regressão para os fluxos afetados.
