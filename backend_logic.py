import time
import random
import smtplib # For sending emails
from email.mime.text import MIMEText # For constructing email messages
import re # For joiner cleanup

# --- Mocking requests library ---
class MockResponse:
    def __init__(self, status_code, text=""):
        self.status_code = status_code
        self.text = text

def mock_get(url):
    """Mocks an HTTP GET request."""
    time.sleep(0.05)
    if "taken" in url or "error" in url or random.choice([True, False, False]):
        error_code = random.choice([404, 500, 403, 400])
        error_text = f"Simulated error page for status {error_code}"
        return MockResponse(error_code, error_text)
    return MockResponse(200, "Simulated success page")
# --- End Mocking ---

def is_domain_available(domain_name):
    """
    Simulates checking domain availability via an HTTP request.
    Returns a tuple (available, status_message).
    """
    response = mock_get(f"https://api.example.com/check?domain={domain_name}")
    if response.status_code in [200, 201]:
        return (True, "Available")
    else:
        return (False, f"Failed: HTTP {response.status_code}")

SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP = 1000
MAX_SMART_KEYWORD_VARIATIONS = 10

COMMON_WILDCARD_WORDS = [
    'app', 'site', 'store', 'shop', 'online', 'best', 'top', 'new', 'my', 'get',
    'co', 'io', 'ly', 'tech', 'tv', 'web', 'net', 'org', 'art', 'buy',
    'club', 'dev', 'digital', 'live', 'pro', 'guru', 'global', 'guide'
]


def generate_smart_keyword_variations(base_keyword):
    """Generates simple variations of a base keyword, including basic wildcard '*' expansion."""
    variations = {base_keyword} # Use a set to avoid duplicates

    if "*" in base_keyword:
        temp_wildcard_expansions = set()
        first_star_index = base_keyword.find("*")

        if first_star_index != -1:
            prefix_part = base_keyword[:first_star_index]
            suffix_part = base_keyword[first_star_index+1:] # Part after the first star (handles if more stars exist)

            # Replace with letters a-z
            for i in range(ord('a'), ord('z') + 1):
                if len(temp_wildcard_expansions) + len(variations) >= MAX_SMART_KEYWORD_VARIATIONS:
                    break
                temp_wildcard_expansions.add(prefix_part + chr(i) + suffix_part)

            # Replace with common words
            for word in COMMON_WILDCARD_WORDS:
                if len(temp_wildcard_expansions) + len(variations) >= MAX_SMART_KEYWORD_VARIATIONS:
                    break
                temp_wildcard_expansions.add(prefix_part + word + suffix_part)

        variations.update(temp_wildcard_expansions)
        # If a wildcard is present, only perform wildcard expansion for this base_keyword.
        # Further smart variations (vowel swap, appends) will not be applied to the original wildcard keyword.
        return list(variations)[:MAX_SMART_KEYWORD_VARIATIONS]

    # If no wildcard, proceed with existing vowel swap and append logic
    # 1. Vowel substitutions (simple, first occurrence)
    vowel_map = {'a': 'e', 'e': 'i', 'i': 'y', 'o': 'u', 'u': 'oo'}
    for vowel, replacement in vowel_map.items():
        if len(variations) >= MAX_SMART_KEYWORD_VARIATIONS: break
        if vowel in base_keyword:
            variations.add(base_keyword.replace(vowel, replacement, 1))

    # 2. Common appends
    appends = ['s', 'ly', 'er', 'app', 'shop', 'store', 'online', '24', '365', '101', '247', '360']
    for item in appends:
        if len(variations) >= MAX_SMART_KEYWORD_VARIATIONS: break
        variations.add(base_keyword + item)

    return list(variations)[:MAX_SMART_KEYWORD_VARIATIONS]


def check_domain(prefixes_str, base_keyword, suffixes_str, extensions_str,
                 max_available_to_find=0, registrar_choice=None, config=None, stop_event=None,
                 joiner_char="n/a", joiner_before_kw=0, joiner_after_kw=0, joiner_both_kw=0):
    if not base_keyword.strip():
        # Ensure counters are initialized if returning early, though they won't be used for summary
        # variations_checked_count = 0
        # available_found_count = 0
        return

    original_user_keyword = base_keyword.strip()
    keywords_to_process = generate_smart_keyword_variations(original_user_keyword)

    parsed_prefixes = [p.strip() for p in prefixes_str.split(',') if p.strip()]
    if not parsed_prefixes: parsed_prefixes = [""]

    parsed_suffixes = [s.strip() for s in suffixes_str.split(',') if s.strip()]
    if not parsed_suffixes: parsed_suffixes = [""]

    parsed_extensions = [ext.strip() for ext in extensions_str.split(',') if ext.strip()]
    if not parsed_extensions: parsed_extensions = ["com", "net", "org"]

    available_found_count = 0
    variations_checked_count = 0

    for current_base_keyword_variant in keywords_to_process:
        if stop_event and stop_event.is_set():
            yield ("stopped", None, "Domain checking was stopped by the user.")
            return

        actual_before_joiner = ""
        actual_after_joiner = ""
        if joiner_char != "n/a" and joiner_char.strip() != "":
            valid_joiner_char = joiner_char.strip()
            if joiner_both_kw == 1:
                actual_before_joiner = valid_joiner_char
                actual_after_joiner = valid_joiner_char
            else:
                if joiner_before_kw == 1:
                    actual_before_joiner = valid_joiner_char
                if joiner_after_kw == 1:
                    actual_after_joiner = valid_joiner_char

        for prefix_part in parsed_prefixes:
            if stop_event and stop_event.is_set():
                yield ("stopped", None, "Domain checking was stopped by the user."); return
            for suffix_part in parsed_suffixes:
                if stop_event and stop_event.is_set():
                    yield ("stopped", None, "Domain checking was stopped by the user."); return

                name_parts = []
                if prefix_part: name_parts.append(prefix_part)
                if current_base_keyword_variant and actual_before_joiner:
                    if not prefix_part.endswith(actual_before_joiner): name_parts.append(actual_before_joiner)
                name_parts.append(current_base_keyword_variant)
                if current_base_keyword_variant and actual_after_joiner:
                    if not suffix_part.startswith(actual_after_joiner): name_parts.append(actual_after_joiner)
                if suffix_part: name_parts.append(suffix_part)

                name_core_intermediate = "".join(name_parts)
                name_core = name_core_intermediate # Default if no specific joiner cleaning needed

                if actual_before_joiner == "-" or actual_after_joiner == "-":
                    name_core = re.sub(r'-{2,}', '-', name_core_intermediate)
                elif actual_before_joiner == "_" or actual_after_joiner == "_":
                    name_core = re.sub(r'_{2,}', '_', name_core_intermediate)

                if not prefix_part and name_core.startswith(actual_before_joiner) and actual_before_joiner:
                     if not current_base_keyword_variant.startswith(actual_before_joiner):
                        name_core = name_core[len(actual_before_joiner):]
                if not suffix_part and name_core.endswith(actual_after_joiner) and actual_after_joiner:
                     if not current_base_keyword_variant.endswith(actual_after_joiner):
                        name_core = name_core[:-len(actual_after_joiner)]

                if name_core == actual_before_joiner and name_core == actual_after_joiner and name_core:
                    name_core = ""
                elif name_core == actual_before_joiner and actual_before_joiner and not actual_after_joiner:
                     name_core = ""
                elif name_core == actual_after_joiner and actual_after_joiner and not actual_before_joiner:
                     name_core = ""

                if not name_core: continue

                for ext_part in parsed_extensions:
                    if stop_event and stop_event.is_set():
                        yield ("stopped", None, "Domain checking was stopped by the user."); return

                    if variations_checked_count >= SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP:
                        yield ("system_limit", original_user_keyword, f"Checked {variations_checked_count} variations for the keyword group starting with '{original_user_keyword}'. System limit reached.")

                        yield ("keyword_group_summary", original_user_keyword, {"total_checked": variations_checked_count, "available_found": available_found_count})
                        return

                    domain_to_check = f"{name_core}.{ext_part}"
                    if ext_part.startswith(".") and name_core.endswith(ext_part.lstrip(".")): pass
                    elif ext_part.startswith("."): domain_to_check = f"{name_core}{ext_part}"

                    variations_checked_count += 1
                    is_avail, status_msg = is_domain_available(domain_to_check)

                    if is_avail:
                        available_found_count += 1
                        yield (domain_to_check, True, status_msg)
                        if max_available_to_find > 0 and available_found_count >= max_available_to_find:
                            yield ("keyword_group_summary", original_user_keyword, {"total_checked": variations_checked_count, "available_found": available_found_count})
                            return
                    else:
                        yield (domain_to_check, False, status_msg)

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
