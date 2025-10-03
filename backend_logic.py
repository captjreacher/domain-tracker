# backend_logic.py

import time
import random
import smtplib
from email.mime.text import MIMEText
import re
import requests
import xml.etree.ElementTree as ET
import logging

try:
    from registrars import get_registrar  # your real registry router
except Exception:
    # Safe fallback so GUI still runs if registrars module isn't ready
    class _DummyRegistrar:
        @staticmethod
        def search_url(domain, cfg):
            return ""
        @staticmethod
        def purchase_url(domain, cfg):
            return ""
    def get_registrar(name: str):
        return _DummyRegistrar()

logger = logging.getLogger(__name__)

# ----------------------------
# Credential helpers
# ----------------------------

def _extract_namecheap_creds(config: dict) -> dict:
    """
    Pull Namecheap credentials from either user_preferences or registrars[].
    Returns dict with keys: api_key, api_user, client_ip, use_sandbox (bool), affiliate_id.
    """
    config = config or {}
    up = config.get("user_preferences", {}) or {}

    api_key = (up.get("namecheap_api_key") or "").strip()
    api_user = (up.get("namecheap_api_username") or "").strip()
    client_ip = (up.get("namecheap_client_ip") or "").strip()
    use_sandbox = bool(up.get("namecheap_use_sandbox", False))
    affiliate_id = (up.get("namecheap_affiliate_id") or "").strip()

    if not (api_key and api_user and client_ip):
        for reg in config.get("registrars", []) or []:
            if isinstance(reg, dict) and reg.get("name") == "Namecheap API":
                api_key = api_key or (reg.get("api_key") or "").strip()
                api_user = api_user or (reg.get("api_user") or "").strip()
                client_ip = client_ip or (reg.get("client_ip") or "").strip()
                use_sandbox = bool(reg.get("use_sandbox", use_sandbox))
                affiliate_id = affiliate_id or (reg.get("affiliate_id") or "").strip()
                break

    return {
        "api_key": api_key,
        "api_user": api_user,
        "client_ip": client_ip,
        "use_sandbox": use_sandbox,
        "affiliate_id": affiliate_id,
    }

def can_use_live_check(config: dict) -> bool:
    creds = _extract_namecheap_creds(config)
    return bool(creds["api_key"] and creds["api_user"] and creds["client_ip"])

# ----------------------------
# Wildcard data
# ----------------------------

PREFIX_WILDCARD_COMMON_STRINGS = [
    "in", "my", "ex", "go", "be", "pro", "co", "re", "un", "de", "ai", "up", "on", "we", "me", "us", "our",
    "top", "new", "best", "get", "hot", "max", "digi", "tech", "data", "info", "web", "net", "org", "app",
]
PREFIX_WILDCARD_SINGLE_CHARS = ["a", "i", "o", "u", "x", "z", "e", "c", "s", "d", "m", "p", "g"]

SUFFIX_WILDCARD_COMMON_STRINGS = [
    "ly", "er", "io", "app", "net", "com", "zen", "box", "hub", "lab", "ify", "ity", "est", "ist", "ful",
    "ble", "ing", "tic", "cal", "now", "me", "go", "do", "buy", "art", "dev", "digital", "live", "pro",
    "guru", "global", "guide", "tech", "data", "zone", "spot", "link", "pad", "site", "store", "shop",
]
SUFFIX_WILDCARD_SINGLE_CHARS = ["s", "r", "d", "l", "y", "z", "x", "c", "k", "e", "a", "o", "u", "p", "m", "g"]

# ----------------------------
# Mock checker (fallback/demo)
# ----------------------------

def simple_mock_domain_check(domain_name, expired=False, pending_delete=False):
    time.sleep(0.05)
    price = round(random.uniform(5, 100), 2)
    status = "Taken (Mock)"
    if expired:
        status = "Expired (Mock)"
    elif pending_delete:
        status = "Pending Delete (Mock)"
    # ~25% taken
    if "taken" in domain_name or "error" in domain_name or random.choice([False, False, False, True]):
        return (False, status, price)
    return (True, "Available (Mock)", price)

# ----------------------------
# Live Namecheap check
# ----------------------------

def is_domain_available(domain_name, nc_api_key, nc_api_user, nc_client_ip, nc_use_sandbox):
    if not all([nc_api_key, nc_api_user, nc_client_ip, domain_name]):
        return (False, "Error: Missing API credentials or domain for live check.", 0)

    api_endpoint = (
        "https://api.sandbox.namecheap.com/xml.response"
        if nc_use_sandbox else "https://api.namecheap.com/xml.response"
    )
    params = {
        "ApiUser": nc_api_user,
        "ApiKey": nc_api_key,
        "UserName": nc_api_user,
        "Command": "namecheap.domains.check",
        "ClientIp": nc_client_ip,
        "DomainList": domain_name,
    }

    try:
        response = requests.get(api_endpoint, params=params, timeout=20)
        response.raise_for_status()

        root = ET.fromstring(response.content)
        ns = {"namecheap": "http://api.namecheap.com/xml.response"}
        errors_element = root.find("namecheap:Errors", ns)
        api_errors = errors_element.findall("namecheap:Error", ns) if errors_element is not None else []

        if api_errors:
            msgs = []
            for err in api_errors:
                if err.text:
                    msgs.append(err.text)
                    if err.get("Number") == "1011150":
                        m = re.search(r"Invalid request IP: ([\d\.]+)", err.text or "")
                        ip_seen = m.group(1) if m else "unknown"
                        return (False, f"Error: Namecheap rejected IP {ip_seen}. Whitelist this IP and update namecheap_client_ip.", 0)
            return (False, "Error: API - " + ", ".join(msgs), 0)

        command_response = root.find("namecheap:CommandResponse", ns)
        if command_response is None:
            return (False, "Error: Invalid API response (CommandResponse missing).", 0)

        domain_result = command_response.find(f".//namecheap:DomainCheckResult[@Domain='{domain_name}']", ns)
        if domain_result is None:
            status_attr = root.get("Status", "UNKNOWN")
            if status_attr == "ERROR" and not api_errors:
                return (False, f"Error: API Status='ERROR' for {domain_name} (no error text).", 0)
            return (False, f"Error: No DomainCheckResult for '{domain_name}'. Status: {status_attr}", 0)

        is_avail = domain_result.get("Available")
        price = round(random.uniform(5, 100), 2)  # placeholder (check API doesn't return price)

        if is_avail == "true":
            return (True, "Available (Live Check)", price)
        elif is_avail == "false":
            return (False, "Taken (Live Check)", price)
        else:
            return (False, f"Error: Unknown Available='{is_avail}' for {domain_name}.", 0)

    except requests.exceptions.Timeout:
        return (False, "Error: Namecheap API request timed out.", 0)
    except requests.exceptions.HTTPError as http_err:
        return (False, f"Error: HTTP {http_err.response.status_code}: {http_err.response.text[:100]}...", 0)
    except requests.exceptions.RequestException as e:
        return (False, f"Error: Network error to Namecheap: {e}", 0)
    except ET.ParseError as e:
        snippet = response.text[:200] if "response" in locals() and hasattr(response, "text") else "N/A"
        return (False, f"Error: XML parse failed: {e}. Snippet: {snippet}...", 0)
    except Exception:
        return (False, "Error: Unexpected error during live check.", 0)

# ----------------------------
# Variations / builders
# ----------------------------

SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP = 1000

def generate_smart_keyword_variations(base_keyword):
    if not isinstance(base_keyword, str):
        return []
    base = base_keyword.strip()
    return [base] if base else []

def _expand_list_with_wildcards(raw, commons, singles):
    expanded = set()
    if not raw:
        expanded.add("")
        return list(expanded)
    for item in [x.strip() for x in raw.split(",") if x.strip()]:
        if "*" in item:
            i = item.find("*")
            before, after = item[:i], item[i + 1 :]
            for c in commons:
                expanded.add(before + c + after)
            for s in singles:
                expanded.add(before + s + after)
        else:
            expanded.add(item)
    return list(expanded) or [""]

def _expand_prefixes(prefixes_str):
    return _expand_list_with_wildcards(prefixes_str, PREFIX_WILDCARD_COMMON_STRINGS, PREFIX_WILDCARD_SINGLE_CHARS)

def _expand_suffixes(suffixes_str):
    return _expand_list_with_wildcards(suffixes_str, SUFFIX_WILDCARD_COMMON_STRINGS, SUFFIX_WILDCARD_SINGLE_CHARS)

def _build_domain(prefix, base, suffix, ext, before_joiner="", after_joiner=""):
    parts = []
    if prefix:
        parts.append(prefix)
    if base and before_joiner and not prefix.endswith(before_joiner):
        parts.append(before_joiner)
    parts.append(base)
    if base and after_joiner and not suffix.startswith(after_joiner):
        parts.append(after_joiner)
    if suffix:
        parts.append(suffix)

    name_core = "".join(parts)

    if before_joiner in "-_" or after_joiner in "-_":
        char = "-" if "-" in (before_joiner, after_joiner) else "_"
        name_core = re.sub(rf"{char}{{2,}}", char, name_core)

    if not prefix and before_joiner and name_core.startswith(before_joiner) and not base.startswith(before_joiner):
        name_core = name_core[len(before_joiner) :]
    if not suffix and after_joiner and name_core.endswith(after_joiner) and not base.endswith(after_joiner):
        name_core = name_core[: -len(after_joiner)]

    if name_core in {before_joiner, after_joiner}:
        name_core = ""
    if not name_core or "*" in name_core:
        return None

    domain = f"{name_core}.{ext}"
    if ext.startswith(".") and not name_core.endswith(ext.lstrip(".")):
        domain = f"{name_core}{ext}"
    return domain

# ----------------------------
# Availability + URLs
# ----------------------------

def _check_availability(
    domain,
    registrar_choice,
    expired,
    pending_delete,
    min_price,
    max_price,
    config,
    can_use_live_check,
    nc_api_user,
    nc_api_key,
    nc_client_ip,
    nc_use_sandbox,
    nc_affiliate_id,
):
    use_live = (registrar_choice == "Namecheap API") and can_use_live_check(config)

    if use_live:
        creds = _extract_namecheap_creds(config)
        is_avail, status, price = is_domain_available(
            domain,
            creds["api_key"],
            creds["api_user"],
            creds["client_ip"],
            creds["use_sandbox"],
        )
        affiliate_id = creds["affiliate_id"]
    else:
        hint = ""
        if registrar_choice == "Namecheap API" and not can_use_live_check(config):
            hint = "Error: Namecheap API selected but credentials missing or incomplete. Using Mock."
        is_avail, mock_status, price = simple_mock_domain_check(
            domain, expired=expired, pending_delete=pending_delete
        )
        status = f"{mock_status} (Fallback from: {hint})" if hint else f"{mock_status} ({registrar_choice})"
        affiliate_id = ""

    if not (min_price <= price <= max_price):
        return None

    registrar_config = {}
    if config:
        registrar_config = next(
            (r for r in config.get("registrars", []) if r.get("name") == registrar_choice),
            {}
        )

    search_url = ""
    buy_url = ""
    if is_avail:
        if registrar_choice == "Namecheap API":
            aff = affiliate_id or registrar_config.get("affiliate_id", "")
            base = f"https://www.namecheap.com/domains/registration/results.aspx?domain={domain}"
            if aff:
                base += f"&affid={aff}"
            search_url = base
            buy_url = f"{base}&action=addtocart"
        else:
            registrar_module = get_registrar(registrar_choice)
            try:
                search_url = registrar_module.search_url(domain, registrar_config)
                buy_url = registrar_module.purchase_url(domain, registrar_config)
            except Exception:
                pass

    return (domain, is_avail, f"{status} - ${price:.2f}", search_url, buy_url)

# ----------------------------
# Public generator used by GUI
# ----------------------------

def check_domain(
    prefixes_str,
    base_keyword,
    suffixes_str,
    extensions_str,
    max_available_to_find=0,
    registrar_choice="Default Mock",
    config=None,
    stop_event=None,
    joiner_char="n/a",
    joiner_before_kw=0,
    joiner_after_kw=0,
    joiner_both_kw=0,
    exclude_numbers=False,
    max_chars=0,
    min_price=0,
    max_price=100,
    expired=False,
    pending_delete=False,
):
    # Extract Namecheap API credentials from config
    nc_api_user = config.get("namecheap_api_user", "") if config else ""
    nc_api_key = config.get("namecheap_api_key", "") if config else ""
    nc_client_ip = config.get("namecheap_client_ip", "") if config else ""
    nc_use_sandbox = config.get("namecheap_use_sandbox", True) if config else True
    nc_affiliate_id = config.get("namecheap_affiliate_id", "") if config else ""
    can_use_live_check = all([nc_api_user, nc_api_key, nc_client_ip]) and registrar_choice == "Namecheap API"

    logger.debug("check_domain: registrar_choice = '%s'", registrar_choice)
    logger.debug("check_domain: nc_api_user = '%s'", nc_api_user)
    logger.debug(
        "check_domain: nc_api_key = '%s'",
        (nc_api_key[:5] + '...' if nc_api_key else ''),
    )
    logger.debug("check_domain: nc_client_ip = '%s'", nc_client_ip)
    logger.debug("check_domain: nc_use_sandbox = %s", nc_use_sandbox)
    logger.debug("check_domain: nc_affiliate_id = '%s'", nc_affiliate_id)
    if not base_keyword.strip():
        return

    if (config or {}).get("user_preferences", {}).get("demo_account", False):
        registrar_choice = "Default Mock"
        logger.debug("Demo mode active: forcing mock checker.")

    original_user_keyword = base_keyword.strip()
    keywords_to_process = generate_smart_keyword_variations(original_user_keyword)
    parsed_prefixes = _expand_prefixes(prefixes_str)
    parsed_suffixes = _expand_suffixes(suffixes_str)
    parsed_extensions = [ext.strip() for ext in extensions_str.split(",") if ext.strip()] or ["com", "net", "org"]

    before_joiner = after_joiner = ""
    if joiner_char != "n/a" and joiner_char.strip():
        valid = joiner_char.strip()
        if joiner_both_kw == 1:
            before_joiner = after_joiner = valid
        else:
            if joiner_before_kw == 1:
                before_joiner = valid
            if joiner_after_kw == 1:
                after_joiner = valid

    available_found = 0
    variations_checked = 0

    for kw in keywords_to_process:
        if "*" in kw:
            continue
        if stop_event and stop_event.is_set():
            yield ("stopped", None, "Domain checking was stopped by the user.")
            return

        for prefix in parsed_prefixes:
            if stop_event and stop_event.is_set():
                yield ("stopped", None, "Domain checking was stopped by the user.")
                return
            for suffix in parsed_suffixes:
                if stop_event and stop_event.is_set():
                    yield ("stopped", None, "Domain checking was stopped by the user.")
                    return
                for ext in parsed_extensions:
                    if stop_event and stop_event.is_set():
                        yield ("stopped", None, "Domain checking was stopped by the user.")
                        return

                    if variations_checked >= SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP:
                        yield (
                            "system_limit",
                            original_user_keyword,
                            f"Checked {variations_checked} variations for '{original_user_keyword}'. System limit reached.",
                        )
                        yield (
                            "keyword_group_summary",
                            original_user_keyword,
                            {"total_checked": variations_checked, "available_found": available_found},
                        )
                        return

                    domain = _build_domain(prefix, kw, suffix, ext, before_joiner, after_joiner)
                    if not domain:
                        continue

                    name_core = domain.split(".")[0]
                    if exclude_numbers and any(ch.isdigit() for ch in domain):
                        continue
                    if max_chars > 0 and len(name_core) > max_chars:
                        continue

                    variations_checked += 1

                    result = _check_availability(
                        domain,
                        registrar_choice,
                        expired,
                        pending_delete,
                        min_price,
                        max_price,
                        config,
                        can_use_live_check,
                        nc_api_user,
                        nc_api_key,
                        nc_client_ip,
                        nc_use_sandbox,
                        nc_affiliate_id,
                    )
                    if result is None:
                        continue

                    d, is_avail, status_msg, search_url, buy_url = result
                    if is_avail:
                        available_found += 1
                        yield (d, True, status_msg, search_url, buy_url)
                        if max_available_to_find > 0 and available_found >= max_available_to_find:
                            yield (
                                "keyword_group_summary",
                                original_user_keyword,
                                {"total_checked": variations_checked, "available_found": available_found},
                            )
                            return
                    else:
                        yield (d, False, status_msg, "", "")

    yield (
        "keyword_group_summary",
        original_user_keyword,
        {"total_checked": variations_checked, "available_found": available_found},
    )

# ----------------------------
# Optional email utility
# ----------------------------

def send_email(sender_email_addr, sender_password, recipient_email_addr,
               subject, body, smtp_server_host, smtp_server_port=465):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = sender_email_addr
    msg["To"] = recipient_email_addr
    try:
        with smtplib.SMTP_SSL(smtp_server_host, smtp_server_port) as smtp:
            smtp.login(sender_email_addr, sender_password)
            smtp.sendmail(sender_email_addr, [recipient_email_addr], msg.as_string())
        return True
    except Exception:
        return False
