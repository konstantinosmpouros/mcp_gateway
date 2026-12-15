# docker-mcp-gateway

A **tool gateway**: the upstream [`docker/mcp-gateway`](https://github.com/docker/mcp-gateway) image (dind variant). It starts the MCP servers listed in a catalog, each in its own container on the gateway's inner Docker daemon, and serves all of them to MCP clients over SSE at one endpoint, `http://mcp_gateway:8005/sse`. Active servers today: `tavily`, `arxiv-mcp-server`.

| File | Purpose |
| --- | --- |
| `docker-compose.yaml` | Runs the gateway (project `mcp_gateway`, network `mcp_gateway`, port `127.0.0.1:8005`) |
| `mcp_catalog.yaml` | Docker MCP catalog; only the ids in `--servers` run |
| `mcp_config.yaml` | Per-server config |
| `mcp_secret.example.env` | Template for the gitignored `mcp_secret.env` (the servers' API keys) |

## Run

```sh
cp mcp_secret.example.env mcp_secret.env   # fill in tavily.api_token
docker compose up -d
```

A client container joins the `mcp_gateway` network (declared `external` in its own compose) and connects to `http://mcp_gateway:8005/sse`; from this machine use `http://127.0.0.1:8005/sse`.

## Changing the servers

Add the server's entry to `mcp_catalog.yaml` with its image **pinned by digest** (`@sha256:`), add its id to `--servers=` in `docker-compose.yaml`, and its key (if any) to `mcp_secret.example.env`. CI ([`ci/check_docker_mcp_gateway.py`](../../ci/check_docker_mcp_gateway.py)) refuses an active server that is missing from the catalog or not digest-pinned.

## Security notes

- **Privileged.** The inner Docker daemon needs `privileged: true`. That is also why it cannot be a Docker Swarm service (Swarm ignores `privileged`): run it with plain `docker compose`.
- **No authentication of its own.** Anything that can reach port 8005 can call every tool with the platform's keys. Keep it on a network only its clients join; the port is published on loopback only.
- **It holds the keys.** `mcp_secret.env` is gitignored; in production keep it outside the checkout, root-owned, mode 0600.

## Troubleshooting

Gateway stuck on `Waiting for dockerd...`? `docker compose up -d --force-recreate --no-deps mcp_gateway`; a plain `docker restart` won't fix it (stale PID files of the inner dockerd; `/run` is a tmpfs for that reason).
