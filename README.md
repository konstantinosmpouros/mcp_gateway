# mcp_gateway

Ready-made ways to put a gateway between an app and the Model Context Protocol (MCP) servers it uses. Each implementation lives in its own folder under [`implementations/`](implementations/), runs on its own with Docker Compose, and has its own README. An app picks the one that fits how it gets its MCP servers.

| Implementation | Kind | What it does | Use it when |
| --- | --- | --- | --- |
| [`docker-mcp-gateway`](implementations/docker-mcp-gateway/) | Tool gateway | Runs MCP servers from a curated catalog (each in its own container on an inner Docker daemon) and serves them over SSE at one endpoint. Holds the servers' API keys. | The platform chooses the MCP servers and holds their keys (e.g. Tavily, arXiv for every user). |
| [`smokescreen-egress`](implementations/smokescreen-egress/) | Egress proxy | An HTTP CONNECT proxy (Stripe Smokescreen) that lets the app reach **public** addresses only. It runs no server and sees no content: TLS goes end to end. | Users add their own remote MCP servers (arbitrary URLs) and the app must not be tricked into reaching its own network, the host or the cloud metadata service. |

The two can be combined: an app can use a tool gateway for its built-in servers and the egress proxy for the servers its users add.

## Layout

```
implementations/
  docker-mcp-gateway/   docker-compose.yaml, mcp_catalog.yaml, mcp_config.yaml, mcp_secret.example.env
  smokescreen-egress/   Dockerfile, healthcheck/, smokescreen.yaml (strict), smokescreen.local.yaml, docker-compose.yaml
ci/                     static checks, one script per implementation that needs one
.github/workflows/      CI: validate everything, then one job per implementation
```

## Adding an implementation

1. A new folder under `implementations/<name>/` with its own `docker-compose.yaml` (fixed project name) and `README.md` saying what it is, how a client connects, and how it is secured.
2. A job for it in [`.github/workflows/pipeline.yml`](.github/workflows/pipeline.yml) that builds it and proves it works, not only that its files parse.
3. A row in the table above.

## CI

[`.github/workflows/pipeline.yml`](.github/workflows/pipeline.yml) runs on every push and pull request: LF line endings, yamllint and `docker compose config` for every implementation, then the catalog checks of `docker-mcp-gateway` and, for `smokescreen-egress`, an image build on amd64 and arm64, a Trivy scan and a live check that private and metadata addresses are refused while a public site goes through.

Nothing is pushed or deployed from this repository: an app that uses an implementation builds or pins it in its own release flow.
