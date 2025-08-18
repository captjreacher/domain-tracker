import unittest
import threading
from backend_logic import check_domain, SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP
import registrars.mock_registrar as mock_registrar
import registrars.namecheap as namecheap_registrar
import registrars.godaddy as godaddy_registrar

# Helper to count items in a generator
def count_gen_items(gen):
    return sum(1 for _ in gen)

class TestBackendLogic(unittest.TestCase):

    def test_basic_generation(self):
        """Test basic domain generation with simple inputs."""
        prefixes = "pre"
        base = "example"
        suffixes = "suf"
        extensions = "com,net"
        expected_domains = ["preexamplesuf.com", "preexamplesuf.net"]
        generated_domains = []
        mock_config = {'user_preferences': {'demo_account': False}, 'registrars': []}
        original_check = mock_registrar.check
        mock_registrar.check = lambda domain, config, **kwargs: (True, "Available (Mock)", 10.0)

        for item in check_domain(prefixes, base, suffixes, extensions, config=mock_config):
            if item[0] != "keyword_group_summary":
                domain = item[0]
                generated_domains.append(domain)

        mock_registrar.check = original_check
        self.assertListEqual(sorted(generated_domains), sorted(expected_domains))
        self.assertTrue(any("check_domain: registrar_choice" in message for message in log.output))

    def test_empty_inputs(self):
        """Test behavior with empty strings for prefixes, suffixes, and default extensions."""
        base = "test"
        extensions = "org"
        expected_domains = ["test.org"]
        mock_config = {'user_preferences': {'demo_account': False}, 'registrars': []}
        original_check = mock_registrar.check
        mock_registrar.check = lambda domain, config, **kwargs: (True, "Available (Mock)", 10.0)

        generated_domains = [item[0] for item in check_domain("", base, "", extensions, config=mock_config) if item[0] != "keyword_group_summary"]
        self.assertListEqual(sorted(generated_domains), sorted(expected_domains))

        expected_domains_default_ext = ["test.com", "test.net", "test.org"]
        generated_domains_default_ext = [item[0] for item in check_domain("", base, "", "", config=mock_config) if item[0] != "keyword_group_summary"]
        self.assertListEqual(sorted(generated_domains_default_ext), sorted(expected_domains_default_ext))

        mock_registrar.check = original_check

    def test_max_available_to_find_limit(self):
        """Test that check_domain stops after finding max_available_to_find domains."""
        original_check = mock_registrar.check
        mock_registrar.check = lambda domain, config, **kwargs: (True, "Available (Mock)", 10.0)

        prefixes = ""
        base = "limittest"
        suffixes = ""
        extensions = "com,net,org,dev,io,ai,co,uk"
        max_to_find = 3
        mock_config = {'user_preferences': {'demo_account': False}, 'registrars': []}

        results = list(check_domain(prefixes, base, suffixes, extensions, max_available_to_find=max_to_find, config=mock_config))

        available_domains_found = [item for item in results if item[0] != "keyword_group_summary" and item[1]]
        self.assertEqual(len(available_domains_found), max_to_find)

        mock_registrar.check = original_check

    def test_system_max_variations_limit(self):
        """Test that check_domain stops after SYSTEM_MAX_VARIATIONS_PER_KEYWORD."""
        prefixes = ",".join([f"p{i}" for i in range(20)])
        base = "syslimit"
        suffixes = ",".join([f"s{i}" for i in range(10)])
        extensions = "com,net,org,io,ai,dev"
        mock_config = {'user_preferences': {'demo_account': False}, 'registrars': []}

        original_check = mock_registrar.check
        mock_registrar.check = lambda domain, config, **kwargs: (False, "Taken (Mock)", 10.0)

        results = list(check_domain(prefixes, base, suffixes, extensions, config=mock_config))

        limit_message_received = any(item[0] == "system_limit" for item in results)
        self.assertTrue(limit_message_received, "System limit message was not received.")

        mock_registrar.check = original_check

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
        mock_config = {'user_preferences': {'demo_account': False},
                       'registrars': [{
                           'name': 'Namecheap API',
                           'api_key': 'dummy',
                           'api_user': 'dummy',
                           'client_ip': 'dummy',
                           'use_sandbox': True,
                           'affiliate_id': affiliate_id,
                           'search_url_template': "https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}",
                           'purchase_url_template': "https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}&action=addtocart"
                       }]}

        original_check = namecheap_registrar.check
        namecheap_registrar.check = lambda domain, config, **kwargs: (True, "Available", 10.0)

        results = list(check_domain("", base, "", "com", registrar_choice="Namecheap API", config=mock_config))

        namecheap_registrar.check = original_check

        domain_result = next((item for item in results if item[0] == "affiliate.com"), None)
        self.assertIsNotNone(domain_result, "Domain result not found in generator output.")

        domain, available, status, registrar_name = domain_result
        self.assertTrue(available)
        buy_url = namecheap_registrar.purchase_url(domain, mock_config['registrars'][0])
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

        original_check = godaddy_registrar.check
        godaddy_registrar.check = lambda domain, config, **kwargs: (True, "Available", 10.0)

        results = list(check_domain("", base, "", "com", registrar_choice="GoDaddy", config=mock_config))

        godaddy_registrar.check = original_check

        domain_result = next((item for item in results if item[0] == "godaddy.com"), None)
        self.assertIsNotNone(domain_result)
        domain, available, status, registrar_name = domain_result
        self.assertTrue(available)
        buy_url = godaddy_registrar.purchase_url(domain, mock_config['registrars'][0])
        self.assertIn("godaddy.com", buy_url)

if __name__ == '__main__':
    unittest.main()
