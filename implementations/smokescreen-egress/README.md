# smokescreen-egress

An **egress proxy** for MCP traffic: [Stripe Smokescreen](https://github.com/stripe/smokescreen), an HTTP CONNECT proxy, built from a pinned release commit into a distroless, non-root image. It is not an MCP server. An app whose users add their own remote MCP servers sends every MCP connection through it, and the proxy lets a connection reach **public internet addresses only**.

Why: a user-supplied URL can point at (or DNS-rebind to) the app's own Docker network, the host, a tailnet or the cloud metadata service (SSRF). Smokescreen resolves each host itself and connects to the very address it checked, refusing loopback, RFC 1918, link-local and the metadata address, CGNAT, ULA, multicast and reserved ranges. TLS goes end to end through the tunnel, so the proxy never sees a request's content or a credential. Every decision is a JSON log line (`CANONICAL-PROXY-DECISION`, `"allow": false` on a refusal, answered with HTTP 407).

| File | Purpose |
| --- | --- |
| `Dockerfile` | Builds Smokescreen (pinned tag and commit) and the healthcheck; distroless, non-root, no shell |
| `healthcheck/main.go` | Container healthcheck: a TCP connect to the listener, never an egress attempt |
| `smokescreen.yaml` | **Strict** config, baked into the image: every private range refused. Use it in production |
| `smokescreen.local.yaml` | **Local** config: private ranges allowed, for a test server on the laptop or the LAN |
| `docker-compose.yaml` | Runs it locally with the local config (project and network `mcp_egress`, port `127.0.0.1:4750`) |

## Run

```sh
docker compose up -d --build
curl -x http://127.0.0.1:4750 https://example.com              # allowed
curl -x http://127.0.0.1:4750 https://169.254.169.254/          # refused: CONNECT 407
```

## Connecting an app

1. Put the client on the `mcp_egress` network only (declare it `external`). The network is `internal`, so the proxy is the client's one way out; the proxy alone also sits on a network with a route to the internet.
2. Set `http://mcp_egress:4750` as the proxy of the HTTP client that opens MCP sessions (e.g. httpx `proxy=`).
3. **Enforce `https` and port 443 in the client** before connecting: Smokescreen filters by IP range and hostname and has no port-wide rule.
4. In production run the image as built (strict `smokescreen.yaml`), read-only, with all capabilities dropped and `no-new-privileges`, as the compose file does.

## Upgrading Smokescreen

Bump `SMOKESCREEN_VERSION` and `SMOKESCREEN_COMMIT` together in the `Dockerfile` (the build checks the fetched commit, so a moved tag cannot change what is built). CI builds it on amd64 and arm64, scans it with Trivy and checks that refusals still happen.

## Origin

Copied from mAgenticX's `mcp_gateway` service (its plan 46), which keeps and releases its own copy. A fix made here is not picked up there automatically, and the reverse.
