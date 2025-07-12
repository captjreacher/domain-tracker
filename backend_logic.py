import time
import random
import smtplib
from email.mime.text import MIMEText
import re
import requests
import xml.etree.ElementTree as ET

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
def simple_mock_domain_check(domain_name):
    """
    Basic mock: simulate some taken, some available.
    This is used if Namecheap API is not selected or credentials are an issue.
    """
    # print(f"DEBUG: Using simple_mock_domain_check for {domain_name}")
    time.sleep(0.05) # Simulate latency
    # More likely to be available to better test result accumulation
    if "taken" in domain_name or "error" in domain_name or random.choice([False, False, False, True]): # ~25% taken
        return (False, "Taken (Mock)")
    return (True, "Available (Mock)")

# --- Live Namecheap API Check ---
def is_domain_available(domain_name, nc_api_key, nc_api_user, nc_client_ip, nc_use_sandbox):
    """
    Checks domain availability using Namecheap API.
    Returns a tuple (available, status_message).
    """
    if not all([nc_api_key, nc_api_user, nc_client_ip, domain_name]):
        return (False, "Error: Missing API credentials or domain for live check.")

    if nc_use_sandbox:
        api_endpoint = "https://api.sandbox.namecheap.com/xml.response"
    else:
        api_endpoint = "https://api.namecheap.com/xml.response"

    params = {
        "ApiUser": nc_api_user, "ApiKey": nc_api_key, "UserName": nc_api_user,
        "Command": "namecheap.domains.check", "ClientIp": nc_client_ip, "DomainList": domain_name
    }

    try:
        print(f"DEBUG: Calling Namecheap API: {api_endpoint} with params: {params}")
        response = requests.get(api_endpoint, params=params, timeout=20)
        response.raise_for_status()
        print(f"DEBUG: Namecheap API raw response: {response.text}")

        root = ET.fromstring(response.content)
        ns = {'namecheap': 'http://api.namecheap.com/xml.response'}
        errors_element = root.find("namecheap:Errors", ns)
        api_errors = errors_element.findall("namecheap:Error", ns) if errors_element is not None else []

        if api_errors:
            error_messages = []
            for err in api_errors:
                if err.text is not None:
                    error_messages.append(err.text)
                    # Check for specific error 1011150
                    if err.get("Number") == "1011150":
                        # Try to extract the detected IP from the error message
                        # Example message: "Invalid request IP: XX.XX.XX.XX"
                        match = re.search(r"Invalid request IP: ([\d\.]+)", err.text)
                        detected_ip_by_namecheap = match.group(1) if match else "unknown"
                        user_configured_ip = nc_client_ip # From function params
                        custom_error_msg = (
                            f"Error: Namecheap API - Invalid request IP. "
                            f"Namecheap rejected the request because it came from IP: {detected_ip_by_namecheap}. "
                            f"Your configured 'ClientIp' in the application is: {user_configured_ip}. "
                            f"Please ensure the IP address {detected_ip_by_namecheap} (or your current public IP if different) "
                            f"is whitelisted in your Namecheap API settings, and that 'namecheap_client_ip' in your "
                            f"config.json matches this whitelisted IP."
                        )
                        return (False, custom_error_msg)
            return (False, f"Error: API - {', '.join(error_messages)}")

        command_response = root.find("namecheap:CommandResponse", ns)
        if command_response is None:
            return (False, "Error: Invalid API response (CommandResponse missing).")

        domain_check_result = command_response.find(f".//namecheap:DomainCheckResult[@Domain='{domain_name}']", ns)

        if domain_check_result is None:
            api_status_attr = root.get('Status', 'UNKNOWN')
            if api_status_attr == "ERROR" and not api_errors:
                 return (False, f"Error: API returned Status='ERROR' for {domain_name} (no specific error text provided by API).")
            return (False, f"Error: No DomainCheckResult for '{domain_name}' in API response. Overall API Status: {api_status_attr}")

        # Debug lines removed.
        # The fix is to use .get("Available") instead of .get("IsAvailable")
        is_avail_str = domain_check_result.get("Available")

        if is_avail_str == "true": return (True, "Available (Live Check)")
        elif is_avail_str == "false": return (False, "Taken (Live Check)")
        else: return (False, f"Error: Unknown IsAvailable status '{is_avail_str}' for {domain_name}. XML Attribute was: '{domain_check_result.get('Available')}'")

    except requests.exceptions.Timeout: return (False, "Error: Namecheap API request timed out.")
    except requests.exceptions.HTTPError as http_err: return (False, f"Error: HTTP error {http_err.response.status_code} from Namecheap API - {http_err.response.text[:100]}...")
    except requests.exceptions.RequestException as e: return (False, f"Error: Network request to Namecheap failed - {e}")
    except ET.ParseError as e:
        malformed_xml_snippet = response.text[:200] if 'response' in locals() and hasattr(response, 'text') else "N/A"
        return (False, f"Error: Failed to parse Namecheap XML response - {e}. Snippet: {malformed_xml_snippet}...")
    except Exception as e: return (False, f"Error: An unexpected error occurred during live check. Please check logs or consult support.")

SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP = 1000
MAX_SMART_KEYWORD_VARIATIONS = 10
COMMON_WILDCARD_WORDS = [
    'app', 'site', 'store', 'shop', 'online', 'best', 'top', 'new', 'my', 'get',
    'co', 'io', 'ly', 'tech', 'tv', 'web', 'net', 'org', 'art', 'buy',
    'club', 'dev', 'digital', 'live', 'pro', 'guru', 'global', 'guide'
]

def generate_smart_keyword_variations(base_keyword):
    # Ensure base_keyword is a string, handle if None or other types are passed unexpectedly
    if not isinstance(base_keyword, str):
        # Or raise an error, or return empty list, depending on desired strictness
        return []
    # Temporarily simplified to focus on prefix/suffix wildcard logic.
    # It no longer processes '*' for base_keywords itself,
    # nor does it do vowel swaps or other appends.
    return [base_keyword.strip()] if base_keyword.strip() else []

def check_domain(prefixes_str, base_keyword, suffixes_str, extensions_str,
                 max_available_to_find=0, registrar_choice="Default Mock", config=None, stop_event=None,
                 joiner_char="n/a", joiner_before_kw=0, joiner_after_kw=0, joiner_both_kw=0,
                 nc_api_key="", nc_api_user="", nc_client_ip="", nc_use_sandbox=True, nc_affiliate_id=""):
    print(f"DEBUG check_domain: registrar_choice = '{registrar_choice}'")
    print(f"DEBUG check_domain: nc_api_user = '{nc_api_user}'")
    print(f"DEBUG check_domain: nc_api_key = '{(nc_api_key[:5] + '...' if nc_api_key else '')}'")
    print(f"DEBUG check_domain: nc_client_ip = '{nc_client_ip}'")
    print(f"DEBUG check_domain: nc_use_sandbox = {nc_use_sandbox}")
    print(f"DEBUG check_domain: nc_affiliate_id = '{nc_affiliate_id}'")
    if not base_keyword.strip(): return

    original_user_keyword = base_keyword.strip()
    keywords_to_process = generate_smart_keyword_variations(original_user_keyword)

    # Process Prefixes with Wildcard Expansion
    raw_prefix_inputs = [p.strip() for p in prefixes_str.split(',') if p.strip()]
    expanded_parsed_prefixes = set() # Use a set to avoid duplicates initially

    if not raw_prefix_inputs:
        expanded_parsed_prefixes.add("") # Case for no prefix input
    else:
        for input_prefix in raw_prefix_inputs:
            if "*" in input_prefix:
                first_star_index = input_prefix.find("*")
                p_before_star = input_prefix[:first_star_index]
                p_after_star = input_prefix[first_star_index+1:] # Part after the first star

                for common_str in PREFIX_WILDCARD_COMMON_STRINGS:
                    expanded_parsed_prefixes.add(p_before_star + common_str + p_after_star)
                for char_val in PREFIX_WILDCARD_SINGLE_CHARS:
                    expanded_parsed_prefixes.add(p_before_star + char_val + p_after_star)
                # Do not add the original input_prefix containing '*'
            else:
                expanded_parsed_prefixes.add(input_prefix) # Add non-wildcard prefix as is

    # Convert set to list for iteration; ensure [""] if empty (e.g. if only '*' was input and resulted in no valid expansions)
    parsed_prefixes = list(expanded_parsed_prefixes)
    if not parsed_prefixes: # If the set is empty after processing (e.g. user only entered '*' and it expanded to nothing)
        parsed_prefixes = [""] # Default to one iteration with an empty prefix

    # Process Suffixes with Wildcard Expansion
    raw_suffix_inputs = [s.strip() for s in suffixes_str.split(',') if s.strip()]
    expanded_parsed_suffixes = set() # Use a set to avoid duplicates initially

    if not raw_suffix_inputs:
        expanded_parsed_suffixes.add("") # Case for no suffix input
    else:
        for input_suffix in raw_suffix_inputs:
            if "*" in input_suffix:
                first_star_index = input_suffix.find("*")
                s_before_star = input_suffix[:first_star_index]
                s_after_star = input_suffix[first_star_index+1:] # Part after the first star

                for common_str in SUFFIX_WILDCARD_COMMON_STRINGS:
                    expanded_parsed_suffixes.add(s_before_star + common_str + s_after_star)
                for char_val in SUFFIX_WILDCARD_SINGLE_CHARS:
                    expanded_parsed_suffixes.add(s_before_star + char_val + s_after_star)
                # Do not add the original input_suffix containing '*'
            else:
                expanded_parsed_suffixes.add(input_suffix) # Add non-wildcard suffix as is

    # Convert set to list for iteration; ensure [""] if empty
    parsed_suffixes = list(expanded_parsed_suffixes)
    if not parsed_suffixes:
        parsed_suffixes = [""] # Default to one iteration with an empty suffix

    parsed_extensions = [ext.strip() for ext in extensions_str.split(',') if ext.strip()]
    if not parsed_extensions: parsed_extensions = ["com", "net", "org"]
    available_found_count = 0
    variations_checked_count = 0

    print(f"DEBUG check_domain: Condition part 1 (registrar_choice == 'Namecheap API'): {registrar_choice == 'Namecheap API'}")
    print(f"DEBUG check_domain: Condition part 2 (bool(nc_api_key)): {bool(nc_api_key)}")
    print(f"DEBUG check_domain: Condition part 3 (bool(nc_api_user)): {bool(nc_api_user)}")
    print(f"DEBUG check_domain: Condition part 4 (bool(nc_client_ip)): {bool(nc_client_ip)}")
    # Define can_use_live_check based on the actual logic used by the 'if' statement
    can_use_live_check = registrar_choice == "Namecheap API" and all([nc_api_key, nc_api_user, nc_client_ip])
    print(f"DEBUG check_domain: Overall condition for live check (can_use_live_check): {can_use_live_check}")

    for current_base_keyword_variant in keywords_to_process:
        if "*" in current_base_keyword_variant:
            # print(f"DEBUG: Skipping base keyword variant with '*': {current_base_keyword_variant}") # Optional debug
            continue # Skip this variant entirely if it contains a literal '*'

        if stop_event and stop_event.is_set(): yield ("stopped", None, "Domain checking was stopped by the user."); return
        actual_before_joiner = ""; actual_after_joiner = ""
        if joiner_char != "n/a" and joiner_char.strip() != "":
            valid_joiner_char = joiner_char.strip()
            if joiner_both_kw == 1: actual_before_joiner = valid_joiner_char; actual_after_joiner = valid_joiner_char
            else:
                if joiner_before_kw == 1: actual_before_joiner = valid_joiner_char
                if joiner_after_kw == 1: actual_after_joiner = valid_joiner_char

        for prefix_part in parsed_prefixes:
            if stop_event and stop_event.is_set(): yield ("stopped", None, "Domain checking was stopped by the user."); return
            for suffix_part in parsed_suffixes:
                if stop_event and stop_event.is_set(): yield ("stopped", None, "Domain checking was stopped by the user."); return
                name_parts = []
                if prefix_part: name_parts.append(prefix_part)
                if current_base_keyword_variant and actual_before_joiner:
                    if not prefix_part.endswith(actual_before_joiner): name_parts.append(actual_before_joiner)
                name_parts.append(current_base_keyword_variant)
                if current_base_keyword_variant and actual_after_joiner:
                    if not suffix_part.startswith(actual_after_joiner): name_parts.append(actual_after_joiner)
                if suffix_part: name_parts.append(suffix_part)
                name_core_intermediate = "".join(name_parts)
                name_core = name_core_intermediate
                if actual_before_joiner == "-" or actual_after_joiner == "-": name_core = re.sub(r'-{2,}', '-', name_core_intermediate)
                elif actual_before_joiner == "_" or actual_after_joiner == "_": name_core = re.sub(r'_{2,}', '_', name_core_intermediate)
                if not prefix_part and name_core.startswith(actual_before_joiner) and actual_before_joiner:
                     if not current_base_keyword_variant.startswith(actual_before_joiner): name_core = name_core[len(actual_before_joiner):]
                if not suffix_part and name_core.endswith(actual_after_joiner) and actual_after_joiner:
                     if not current_base_keyword_variant.endswith(actual_after_joiner): name_core = name_core[:-len(actual_after_joiner)]
                if name_core == actual_before_joiner and name_core == actual_after_joiner and name_core: name_core = ""
                elif name_core == actual_before_joiner and actual_before_joiner and not actual_after_joiner: name_core = ""
                elif name_core == actual_after_joiner and actual_after_joiner and not actual_before_joiner: name_core = ""
                if not name_core: # If name_core became empty after joiner logic (e.g. only joiners, no actual parts)
                    # print(f"DEBUG: Skipping empty name_core derived from: P='{prefix_part}', K='{current_base_keyword_variant}', S='{suffix_part}' Joiners: '{actual_before_joiner}', '{actual_after_joiner}'")
                    continue # Skip to the next suffix_part, or prefix_part if no suffixes

                if "*" in name_core:
                    # print(f"DEBUG: Skipping name_core containing '*': {name_core}") # Optional debug
                    continue # Skip this name_core entirely if it somehow still contains a literal '*'

                for ext_part in parsed_extensions:
                    if stop_event and stop_event.is_set(): yield ("stopped", None, "Domain checking was stopped by the user."); return
                    if variations_checked_count >= SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP:
                        yield ("system_limit", original_user_keyword, f"Checked {variations_checked_count} variations for the keyword group starting with '{original_user_keyword}'. System limit reached.")
                        yield ("keyword_group_summary", original_user_keyword, {"total_checked": variations_checked_count, "available_found": available_found_count}); return
                    domain_to_check = f"{name_core}.{ext_part}"
                    if ext_part.startswith(".") and name_core.endswith(ext_part.lstrip(".")): pass
                    elif ext_part.startswith("."): domain_to_check = f"{name_core}{ext_part}"

                    variations_checked_count += 1
                    is_avail = False
                    status_msg = "Error: Check not performed."

                    if can_use_live_check:
                        time.sleep(0.2) # Further reduced delay for rate limiting
                        is_avail, status_msg = is_domain_available(domain_to_check, nc_api_key, nc_api_user, nc_client_ip, nc_use_sandbox)
                    else:
                        if registrar_choice == "Namecheap API": # Credentials were missing
                            status_msg = "Error: Namecheap API selected but credentials missing or incomplete. Using Mock."
                        # For "Default Mock" or any other non-Namecheap API choice, or if Namecheap creds were missing.
                        is_avail, mock_status_detail = simple_mock_domain_check(domain_to_check)
                        if "Error: Namecheap API selected" in status_msg: # Keep the error if it was a creds issue
                             status_msg = f"{mock_status_detail} (Fallback from: {status_msg})"
                        else: # Just use the mock status for other registrars
                             status_msg = f"{mock_status_detail} ({registrar_choice})"


                    if is_avail:
                        available_found_count += 1
                        # Construct affiliate URLs if registrar is Namecheap and affiliate ID is present
                        if registrar_choice == "Namecheap API" and nc_affiliate_id:
                            search_url = f"https://www.namecheap.com/domains/registration/results.aspx?domain={domain_to_check}&affid={nc_affiliate_id}"
                            buy_url = f"https://www.namecheap.com/domains/registration/results.aspx?domain={domain_to_check}&affid={nc_affiliate_id}&action=addtocart"
                        else:
                            search_url, buy_url = "", ""
                        yield (domain_to_check, True, status_msg, search_url, buy_url)
                        if max_available_to_find > 0 and available_found_count >= max_available_to_find:
                            yield ("keyword_group_summary", original_user_keyword, {"total_checked": variations_checked_count, "available_found": available_found_count}); return
                    else:
                        yield (domain_to_check, False, status_msg, "", "")

    yield ("keyword_group_summary", original_user_keyword, {"total_checked": variations_checked_count, "available_found": available_found_count})

def send_email(sender_email_addr, sender_password, recipient_email_addr,
               subject, body, smtp_server_host, smtp_server_port=465):
    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = sender_email_addr
    msg['To'] = recipient_email_addr
    try:
        print(f"Attempting to send email via {smtp_server_host}:{smtp_server_port} from {sender_email_addr} to {recipient_email_addr}")
        with smtplib.SMTP_SSL(smtp_server_host, smtp_server_port) as smtp:
            smtp.login(sender_email_addr, sender_password)
            smtp.sendmail(sender_email_addr, [recipient_email_addr], msg.as_string())
        print("Email sent successfully through backend_logic!")
        return True
    except Exception as e:
        print(f"Error sending email through backend_logic: {e}")
        return False
