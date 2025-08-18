import random
import re
import requests
import xml.etree.ElementTree as ET
from .utils import simple_mock_domain_check


def check(domain_name, config, expired=False, pending_delete=False):
    api_key = config.get('api_key')
    api_user = config.get('api_user')
    client_ip = config.get('client_ip')
    use_sandbox = config.get('use_sandbox', True)
    if all([api_key, api_user, client_ip]):
        return is_domain_available(domain_name, api_key, api_user, client_ip, use_sandbox)
    return simple_mock_domain_check(domain_name, expired=expired, pending_delete=pending_delete)


def is_domain_available(domain_name, nc_api_key, nc_api_user, nc_client_ip, nc_use_sandbox):
    if nc_use_sandbox:
        api_endpoint = "https://api.sandbox.namecheap.com/xml.response"
    else:
        api_endpoint = "https://api.namecheap.com/xml.response"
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
        ns = {'namecheap': 'http://api.namecheap.com/xml.response'}
        errors_element = root.find("namecheap:Errors", ns)
        api_errors = errors_element.findall("namecheap:Error", ns) if errors_element is not None else []
        if api_errors:
            error_messages = []
            for err in api_errors:
                if err.text:
                    error_messages.append(err.text)
            return False, f"Error: API - {', '.join(error_messages)}", 0
        command_response = root.find("namecheap:CommandResponse", ns)
        if command_response is None:
            return False, "Error: Invalid API response (CommandResponse missing).", 0
        domain_check_result = command_response.find(f".//namecheap:DomainCheckResult[@Domain='{domain_name}']", ns)
        if domain_check_result is None:
            return False, f"Error: No DomainCheckResult for '{domain_name}' in API response.", 0
        is_avail_str = domain_check_result.get("Available")
        price = round(random.uniform(5, 100), 2)
        if is_avail_str == "true":
            return True, "Available (Live Check)", price
        elif is_avail_str == "false":
            return False, "Taken (Live Check)", price
        return False, f"Error: Unknown IsAvailable status '{is_avail_str}' for {domain_name}.", 0
    except requests.exceptions.Timeout:
        return False, "Error: Namecheap API request timed out.", 0
    except requests.exceptions.HTTPError as http_err:
        return False, f"Error: HTTP error {http_err.response.status_code} from Namecheap API - {http_err.response.text[:100]}...", 0
    except requests.exceptions.RequestException as e:
        return False, f"Error: Network request to Namecheap failed - {e}", 0
    except ET.ParseError as e:
        malformed_xml_snippet = response.text[:200] if 'response' in locals() and hasattr(response, 'text') else 'N/A'
        return False, f"Error: Failed to parse Namecheap XML response - {e}. Snippet: {malformed_xml_snippet}...", 0
    except Exception as e:
        return False, f"Error: An unexpected error occurred during live check. Please check logs or consult support. Details: {e}", 0


def search_url(domain_name, config):
    affiliate_id = config.get('affiliate_id', '')
    template = config.get(
        "search_url_template",
        "https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}")
    return template.format(domain=domain_name, affiliate_id=affiliate_id)


def purchase_url(domain_name, config):
    affiliate_id = config.get('affiliate_id', '')
    template = config.get(
        "purchase_url_template",
        "https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}&action=addtocart")
    return template.format(domain=domain_name, affiliate_id=affiliate_id)
