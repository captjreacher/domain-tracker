import time
import random
import smtplib # For sending emails
from email.mime.text import MIMEText # For constructing email messages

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

SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP = 1000 # Increased slightly due to smart variations
MAX_SMART_KEYWORD_VARIATIONS = 10 # Max number of "smart" variations to generate from one base keyword

def generate_smart_keyword_variations(base_keyword):
    """Generates simple variations of a base keyword."""
    variations = {base_keyword} # Use a set to avoid duplicates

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

    # 3. Common prepends (optional, can increase variations significantly)
    # prepends = ['my', 'get', 'go', 'the']
    # for item in prepends:
    #     if len(variations) >= MAX_SMART_KEYWORD_VARIATIONS: break
    #     variations.add(item + base_keyword)

    return list(variations)[:MAX_SMART_KEYWORD_VARIATIONS]


def check_domain(prefixes_str, base_keyword, suffixes_str, extensions_str,
                 max_available_to_find=0, registrar_choice=None, config=None, stop_event=None):
    """
    Generates domain variations based on prefixes, an original base keyword (and its smart variations),
    multiple suffixes, and extensions.
    Checks their availability and yields tuples: (variation, available, status_msg).
    """
    if not base_keyword.strip():
        # Ensure counters are initialized if returning early, though they won't be used for summary
        # variations_checked_count = 0
        # available_found_count = 0
        return

    original_user_keyword = base_keyword.strip() # The keyword as entered by user

    keywords_to_process = generate_smart_keyword_variations(original_user_keyword)

    parsed_prefixes = [p.strip() for p in prefixes_str.split(',') if p.strip()]
    if not parsed_prefixes: parsed_prefixes = [""]

    parsed_suffixes = [s.strip() for s in suffixes_str.split(',') if s.strip()]
    if not parsed_suffixes: parsed_suffixes = [""]

    parsed_extensions = [ext.strip() for ext in extensions_str.split(',') if ext.strip()]
    if not parsed_extensions: parsed_extensions = ["com", "net", "org"]

    available_found_count = 0
    variations_checked_count = 0 # This counter is now for the entire group of keywords

    for current_base_keyword_variant in keywords_to_process:
        if stop_event and stop_event.is_set():
            yield ("stopped", None, "Domain checking was stopped by the user.")
            return

        # Optional: Log or indicate that we are now checking variants of a new base keyword
        # yield ("info", None, f"Processing base keyword variant: {current_base_keyword_variant}")

        for prefix_part in parsed_prefixes:
            if stop_event and stop_event.is_set():
                yield ("stopped", None, "Domain checking was stopped by the user.")
                return
            for suffix_part in parsed_suffixes:
                if stop_event and stop_event.is_set():
                    yield ("stopped", None, "Domain checking was stopped by the user.")
                    return

                current_name_parts = []
                if prefix_part: current_name_parts.append(prefix_part)
                current_name_parts.append(current_base_keyword_variant) # Use the variant
                if suffix_part: current_name_parts.append(suffix_part)
                name_core = "".join(current_name_parts)

                for ext_part in parsed_extensions:
                    if stop_event and stop_event.is_set():
                        yield ("stopped", None, "Domain checking was stopped by the user.")
                        return

                    if variations_checked_count >= SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP:
                        yield ("system_limit", original_user_keyword, f"Checked {variations_checked_count} variations for the keyword group starting with '{original_user_keyword}'. System limit reached.")
                        # Yield summary before returning due to system limit
                        yield ("keyword_group_summary", original_user_keyword, {"total_checked": variations_checked_count, "available_found": available_found_count})
                        return

                    domain_to_check = f"{name_core}.{ext_part}"
                    if ext_part.startswith(".") and name_core.endswith(ext_part.lstrip(".")):
                        pass
                    elif ext_part.startswith("."):
                         domain_to_check = f"{name_core}{ext_part}"

                    variations_checked_count += 1
                    is_avail, status_msg = is_domain_available(domain_to_check)

                    if is_avail:
                        available_found_count += 1
                        yield (domain_to_check, True, status_msg)
                        if max_available_to_find > 0 and available_found_count >= max_available_to_find:
                            # This limit applies to the entire group of keywords derived from original_user_keyword
                            # Yield summary before returning due to max_available_to_find limit
                            yield ("keyword_group_summary", original_user_keyword, {"total_checked": variations_checked_count, "available_found": available_found_count})
                            return
                    else:
                        yield (domain_to_check, False, status_msg)

    # If the loops complete without being stopped or hitting limits early for this keyword group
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
