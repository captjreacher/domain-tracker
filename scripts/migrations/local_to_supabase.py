#!/usr/bin/env python3
"""Migrate the DotcomSeekr local configuration into Supabase.

The script reads ``config.json`` (or a user-specified path), normalises the data
model, and invokes the ``import_legacy_configuration`` RPC defined in the
Supabase schema. It is safe to run multiple times thanks to deterministic
external identifiers and ``ON CONFLICT`` handling inside the RPC.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

import requests

from config_utils import load_config

logger = logging.getLogger("dotcomseekr.migrations")


@dataclass(frozen=True)
class SupabaseConfig:
    """Connection parameters required to talk to Supabase."""

    url: str
    service_key: str
    timeout: float = 30.0


class MigrationError(RuntimeError):
    """Raised when the migration cannot complete successfully."""


# --------------------------------------------------------------------------------------
# Transformation helpers
# --------------------------------------------------------------------------------------

def slugify(value: str) -> str:
    """Create a deterministic slug suitable for ``external_id`` columns."""

    value = value.strip().lower()
    if not value:
        raise ValueError("Cannot slugify an empty value")
    slug_chars: List[str] = []
    for char in value:
        if char.isalnum():
            slug_chars.append(char)
        elif char in {" ", "-", "_", "."}:
            if slug_chars and slug_chars[-1] != "-":
                slug_chars.append("-")
        else:
            # Drop any other punctuation.
            if slug_chars and slug_chars[-1] != "-":
                slug_chars.append("-")
    slug = "".join(slug_chars).strip("-")
    if not slug:
        raise ValueError(f"Value '{value}' produced an empty slug")
    return slug


def build_registrar_payloads(registrars: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """Transform registrar definitions into RPC-friendly payloads."""

    payloads: List[Dict[str, Any]] = []
    for registrar in registrars:
        name = registrar.get("name")
        if not name:
            logger.warning("Skipping registrar without a name: %s", registrar)
            continue
        slug = f"registrar-{slugify(str(name))}"
        payload = {
            "external_id": slug,
            "name": name,
            "search_url_template": registrar.get("search_url_template"),
            "purchase_url_template": registrar.get("purchase_url_template"),
            "metadata": {
                key: value
                for key, value in registrar.items()
                if key
                not in {"name", "search_url_template", "purchase_url_template"}
            },
        }
        payloads.append(payload)
    return payloads


def build_tld_presets_payloads(tld_strings: Iterable[str]) -> List[Dict[str, Any]]:
    payloads: List[Dict[str, Any]] = []
    for preset in tld_strings:
        if not preset:
            continue
        label = preset.strip()
        slug = f"tld-preset-{slugify(label)}"
        payloads.append(
            {
                "external_id": slug,
                "label": label,
                "tlds_csv": ",".join(part.strip() for part in label.split(",") if part.strip()),
            }
        )
    return payloads


def build_num_presets_payloads(presets: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    payloads: List[Dict[str, Any]] = []
    for preset in presets:
        label = str(preset.get("label") or preset.get("value"))
        slug = f"num-preset-{slugify(label)}"
        payloads.append(
            {
                "external_id": slug,
                "label": label,
                "value": int(preset.get("value", 0)),
            }
        )
    return payloads


def build_faq_payloads(faqs: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    payloads: List[Dict[str, Any]] = []
    for faq in faqs:
        question = faq.get("question")
        if not question:
            continue
        slug = f"faq-{slugify(question)[:48]}"
        payloads.append(
            {
                "external_id": slug,
                "question": question,
                "answer": faq.get("answer", ""),
            }
        )
    return payloads


def extract_registrar_credentials(
    user_preferences: Mapping[str, Any],
    registrars_payload: Iterable[Mapping[str, Any]],
) -> List[Dict[str, Any]]:
    """Collect registrar credential payloads from user preferences and registrar metadata."""

    registrar_by_name = {payload["name"]: payload for payload in registrars_payload}
    credentials: List[Dict[str, Any]] = []

    # Namecheap credentials live in user preferences for backward compatibility.
    if "namecheap_api_key" in user_preferences:
        name_payload = registrar_by_name.get("Namecheap API")
        if name_payload:
            credentials.append(
                {
                    "registrar_external_id": name_payload["external_id"],
                    "credentials": {
                        "api_key": user_preferences.get("namecheap_api_key"),
                        "api_user": user_preferences.get("namecheap_api_username"),
                        "client_ip": user_preferences.get("namecheap_client_ip"),
                        "use_sandbox": user_preferences.get("namecheap_use_sandbox"),
                        "affiliate_id": user_preferences.get("namecheap_affiliate_id"),
                    },
                }
            )

    return credentials


def build_user_profile_payload(config: Mapping[str, Any], registrars_payload: List[Dict[str, Any]]) -> Dict[str, Any]:
    user_preferences: Mapping[str, Any] = config.get("user_preferences", {}) or {}

    default_tlds_label = user_preferences.get("default_tlds_preset") or ""
    default_num_limit = user_preferences.get("default_num_domains_limit")

    profile_payload: Dict[str, Any] = {
        "external_id": "legacy-desktop-profile",
        "role": config.get("user_role", "user"),
        "license_key": config.get("license_key"),
        "demo_account": bool(user_preferences.get("demo_account")),
        "metadata": {
            "source": "local_config",
            "config_version": config.get("version"),
        },
        "enqueue_backfill": True,
    }

    if default_tlds_label:
        profile_payload["default_tld_preset_external_id"] = f"tld-preset-{slugify(default_tlds_label)}"

    if default_num_limit is not None:
        profile_payload["default_num_domain_preset_external_id"] = f"num-preset-{slugify(str(default_num_limit))}"

    credentials = extract_registrar_credentials(user_preferences, registrars_payload)
    if credentials:
        profile_payload["registrar_credentials"] = credentials

    return profile_payload


# --------------------------------------------------------------------------------------
# Supabase communication
# --------------------------------------------------------------------------------------

def invoke_supabase_rpc(config: SupabaseConfig, function: str, payload: Mapping[str, Any]) -> requests.Response:
    url = f"{config.url.rstrip('/')}/rest/v1/rpc/{function}"
    headers = {
        "apikey": config.service_key,
        "Authorization": f"Bearer {config.service_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    response = requests.post(url, headers=headers, data=json.dumps(payload), timeout=config.timeout)
    if response.status_code >= 400:
        raise MigrationError(
            f"Supabase RPC '{function}' failed with status {response.status_code}: {response.text}"
        )
    return response


# --------------------------------------------------------------------------------------
# CLI entry point
# --------------------------------------------------------------------------------------

def build_payload(config: Mapping[str, Any]) -> Dict[str, Any]:
    registrars_payload = build_registrar_payloads(config.get("registrars", []))
    payload = {
        "registrars": registrars_payload,
        "tld_presets": build_tld_presets_payloads(config.get("tlds_presets", [])),
        "num_domain_presets": build_num_presets_payloads(config.get("num_domains_presets", [])),
        "faqs": build_faq_payloads(config.get("faqs", [])),
    }
    payload["user_profile"] = build_user_profile_payload(config, registrars_payload)
    return payload


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Migrate the local DotcomSeekr configuration into Supabase.")
    parser.add_argument("--config", default="config.json", help="Path to the local config.json file")
    parser.add_argument("--supabase-url", required=True, help="Supabase project URL")
    parser.add_argument(
        "--supabase-service-key", required=True, help="Supabase service role key used for the migration"
    )
    parser.add_argument("--dry-run", action="store_true", help="Print the payload instead of calling Supabase")
    parser.add_argument("--timeout", type=float, default=30.0, help="HTTP timeout when calling Supabase")
    parser.add_argument("--log-level", default="INFO", help="Logging level (INFO, DEBUG, WARNING, ...)")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO))

    config_path = Path(args.config)
    if not config_path.exists():
        logger.error("Config file not found at %s", config_path)
        return 1

    config_data, status_message = load_config(str(config_path))
    if status_message:
        logger.warning("Config load message: %s", status_message)

    payload = build_payload(config_data)

    if args.dry_run:
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 0

    supabase_cfg = SupabaseConfig(url=args.supabase_url, service_key=args.supabase_service_key, timeout=args.timeout)
    logger.info("Invoking Supabase RPC import_legacy_configuration...")
    response = invoke_supabase_rpc(supabase_cfg, "import_legacy_configuration", payload)
    logger.info("Migration completed with status %s", response.status_code)
    return 0


if __name__ == "__main__":
    sys.exit(main())
