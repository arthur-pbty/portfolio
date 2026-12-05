# Construction du serveur Rust (les pages dans dist/ sont embarquées dans le binaire)
FROM rust:1-bookworm AS builder
WORKDIR /usr/src/portfolio
COPY Cargo.toml ./
COPY src ./src
COPY dist ./dist
RUN cargo build --release

# Image d'exécution minimaliste, sans outil de développement
FROM gcr.io/distroless/cc-debian12:nonroot
COPY --from=builder /usr/src/portfolio/target/release/arthur-portfolio /usr/local/bin/arthur-portfolio
ENV BIND_ADDR=0.0.0.0:8080
EXPOSE 8080
USER nonroot:nonroot
ENTRYPOINT ["/usr/local/bin/arthur-portfolio"]
