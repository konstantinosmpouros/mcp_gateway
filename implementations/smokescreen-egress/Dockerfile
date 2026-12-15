# smokescreen-egress — the one door out for an app's MCP traffic.
#
# NOT an MCP server: an egress proxy. It is Stripe's Smokescreen
# (https://github.com/stripe/smokescreen), an HTTP CONNECT proxy. An app that
# connects to remote MCP servers its users add (arbitrary URLs) sets it as its
# HTTP client's proxy and gets no other route out; TLS goes end to end through
# the tunnel, so the proxy never sees a request's content or a credential. It
# only decides WHERE a connection may go: it resolves the host and connects to
# the very address it checked (so DNS rebinding cannot swap the target),
# refusing loopback, RFC 1918, link-local and the metadata address, CGNAT (a
# tailnet), ULA, multicast and reserved ranges (smokescreen.yaml). Every
# refusal is a JSON log line.
#
# Port 443 only must be enforced by the clients (refuse any other scheme or
# port before connecting): Smokescreen's rules are by IP range and hostname,
# with no port-wide filter.
#
# Origin: mAgenticX's `mcp_gateway` service (its plan 46). mAgenticX keeps and
# releases its own copy; this one is the reusable implementation.
#
# Build: Smokescreen pinned to a release commit, compiled from its vendored
# modules (no network beyond the git fetch), plus a tiny healthcheck binary,
# both static; the final image is distroless, non-root, no shell. Builds on
# linux/arm64 (e.g. Ampere VMs) and linux/amd64.

# Smokescreen v1.0.1 (2026-11-25, the v1 branch: security and major-bug fixes
# only). The commit is checked after the fetch, so a moved tag cannot change
# what is built. Bump both together.
ARG SMOKESCREEN_VERSION=v1.0.1
ARG SMOKESCREEN_COMMIT=b464c02dc079a541730affa3912dc1252618478f

FROM golang:1.26-alpine@sha256:ecb67f987aa1a57794c91d19ade7ae0209f2f0f5496aaef9e6ae85ddf92d02ab AS build
ARG SMOKESCREEN_VERSION
ARG SMOKESCREEN_COMMIT
RUN apk add --no-cache git
WORKDIR /src
RUN git init -q . \
    && git remote add origin https://github.com/stripe/smokescreen.git \
    && git fetch -q --depth 1 origin "$SMOKESCREEN_COMMIT" \
    && git checkout -q FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = "$SMOKESCREEN_COMMIT"
ENV CGO_ENABLED=0
RUN go build -mod=vendor -trimpath -ldflags="-s -w" -o /out/smokescreen .
COPY healthcheck/main.go /healthcheck/main.go
RUN cd /healthcheck && go build -trimpath -ldflags="-s -w" -o /out/healthcheck main.go

# The same distroless base Smokescreen's own release image uses, by digest.
FROM gcr.io/distroless/static:nonroot@sha256:e2e927ec666bae08560abb3c55d0659eceabb657f56b6782ab500a9fc7f555e3
ARG SMOKESCREEN_VERSION
# The consumer's release tag (`--build-arg APP_VERSION=v1.0.0`), recorded as
# the image version label only (Smokescreen has no version setting).
ARG APP_VERSION=dev
LABEL org.opencontainers.image.title="mcp_gateway_smokescreen_egress" \
      org.opencontainers.image.description="Egress proxy for MCP traffic (Stripe Smokescreen ${SMOKESCREEN_VERSION})" \
      org.opencontainers.image.version="${APP_VERSION}"
COPY --from=build --chmod=0555 /out/smokescreen /usr/local/bin/smokescreen
COPY --from=build --chmod=0555 /out/healthcheck /usr/local/bin/healthcheck
COPY --chmod=0444 smokescreen.yaml /etc/smokescreen.yaml
USER 65532:65532
EXPOSE 4750
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 CMD ["/usr/local/bin/healthcheck"]
ENTRYPOINT ["/usr/local/bin/smokescreen"]
CMD ["--config-file", "/etc/smokescreen.yaml"]
