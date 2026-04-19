"""
Startup preflight checks for the BigRNote backend.
"""
from __future__ import annotations

import argparse
import importlib
import os
import socket
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse


PROJECT_ROOT = Path(__file__).resolve().parents[2]
APP_ROOT = PROJECT_ROOT / "app"
ENV_FILE = PROJECT_ROOT / ".env"
ENV_EXAMPLE_FILE = PROJECT_ROOT / ".env.example"

REQUIRED_ENV_VARS = [
    "MINIMAX_API_KEY",
    "DATA_API_KEY",
    "DATA_API_URL",
]

OPTIONAL_IMPORTS = [
    "fastapi",
    "uvicorn",
    "pydantic",
    "pydantic_settings",
    "httpx",
    "pandas",
]

EXTENDED_IMPORTS = [
    "asyncpg",
    "redis",
    "jieba",
    "croniter",
]


@dataclass
class CheckResult:
    name: str
    ok: bool
    details: str


def load_env_file(path: Path) -> Dict[str, str]:
    values: Dict[str, str] = {}
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def is_placeholder(value: Optional[str]) -> bool:
    if not value:
        return True

    lowered = value.lower()
    placeholders = [
        "your_",
        "_here",
        "changeme",
        "example",
        "placeholder",
    ]
    return any(token in lowered for token in placeholders)


def merge_env_values(file_values: Dict[str, str]) -> Dict[str, str]:
    merged = dict(file_values)
    for key, value in os.environ.items():
        merged[key] = value
    return merged


def parse_host_port(url: str) -> Optional[Tuple[str, int]]:
    if not url:
        return None

    normalized = url.replace("postgresql+asyncpg://", "postgresql://", 1)
    parsed = urlparse(normalized)
    if not parsed.hostname:
        return None

    default_ports = {
        "postgresql": 5432,
        "redis": 6379,
        "http": 80,
        "https": 443,
    }
    port = parsed.port or default_ports.get(parsed.scheme)
    if port is None:
        return None
    return parsed.hostname, port


def check_required_env(env_values: Dict[str, str]) -> CheckResult:
    missing = [key for key in REQUIRED_ENV_VARS if is_placeholder(env_values.get(key))]
    if missing:
        return CheckResult(
            name="env",
            ok=False,
            details=f"Missing or placeholder values: {', '.join(missing)}",
        )
    return CheckResult(name="env", ok=True, details="Required environment variables look set")


def check_runtime_files() -> CheckResult:
    required_paths = [
        APP_ROOT / "main.py",
        APP_ROOT / "core" / "config.py",
        ENV_EXAMPLE_FILE,
        PROJECT_ROOT / "requirements.txt",
    ]
    missing = [str(path.relative_to(PROJECT_ROOT)) for path in required_paths if not path.exists()]
    if missing:
        return CheckResult(
            name="files",
            ok=False,
            details=f"Missing runtime files: {', '.join(missing)}",
        )
    return CheckResult(name="files", ok=True, details="Runtime files are present")


def check_imports(include_extended: bool = False) -> CheckResult:
    modules = OPTIONAL_IMPORTS + (EXTENDED_IMPORTS if include_extended else [])
    missing: List[str] = []
    for module_name in modules:
        try:
            importlib.import_module(module_name)
        except ImportError:
            missing.append(module_name)

    if missing:
        return CheckResult(
            name="imports",
            ok=False,
            details=f"Missing Python packages: {', '.join(missing)}",
        )
    return CheckResult(name="imports", ok=True, details="Required Python packages are installed")


def probe_socket(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def check_local_services(env_values: Dict[str, str]) -> CheckResult:
    checks = []
    for label, env_key in [
        ("database", "DATABASE_URL"),
        ("redis", "REDIS_URL"),
    ]:
        target = parse_host_port(env_values.get(env_key, ""))
        if not target:
            checks.append(f"{label}: skipped")
            continue

        host, port = target
        reachable = probe_socket(host, port)
        status = "ok" if reachable else "unreachable"
        checks.append(f"{label}: {host}:{port} {status}")

    ok = all("unreachable" not in item for item in checks)
    return CheckResult(name="services", ok=ok, details="; ".join(checks))


def run_preflight(check_services: bool = False, include_extended_imports: bool = False) -> List[CheckResult]:
    file_env = load_env_file(ENV_FILE)
    env_values = merge_env_values(file_env)

    results = [
        CheckResult(
            name="env_file",
            ok=ENV_FILE.exists(),
            details=".env found" if ENV_FILE.exists() else ".env missing; copy from .env.example first",
        ),
        check_runtime_files(),
        check_required_env(env_values),
        check_imports(include_extended=include_extended_imports),
    ]

    if check_services:
        results.append(check_local_services(env_values))

    return results


def format_results(results: List[CheckResult]) -> str:
    lines = ["BigRNote backend preflight"]
    for result in results:
        prefix = "OK" if result.ok else "FAIL"
        lines.append(f"[{prefix}] {result.name}: {result.details}")
    passed = sum(1 for result in results if result.ok)
    lines.append(f"Summary: {passed}/{len(results)} checks passed")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run BigRNote backend preflight checks")
    parser.add_argument(
        "--check-services",
        action="store_true",
        help="Probe local database and Redis sockets",
    )
    parser.add_argument(
        "--include-extended-imports",
        action="store_true",
        help="Also check optional runtime packages like asyncpg, jieba and croniter",
    )
    args = parser.parse_args()

    results = run_preflight(
        check_services=args.check_services,
        include_extended_imports=args.include_extended_imports,
    )
    print(format_results(results))
    return 0 if all(result.ok for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
