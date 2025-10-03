import unittest
import threading
from unittest.mock import patch
import backend_logic

from backend_logic import (
    check_domain,
    SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP,
    _expand_prefixes,
    _expand_suffixes,
    _build_domain,
    _check_availability,
)
from registrars import mock_registrar, namecheap as namecheap_registrar, godaddy as godaddy_registrar

# Helper to count items in a generator
def count_gen_items(gen):
    return sum(1 for _ in gen)

class TestBackendLogic(unittest.TestCase):

    def test_expand_prefixes_and_suffixes(self):
        prefixes = _expand_prefixes("pre*,x")
        self.assertIn("prein", prefixes)
        self.assertIn("prea", prefixes)
        self.assertIn("x", prefixes)
        self.assertNotIn("pre*", prefixes)

        suffixes = _expand_suffixes("suf*,y")
        self.assertIn("sufly", suffixes)
        self.assertIn("sufa", suffixes)
        self.assertIn("y", suffixes)
        self.assertNotIn("suf*", suffixes)

    def test_build_domain(self):
        domain = _build_domain("pre", "core", "suf", "com", "-", "-")
        self.assertEqual(domain, "pre-core-suf.com")
        domain2 = _build_domain("", "core", "", "com", "-", "-")
        self.assertEqual(domain2, "core.com")

    def test_check_availability_helper(self):
        with patch(
            "backend_logic.simple_mock_domain_check",
            return_value=(True, "Available (Mock)", 10.0),
        ):
            result = _check_availability(
                "test.com", "Default Mock", False, False, 0, 100, {}, False, "", "", "", True, ""
            )
        self.assertIsNotNone(result)
        domain, available, status, search_url, buy_url = result
        self.assertTrue(available)
        self.assertIn("test.com", domain)

    def test_basic_generation(self):
        """Test basic domain generation with simple inputs."""
        prefixes = "pre"
        base = "example"
        suffixes = "suf"
        extensions = "com,net"
        expected_domains = ["preexamplesuf.com", "preexamplesuf.net"]
        mock_config = {"user_preferences": {"demo_account": False}}
        with patch("backend_logic.simple_mock_domain_check", return_value=(True, "Available (Mock)", 10.0)):
            results = list(check_domain(prefixes, base, suffixes, extensions, config=mock_config))
            generated_domains = [item[0] for item in results if item[0] not in ("keyword_group_summary", "system_limit", "stopped")]
        self.assertListEqual(sorted(generated_domains), sorted(expected_domains))

    def test_empty_inputs(self):
        """Test behavior with empty strings for prefixes, suffixes, and default extensions."""
        base = "test"
        extensions = "org"
        expected_domains = ["test.org"]
        mock_config = {'user_preferences': {'demo_account': False}}
        with patch('backend_logic.simple_mock_domain_check', return_value=(True, "Available (Mock)", 10.0)):
            results = list(check_domain("", base, "", extensions, config=mock_config))
            generated_domains = [item[0] for item in results if item[0] not in ("keyword_group_summary", "system_limit", "stopped")]
            self.assertListEqual(sorted(generated_domains), sorted(expected_domains))

            expected_domains_default_ext = ["test.com", "test.net", "test.org"]
            results_default = list(check_domain("", base, "", "", config=mock_config))
            generated_domains_default_ext = [item[0] for item in results_default if item[0] not in ("keyword_group_summary", "system_limit", "stopped")]
            self.assertListEqual(sorted(generated_domains_default_ext), sorted(expected_domains_default_ext))

    def test_max_available_to_find_limit(self):
        """Test that check_domain stops after finding max_available_to_find domains."""
        prefixes = ""
        base = "limittest"
        suffixes = ""
        extensions = "com,net,org,dev,io,ai,co,uk"
        max_to_find = 3
        mock_config = {'user_preferences': {'demo_account': False}, 'registrars': []}

        with patch('backend_logic.simple_mock_domain_check', return_value=(True, "Available (Mock)", 10.0)):
            results = list(check_domain(prefixes, base, suffixes, extensions, max_available_to_find=max_to_find, config=mock_config))

        available_domains_found = [item for item in results if item[0] not in ("keyword_group_summary", "system_limit", "stopped") and item[1] is True]
        self.assertEqual(len(available_domains_found), max_to_find)

    def test_system_max_variations_limit(self):
        """Test that check_domain stops after SYSTEM_MAX_VARIATIONS_PER_KEYWORD."""
        prefixes = ",".join([f"p{i}" for i in range(20)])
        base = "syslimit"
        suffixes = ",".join([f"s{i}" for i in range(10)])
        extensions = "com,net,org,io,ai,dev"
        mock_config = {'user_preferences': {'demo_account': False}, 'registrars': []}

        with patch('backend_logic.simple_mock_domain_check', return_value=(False, "Taken (Mock)", 10.0)):
            results = list(check_domain(prefixes, base, suffixes, extensions, config=mock_config))

        limit_message_received = any(item[0] == "system_limit" for item in results)
        self.assertTrue(limit_message_received, "System limit message was not received.")

    def test_stop_event(self):
        """Test that check_domain stops when the stop_event is set."""
        prefixes = "a,b,c,d,e,f,g,h,i,j"
        base = "stopeventtest"
        suffixes = "x,y,z"
        extensions = "com,net,org"
        stop_event = threading.Event()
        stop_event.set()
        mock_config = {'user_preferences': {'demo_account': False}, 'registrars': []}

        results = list(check_domain(prefixes, base, suffixes, extensions, stop_event=stop_event, config=mock_config))

        stopped_message_received = any(item[0] == "stopped" for item in results)
        self.assertTrue(stopped_message_received, "Stop event was not honored or yielded wrong message.")

    def test_affiliate_url_generation(self):
        """Test that affiliate URLs are generated correctly."""
        base = "affiliate"
        affiliate_id = "test-affiliate"
        mock_config = {
            'user_preferences': {
                'demo_account': False,
                'namecheap_api_username': 'dummy',
                'namecheap_api_key': 'dummy',
                'namecheap_client_ip': 'dummy',
                'namecheap_use_sandbox': True,
                'namecheap_affiliate_id': affiliate_id
            },
            'registrars': [{
                'name': 'Namecheap API',
                'search_url_template': "https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}",
                'purchase_url_template': "https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}&action=addtocart"
            }]
        }

        with patch("backend_logic.is_domain_available", return_value=(True, "Available", 10.0)):
            results = list(check_domain(
                "", base, "", "com",
                registrar_choice="Namecheap API",
                config=mock_config
            ))
        domain_result = next((item for item in results if item[0] == "affiliate.com"), None)
        self.assertIsNotNone(domain_result, "Domain result not found in generator output.")

        domain, available, status, search_url, buy_url = domain_result
        self.assertTrue(available)
        self.assertIn(affiliate_id, buy_url)
        self.assertIn("affiliate.com", buy_url)
        self.assertIn("action=addtocart", buy_url)

    def test_godaddy_purchase_url_generation(self):
        base = "godaddy"
        mock_config = {'user_preferences': {'demo_account': False},
                       'registrars': [{
                           'name': 'GoDaddy',
                           'search_url_template': 'https://www.godaddy.com/domainsearch/find?domainToCheck={domain}',
                           'purchase_url_template': 'https://www.godaddy.com/domainsearch/buy?domainToCheck={domain}'
                       }]}

        with patch("backend_logic.simple_mock_domain_check", return_value=(True, "Available (Mock)", 10.0)):
            results = list(check_domain("", base, "", "com", registrar_choice="GoDaddy", config=mock_config))

        domain_result = next((item for item in results if item[0] == "godaddy.com"), None)
        self.assertIsNotNone(domain_result)
        domain, available, status, search_url, buy_url = domain_result
        self.assertTrue(available)
        self.assertEqual(search_url, "https://www.godaddy.com/domainsearch/find?domainToCheck=godaddy.com")
        self.assertEqual(buy_url, "https://www.godaddy.com/domainsearch/buy?domainToCheck=godaddy.com")

    def test_check_domain_logs_debug(self):
        mock_config = {'user_preferences': {'demo_account': False}, 'registrars': []}
        with patch(
            'backend_logic.simple_mock_domain_check',
            return_value=(False, 'Taken (Mock)', 10.0),
        ):
            with self.assertLogs('backend_logic', level='DEBUG') as cm:
                gen = check_domain("", "logtest", "", "com", config=mock_config)
                # Consume the generator
                list(gen)
        self.assertTrue(any('registrar_choice' in msg for msg in cm.output))

    def test_price_filter_and_number_exclusion(self):
        mock_config = {"user_preferences": {"demo_account": False}}

        # Price filtering: mocked price 200 > max_price 50 -> no domain results
        with patch(
            "backend_logic.simple_mock_domain_check",
            return_value=(True, "Available (Mock)", 200.0),
        ):
            results = list(check_domain("", "price", "", "com", max_price=50, config=mock_config))
        # Only the summary should be returned
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0][0], "keyword_group_summary")

        # Exclude numbers: domain contains '1' and should be skipped
        with patch(
            "backend_logic.simple_mock_domain_check",
            return_value=(True, "Available (Mock)", 10.0),
        ):
            results = list(check_domain("", "no1", "", "com", exclude_numbers=True, config=mock_config))
        # Only the summary should be returned
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0][0], "keyword_group_summary")

if __name__ == '__main__':
    unittest.main()
