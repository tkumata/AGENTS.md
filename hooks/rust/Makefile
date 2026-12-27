.PHONY: dep-check fmt-check lint test check build install

dep-check:
	cargo deny check

fmt-check:
	cargo fmt --check

lint:
	cargo clippy --locked --all-targets --all-features -- -D warnings

test:
	cargo test --locked --all-features

check: dep-check fmt-check lint test

build:
	cargo build --locked --all-features

install:
	cargo install --locked --path .

clean:
	cargo clean