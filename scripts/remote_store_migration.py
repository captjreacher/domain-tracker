"""Utility script for pushing local configuration into the remote Supabase store.

The script reads ``config.json`` (or the path provided via ``--config``)
and synchronises registrar definitions, preset lists, and application-level
settings into Supabase tables.  It can also be run in a verification mode to
ensure that the remote tables already contain the expected values.

The implementation intentionally uses the Supabase REST interface via
``requests`` so that no additional dependencies beyond the standard
requirements are needed at runtime.
"""
from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List

import requests

DEFAULT_REGISTRAR_TABLE = "registrar_configs"
DEFAULT_TLD_TABLE = "tld_presets"
DEFAULT_SETTINGS_TABLE = "app_settings"


@dataclass
class SupabaseClient:
    """Very small helper around the Supabase REST API."""

    base_url: str
    service_role_key: str

    def __post_init__(self) -> None:
        # Normalise the base URL so that users can pass either
        # https://project.supabase.co or https://project.supabase.co/
        self.base_url = self.base_url.rstrip("/")

    @property
    def _headers(self) -> Dict[str, str]:
        return {
            "apikey": self.service_role_key,
            "Authorization": f"Bearer {self.service_role_key}",
            "Content-Type": "application/json",
        }

    def upsert(self, table: str, rows: Iterable[Dict[str, Any]]) -> None:
        """Upsert rows into ``table`` using Supabase's REST interface."""

        payload = list(rows)
        if not payload:
            return

        response = requests.post(
            f"{self.base_url}/rest/v1/{table}",
            headers={**self._headers, "Prefer": "resolution=merge-duplicates"},
            json=payload,
        )
        response.raise_for_status()

    def fetch_all(self, table: str) -> List[Dict[str, Any]]:
        """Fetch the entire table using Supabase's REST interface."""

        response = requests.get(
            f"{self.base_url}/rest/v1/{table}",
            headers=self._headers,
            params={"select": "*"},
        )
        response.raise_for_status()
        data = response.json()
        if isinstance(data, list):
            return data
        raise ValueError(f"Unexpected response payload for table '{table}': {data}")


def build_client(args: argparse.Namespace) -> SupabaseClient:
    """Construct a ``SupabaseClient`` from CLI arguments or environment variables."""

    base_url = args.remote_url or os.getenv("SUPABASE_URL")
    key = args.service_role_key or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    if not base_url or not key:
        raise SystemExit(
            "Supabase credentials are required. Provide --remote-url/--service-role-key "
            "or set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY."
        )
    return SupabaseClient(base_url=base_url, service_role_key=key)


def load_config(path: str) -> Dict[str, Any]:
    """Load the JSON configuration file from ``path``."""

    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def iter_registrar_rows(config: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for registrar in config.get("registrars", []):
        yield {
            "name": registrar.get("name"),
            "config": registrar,
        }


def iter_tld_rows(config: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for preset in config.get("tlds_presets", []):
        yield {"preset": preset}


def iter_settings_rows(config: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    yield {
        "id": 1,
        "num_domains_presets": json.dumps(config.get("num_domains_presets", [])),
        "faqs": json.dumps(config.get("faqs", [])),
        "license_key": config.get("license_key", ""),
        "user_role": config.get("user_role", "user"),
        "user_preferences": json.dumps(config.get("user_preferences", {})),
    }


def sync(config_path: str, client: SupabaseClient, args: argparse.Namespace) -> None:
    """Synchronise local configuration with the remote store."""

    config = load_config(config_path)
    client.upsert(args.registrar_table, iter_registrar_rows(config))
    client.upsert(args.tld_table, iter_tld_rows(config))
    client.upsert(args.settings_table, iter_settings_rows(config))


def verify(config_path: str, client: SupabaseClient, args: argparse.Namespace) -> None:
    """Fetch remote entries and compare them to the local configuration."""

    local = load_config(config_path)
    remote_registrars = client.fetch_all(args.registrar_table)
    remote_tlds = client.fetch_all(args.tld_table)
    remote_settings = client.fetch_all(args.settings_table)

    print("Remote registrar entries:")
    for row in remote_registrars:
        name = row.get("name")
        registrar = row.get("config", {})
        status = "OK" if registrar in local.get("registrars", []) else "UNEXPECTED"
        print(f" - {name}: {status}")

    print("\nRemote TLD presets:")
    for row in remote_tlds:
        preset = row.get("preset")
        status = "OK" if preset in local.get("tlds_presets", []) else "UNEXPECTED"
        print(f" - {preset}: {status}")

    print("\nRemote application settings summary:")
    for row in remote_settings:
        prefs = json.loads(row.get("user_preferences", "{}")) if row.get("user_preferences") else {}
        print(f" - license_key: {row.get('license_key', '')!r}")
        print(f" - user_role: {row.get('user_role', '')!r}")
        print(f" - stored preference keys: {sorted(prefs.keys())}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Synchronise config.json with Supabase")
    parser.add_argument(
        "--config",
        default="config.json",
        help="Path to the configuration file (default: config.json)",
    )
    parser.add_argument(
        "--remote-url",
        help="Supabase project URL (overrides SUPABASE_URL environment variable)",
    )
    parser.add_argument(
        "--service-role-key",
        help="Supabase service role key (overrides SUPABASE_SERVICE_ROLE_KEY environment variable)",
    )
    parser.add_argument(
        "--registrar-table",
        default=DEFAULT_REGISTRAR_TABLE,
        help=f"Target table for registrar definitions (default: {DEFAULT_REGISTRAR_TABLE})",
    )
    parser.add_argument(
        "--tld-table",
        default=DEFAULT_TLD_TABLE,
        help=f"Target table for TLD presets (default: {DEFAULT_TLD_TABLE})",
    )
    parser.add_argument(
        "--settings-table",
        default=DEFAULT_SETTINGS_TABLE,
        help=f"Target table for core settings (default: {DEFAULT_SETTINGS_TABLE})",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Skip synchronisation and only list remote entries for comparison",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    client = build_client(args)

    if args.verify_only:
        verify(args.config, client, args)
    else:
        sync(args.config, client, args)
        print("Sync complete. Run again with --verify-only to audit the remote store.")


if __name__ == "__main__":
    main()
