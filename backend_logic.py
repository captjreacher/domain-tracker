import time
import random
import smtplib
from email.mime.text import MIMEText
import re
import requests
import xml.etree.ElementTree as ET
import logging
from registrars import get_registrar

logger = logging.getLogger(__name__)

# Wildcard Replacement Lists
PREFIX_WILDCARD_COMMON_STRINGS = [
    'in', 'my', 'ex', 'go', 'be', 'pro', 'co', 're', 'un', 'de', 'ai', 'up', 'on', 'we', 'me', 'us', 'our',
    'top', 'new', 'best', 'get', 'hot', 'max', 'digi', 'tech', 'data', 'info', 'web', 'net', 'org', 'app'
]
PREFIX_WILDCARD_SINGLE_CHARS = ['a', 'i', 'o', 'u', 'x', 'z', 'e', 'c', 's', 'd', 'm', 'p', 'g']

SUFFIX_WILDCARD_COMMON_STRINGS = [
    'ly', 'er', 'io', 'app', 'net', 'com', 'zen', 'box', 'hub', 'lab', 'ify', 'ity', 'est', 'ist', 'ful',
    'ble', 'ing', 'tic', 'cal', 'now', 'me', 'go', 'do', 'buy', 'art', 'dev', 'digital', 'live', 'pro',
    'guru', 'global', 'guide', 'tech', 'data', 'zone', 'spot', 'link', 'pad', 'site', 'store', 'shop'
]
SUFFIX_WILDCARD_SINGLE_CHARS = ['s', 'r', 'd', 'l', 'y', 'z', 'x', 'c', 'k', 'e', 'a', 'o', 'u', 'p', 'm', 'g']

# --- Simple Mock Domain Check Function ---
def simple_mock_domain_check(domain_name, expired=False, pending_delete=False):
    """
    Basic mock: simulate some taken, some available.
    This is used if Namecheap API is not selected or credentials are an issue.
    """
    time.sleep(0.05) # Simulate latency
    price = round(random.uniform(5, 100), 2)
    status = "Taken (Mock)"
    if expired:
        status = "Expired (Mock)"
    elif pending_delete:
        status = "Pending Delete (Mock)"
    # More likely to be available to better test result accumulation
    if "taken" in domain_name or "error" in domain_name or random.choice([False, False, False, True]): # ~25% taken
        return (False, status, price)
    return (True, "Available (Mock)", price)

# --- Live Namecheap API Check ---
def is_domain_available(domain_name, nc_api_key, nc_api_user, nc_client_ip, nc_use_sandbox):
    """
    Checks domain availability using Namecheap API.
    Returns a tuple (available, status_message, price).
    """
    if not all([nc_api_key, nc_api_user, nc_client_ip, domain_name]):
        return (False, "Error: Missing API credentials or domain for live check.", 0)

    if nc_use_sandbox:
        api_endpoint = "https://api.sandbox.namecheap.com/xml.response"
    else:
        api_endpoint = "https://api.namecheap.com/xml.response"

    params = {
        "ApiUser": nc_api_user, "ApiKey": nc_api_key, "UserName": nc_api_user,
        "Command": "namecheap.domains.check", "ClientIp": nc_client_ip, "DomainList": domain_name
    }

    try:
        response = requests.get(api_endpoint, params=params, timeout=20)
        response.raise_for_status()

        root = ET.fromstring(response.content)
        ns = {'namecheap': 'http://api.namecheap.com/xml.response'}
        errors_element = root.find("namecheap:Errors", ns)
        api_errors = errors_element.findall("namecheap:Error", ns) if errors_element is not None else []

        if api_errors:
            error_messages = []
            for err in api_errors:
                if err.text is not None:
                    error_messages.append(err.text)
                    if err.get("Number") == "1011150":
                        match = re.search(r"Invalid request IP: ([\d\.]+)", err.text)
                        detected_ip_by_namecheap = match.group(1) if match else "unknown"
                        user_configured_ip = nc_client_ip
                        custom_error_msg = (
                            f"Error: Namecheap API - Invalid request IP. "
                            f"Namecheap rejected the request because it came from IP: {detected_ip_by_namecheap}. "
                            f"Your configured 'ClientIp' in the application is: {user_configured_ip}. "
                            f"Please ensure the IP address {detected_ip_by_namecheap} (or your current public IP if different) "
                            f"is whitelisted in your Namecheap API settings, and that 'namecheap_client_ip' in your "
                            f"config.json matches this whitelisted IP."
                        )
                        return (False, custom_error_msg, 0)
            return (False, f"Error: API - {', '.join(error_messages)}", 0)

        command_response = root.find("namecheap:CommandResponse", ns)
        if command_response is None:
            return (False, "Error: Invalid API response (CommandResponse missing).", 0)

        domain_check_result = command_response.find(f".//namecheap:DomainCheckResult[@Domain='{domain_name}']", ns)

        if domain_check_result is None:
            api_status_attr = root.get('Status', 'UNKNOWN')
            if api_status_attr == "ERROR" and not api_errors:
                 return (False, f"Error: API returned Status='ERROR' for {domain_name} (no specific error text provided by API).", 0)
            return (False, f"Error: No DomainCheckResult for '{domain_name}' in API response. Overall API Status: {api_status_attr}", 0)

        is_avail_str = domain_check_result.get("Available")
        price = None  # Namecheap availability API does not provide pricing data.

        if is_avail_str == "true": return (True, "Available (Live Check)", price)
        elif is_avail_str == "false": return (False, "Taken (Live Check)", price)
        else: return (False, f"Error: Unknown IsAvailable status '{is_avail_str}' for {domain_name}. XML Attribute was: '{domain_check_result.get('Available')}'", 0)

    except requests.exceptions.Timeout: return (False, "Error: Namecheap API request timed out.", 0)
    except requests.exceptions.HTTPError as http_err: return (False, f"Error: HTTP error {http_err.response.status_code} from Namecheap API - {http_err.response.text[:100]}...", 0)
    except requests.exceptions.RequestException as e: return (False, f"Error: Network request to Namecheap failed - {e}", 0)
    except ET.ParseError as e:
        malformed_xml_snippet = response.text[:200] if 'response' in locals() and hasattr(response, 'text') else "N/A"
        return (False, f"Error: Failed to parse Namecheap XML response - {e}. Snippet: {malformed_xml_snippet}...", 0)
    except Exception as e: return (False, f"Error: An unexpected error occurred during live check. Please check logs or consult support.", 0)

SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP = 1000
MAX_SMART_KEYWORD_VARIATIONS = 10
COMMON_WILDCARD_WORDS = [
    'app', 'site', 'store', 'shop', 'online', 'best', 'top', 'new', 'my', 'get',
    'co', 'io', 'ly', 'tech', 'tv', 'web', 'net', 'org', 'art', 'buy',
    'club', 'dev', 'digital', 'live', 'pro', 'guru', 'global', 'guide'
]

def generate_smart_keyword_variations(base_keyword):
    if not isinstance(base_keyword, str):
        return []
    return [base_keyword.strip()] if base_keyword.strip() else []


def _expand_prefixes(prefixes):
    """Expand prefixes handling strings, iterables, and wildcard "*" values."""

    if isinstance(prefixes, str):
        items = [p.strip() for p in prefixes.split(',')]
    else:
        items = [str(p).strip() for p in prefixes]

    expanded = set()
    include_blank = False

    for prefix in items:
        if prefix == "":
            include_blank = True
            continue
        if "*" in prefix:
            star = prefix.find("*")
            before, after = prefix[:star], prefix[star + 1:]
            for common in PREFIX_WILDCARD_COMMON_STRINGS:
                expanded.add(before + common + after)
            for char in PREFIX_WILDCARD_SINGLE_CHARS:
                expanded.add(before + char + after)
        else:
            expanded.add(prefix)

    if include_blank or not expanded:
        expanded.add("")
    return list(expanded)


def _expand_suffixes(suffixes):
    """Expand suffixes handling strings, iterables, and wildcard "*" values."""

    if isinstance(suffixes, str):
        items = [s.strip() for s in suffixes.split(',')]
    else:
        items = [str(s).strip() for s in suffixes]

    expanded = set()
    include_blank = False

    for suffix in items:
        if suffix == "":
            include_blank = True
            continue
        if "*" in suffix:
            star = suffix.find("*")
            before, after = suffix[:star], suffix[star + 1:]
            for common in SUFFIX_WILDCARD_COMMON_STRINGS:
                expanded.add(before + common + after)
            for char in SUFFIX_WILDCARD_SINGLE_CHARS:
                expanded.add(before + char + after)
        else:
            expanded.add(suffix)

    if include_blank or not expanded:
        expanded.add("")
    return list(expanded)


def _build_domain(prefix, base, suffix, ext, before_joiner="", after_joiner=""):
    """Combine pieces into a domain, handling joiners and edge cases."""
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
        name_core = re.sub(fr"{char}{{2,}}", char, name_core)
    if not prefix and before_joiner and name_core.startswith(before_joiner) and not base.startswith(before_joiner):
        name_core = name_core[len(before_joiner):]
    if not suffix and after_joiner and name_core.endswith(after_joiner) and not base.endswith(after_joiner):
        name_core = name_core[:-len(after_joiner)]
    if name_core in {before_joiner, after_joiner}:
        name_core = ""
    if not name_core or "*" in name_core:
        return None
    domain = f"{name_core}.{ext}"
    if ext.startswith(".") and not name_core.endswith(ext.lstrip(".")):
        domain = f"{name_core}{ext}"
    return domain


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
    """Check availability using live or mock lookups and build URLs."""
    if can_use_live_check:
        time.sleep(0.2)
        is_avail, status, price = is_domain_available(domain, nc_api_key, nc_api_user, nc_client_ip, nc_use_sandbox)
    else:
        err = "Error: Namecheap API selected but credentials missing or incomplete. Using Mock." if registrar_choice == "Namecheap API" else ""
        is_avail, mock_status, price = simple_mock_domain_check(domain, expired=expired, pending_delete=pending_delete)
        status = f"{mock_status} (Fallback from: {err})" if err else f"{mock_status} ({registrar_choice})"
    price_in_range = True
    if price is not None:
        price_in_range = min_price <= price <= max_price
    if not price_in_range:
        return None
    registrar_config = next((r for r in config.get("registrars", []) if r.get("name") == registrar_choice), {}) if config else {}
    search_url = buy_url = ""
    if is_avail:
        if registrar_choice == "Namecheap API" and nc_affiliate_id:
            search_url = f"https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={nc_affiliate_id}"
            buy_url = f"{search_url}&action=addtocart"
        else:
            registrar_module = get_registrar(registrar_choice)
            try:
                search_url = registrar_module.search_url(domain, registrar_config)
                buy_url = registrar_module.purchase_url(domain, registrar_config)
            except Exception:  # pragma: no cover - defensive
                pass
    if price is None:
        price_text = "Price: check registrar"
    else:
        price_text = f"Price: ${price:.2f} (simulated)" if not can_use_live_check else f"Price: ${price:.2f}"

    return (domain, is_avail, f"{status} - {price_text}", search_url, buy_url)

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
    logger.debug("--- check_domain called with config: %s", config)
    user_prefs = config.get("user_preferences", {}) if config else {}
    nc_api_user = user_prefs.get("namecheap_api_username", "")
    nc_api_key = user_prefs.get("namecheap_api_key", "")
    nc_client_ip = user_prefs.get("namecheap_client_ip", "")
    nc_use_sandbox = user_prefs.get("namecheap_use_sandbox", True)
    nc_affiliate_id = user_prefs.get("namecheap_affiliate_id", "")
    is_demo_mode = user_prefs.get('demo_account', False)

    effective_registrar = registrar_choice
    if is_demo_mode:
        effective_registrar = "Default Mock"

    can_use_live_check = all([nc_api_user, nc_api_key, nc_client_ip]) and effective_registrar == "Namecheap API"

    logger.debug("check_domain: registrar_choice = '%s'", registrar_choice)
    logger.debug("check_domain: effective_registrar = '%s'", effective_registrar)
    logger.debug("check_domain: nc_api_user = '%s'", nc_api_user)
    logger.debug("check_domain: nc_api_key = '%s'", (nc_api_key[:5] + '...' if nc_api_key else ''))
    logger.debug("check_domain: nc_client_ip = '%s'", nc_client_ip)
    logger.debug("check_domain: nc_use_sandbox = %s", nc_use_sandbox)
    logger.debug("check_domain: nc_affiliate_id = '%s'", nc_affiliate_id)
    logger.debug("check_domain: is_demo_mode = %s", is_demo_mode)
    logger.debug("check_domain: can_use_live_check = %s", can_use_live_check)
    if not base_keyword.strip():
        return

    original_user_keyword = base_keyword.strip()
    keywords_to_process = generate_smart_keyword_variations(original_user_keyword)
    parsed_prefixes = _expand_prefixes(prefixes_str)
    parsed_suffixes = _expand_suffixes(suffixes_str)
    parsed_extensions = [ext.strip() for ext in extensions_str.split(',') if ext.strip()] or ["com", "net", "org"]

    available_found_count = 0
    variations_checked_count = 0

    if is_demo_mode:
        logger.debug("Demo mode is active. Forcing use of mock domain checker.")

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

    for kw_variant in keywords_to_process:
        if "*" in kw_variant:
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
                    if variations_checked_count >= SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP:
                        yield (
                            "system_limit",
                            original_user_keyword,
                            f"Checked {variations_checked_count} variations for the keyword group starting with '{original_user_keyword}'. System limit reached.",
                        )
                        yield (
                            "keyword_group_summary",
                            original_user_keyword,
                            {"total_checked": variations_checked_count, "available_found": available_found_count},
                        )
                        return
                    domain_to_check = _build_domain(prefix, kw_variant, suffix, ext, before_joiner, after_joiner)
                    if not domain_to_check:
                        continue
                    name_core = domain_to_check.split('.')[0]
                    if exclude_numbers and any(ch.isdigit() for ch in domain_to_check):
                        continue
                    if max_chars > 0 and len(name_core) > max_chars:
                        continue
                    variations_checked_count += 1
                    result = _check_availability(
                        domain_to_check,
                        effective_registrar,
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
                    domain_checked, is_avail, status_msg, search_url, buy_url = result
                    if is_avail:
                        available_found_count += 1
                        yield (domain_checked, True, status_msg, search_url, buy_url)
                        if max_available_to_find > 0 and available_found_count >= max_available_to_find:
                            yield (
                                "keyword_group_summary",
                                original_user_keyword,
                                {"total_checked": variations_checked_count, "available_found": available_found_count},
                            )
                            return
                    else:
                        yield (domain_checked, False, status_msg, "", "")


    yield (
        "keyword_group_summary",
        original_user_keyword,
        {"total_checked": variations_checked_count, "available_found": available_found_count},
    )

def send_email(sender_email_addr, sender_password, recipient_email_addr,
               subject, body, smtp_server_host, smtp_server_port=465):
    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = sender_email_addr
    msg['To'] = recipient_email_addr
    try:
        with smtplib.SMTP_SSL(smtp_server_host, smtp_server_port) as smtp:
            smtp.login(sender_email_addr, sender_password)
            smtp.sendmail(sender_email_addr, [recipient_email_addr], msg.as_string())
        return True
    except Exception as e:
        return False
