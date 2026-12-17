**English** · [Português (Brasil)](README.pt-BR.md)

# Skydiver for Windows protocol

The [v1 contract](freefall-protocol.v1.json) defines messages between the Rust client and Python engine. The session uses loopback, Bearer authorization and the `windows` platform. Preserve identifiers, event direction and consent checks. Compatibility fields do not define product scope.

When changing the contract, update the schema, engine, `clients/protocol`, client and tests together. Run `python -m pytest tests/test_protocol_spec.py` and `cargo test --locked --manifest-path clients/Cargo.toml --workspace`. Add rejection, cancellation and regression cases for affected flows.
