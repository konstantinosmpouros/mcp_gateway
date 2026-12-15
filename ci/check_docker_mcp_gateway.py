"""Static checks on the Docker MCP Gateway implementation's files.

Run from the repo root: python ci/check_docker_mcp_gateway.py
It exists because the gateway only fails on these mistakes at run time (a
server id it cannot find, a tag that moved upstream); CI catches them first.
Exits non-zero, listing every problem, when:
- a YAML file does not parse, or has the wrong top-level shape;
- the compose file's gateway image is not a fixed tag or digest;
- the compose file has no single --servers= flag;
- an active server (--servers) is missing from mcp_catalog.yaml;
- an active server's image is not pinned by digest (@sha256:).
"""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
IMPL = ROOT / "implementations" / "docker-mcp-gateway"
SERVICE = "mcp_gateway"
SERVERS_FLAG = "--servers="


def load(name: str) -> object:
    """Parse one YAML file of the implementation."""
    with (IMPL / name).open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def gateway(compose: dict) -> tuple[str, list[str]]:
    """Return the gateway service's image and its active server ids."""
    service = compose["services"][SERVICE]
    flags = [arg for arg in service["command"] if arg.startswith(SERVERS_FLAG)]
    if len(flags) != 1:
        raise ValueError(f"expected one {SERVERS_FLAG} flag, found {len(flags)}")
    servers = [s.strip() for s in flags[0][len(SERVERS_FLAG):].split(",") if s.strip()]
    return service["image"], servers


def main() -> int:
    """Run every check and report all problems at once."""
    errors: list[str] = []

    catalog = load("mcp_catalog.yaml")
    config = load("mcp_config.yaml")
    if not isinstance(catalog, dict) or not isinstance(catalog.get("registry"), dict):
        errors.append("mcp_catalog.yaml: no top-level `registry` mapping")
        registry: dict = {}
    else:
        registry = catalog["registry"]
    if config is not None and not isinstance(config, dict):
        errors.append("mcp_config.yaml: top level must be a mapping")

    active: list[str] = []
    try:
        image, active = gateway(load("docker-compose.yaml"))
        tag = image.rsplit(":", 1)[-1] if ":" in image else ""
        if "@sha256:" not in image and (not tag or tag == "latest"):
            errors.append(f"gateway image is not pinned to a fixed tag: {image!r}")
    except (KeyError, TypeError, ValueError) as exc:
        errors.append(f"docker-compose.yaml: cannot read the {SERVICE} service: {exc!r}")

    if not active:
        errors.append("no active server in --servers")
    for server in active:
        entry = registry.get(server)
        if not isinstance(entry, dict):
            errors.append(f"active server {server!r} is not in mcp_catalog.yaml")
            continue
        image = str(entry.get("image", ""))
        if "@sha256:" not in image:
            errors.append(f"active server {server!r} image is not digest-pinned: {image!r}")

    for err in errors:
        print(f"ERROR: {err}")
    if not errors:
        print(f"OK: {len(registry)} catalog entries; active servers {active} pinned by digest")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
