import unittest
import threading
from backend_logic import check_domain, SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP, is_domain_available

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
        # Expected: preexamplesuf.com, preexamplesuf.net
        # example.com, example.net (if prefix/suffix can be empty strings in logic)
        # For this test, let's assume non-empty parts for simplicity of exact match.

        expected_domains = ["preexamplesuf.com", "preexamplesuf.net"]
        generated_domains = []
        mock_config = {'user_preferences': {'demo_account': False}}
        for item in check_domain(prefixes, base, suffixes, extensions, config=mock_config):
            # Only collect actual domain results, not summary
            if item[0] != "keyword_group_summary":
                domain, available, status, search_url, buy_url = item
                generated_domains.append(domain)

        self.assertListEqual(sorted(generated_domains), sorted(expected_domains))

    def test_empty_inputs(self):
        """Test behavior with empty strings for prefixes, suffixes, and default extensions."""
        # Test case 1: Empty prefixes and suffixes
        base = "test"
        extensions = "org"
        expected_domains = ["test.org"]
        mock_config = {'user_preferences': {'demo_account': False}}
        generated_domains = [item[0] for item in check_domain("", base, "", extensions, config=mock_config) if item[0] != "keyword_group_summary"]
        self.assertListEqual(sorted(generated_domains), sorted(expected_domains))

        # Test case 2: Empty extensions (should use defaults: com, net, org)
        expected_domains_default_ext = ["test.com", "test.net", "test.org"]
        generated_domains_default_ext = [item[0] for item in check_domain("", base, "", "", config=mock_config) if item[0] != "keyword_group_summary"]
        self.assertListEqual(sorted(generated_domains_default_ext), sorted(expected_domains_default_ext))

        # Test case 3: All empty (except base)
        generated_domains_all_empty_but_base = [item[0] for item in check_domain("", base, "", "", config=mock_config) if item[0] != "keyword_group_summary"]
        self.assertListEqual(sorted(generated_domains_all_empty_but_base), sorted(expected_domains_default_ext))


    def test_max_available_to_find_limit(self):
        """Test that check_domain stops after finding max_available_to_find domains."""
        original_is_domain_available = is_domain_available # Save original

        # Mock is_domain_available to always return True (available)
        def mock_is_domain_available_true(domain_name, nc_api_key, nc_api_user, nc_client_ip, nc_use_sandbox, include_expired=False):
            return (True, "Available")

        backend_logic = __import__('backend_logic') # Import module to allow patching
        backend_logic.is_domain_available = mock_is_domain_available_true
        backend_logic.simple_mock_domain_check = lambda domain_name: (True, "Available")

        prefixes = ""
        base = "limittest"
        suffixes = ""
        extensions = "com,net,org,dev,io,ai,co,uk" # Ensure enough potential domains
        max_to_find = 3

        domain_results = [] # Store only domain tuples
        all_yielded_items = [] # Store all items for debugging or other checks if needed
        available_count = 0
        mock_config = {'user_preferences': {'demo_account': False}}
        for item in check_domain(prefixes, base, suffixes, extensions, max_available_to_find=max_to_find, config=mock_config):
            all_yielded_items.append(item)
            if item[0] != "keyword_group_summary" and item[0] != "system_limit" and item[0] != "stopped":
                # Assuming domain results are (domain_name, available_bool, status_msg)
                domain, available, status, search_url, buy_url = item
                domain_results.append(item)
                if available:
                    available_count +=1
            elif item[0] == "keyword_group_summary":
                # This is expected after max_to_find is reached or at the end.
                pass


        self.assertEqual(available_count, max_to_find,
                         f"Should have found {max_to_find} available domains, but found {available_count}")

        # Check that we have exactly max_to_find domain results if all were available
        self.assertEqual(len(domain_results), max_to_find,
                        f"Should have collected {max_to_find} domain results, but got {len(domain_results)}")

        # Restore original function
        backend_logic.is_domain_available = original_is_domain_available


    def test_system_max_variations_limit(self):
        """Test that check_domain stops after SYSTEM_MAX_VARIATIONS_PER_KEYWORD."""
        # This test relies on the default SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP value (1000).
        # We need inputs that generate more than this.
        # 20 prefixes * 10 suffixes * 6 extensions = 1200 variations
        prefixes = ",".join([f"p{i}" for i in range(20)]) # Increased from 10 to 20
        base = "syslimit"
        suffixes = ",".join([f"s{i}" for i in range(10)])
        extensions = "com,net,org,io,ai,dev" # 6 extensions

        # This will generate 20*10*6 = 1200 variations.
        # It should stop at SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP (1000) and yield the system_limit message.

        results = []
        limit_message_received = False
        mock_config = {'user_preferences': {'demo_account': False}}
        for item in check_domain(prefixes, base, suffixes, extensions, config=mock_config):
            results.append(item)
            if item[0] == "system_limit":
                limit_message_received = True
                self.assertEqual(item[1], base) # Check base_keyword in message
                self.assertTrue(str(SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP) in item[2]) # Check count in message
                break # Stop checking once limit message is received

        self.assertTrue(limit_message_received, "System limit message was not received.")
        # The number of results before the system_limit message should be SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP
        # The results list includes the system_limit message itself.
        self.assertEqual(len(results) -1 , SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP,
                         f"Should have checked {SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP} domains before system limit.")


    def test_stop_event(self):
        """Test that check_domain stops when the stop_event is set."""
        prefixes = "a,b,c,d,e,f,g,h,i,j" # Many prefixes to ensure it would take time
        base = "stopeventtest"
        suffixes = "x,y,z"
        extensions = "com,net,org"

        stop_event = threading.Event()

        # Set the event immediately
        stop_event.set()

        results = []
        stopped_message_received = False
        mock_config = {'user_preferences': {'demo_account': False}}
        for item in check_domain(prefixes, base, suffixes, extensions, stop_event=stop_event, config=mock_config):
            results.append(item)
            if item[0] == "stopped":
                stopped_message_received = True
                self.assertEqual(item[2], "Domain checking was stopped by the user.")
                break

        self.assertTrue(stopped_message_received, "Stop event was not honored or yielded wrong message.")
        # We expect it to stop very quickly, likely after the first check or even before.
        self.assertTrue(len(results) <= 2, f"Should stop quickly, but got {len(results)} results.")

    def test_affiliate_url_generation(self):
        """Test that affiliate URLs are generated correctly."""
        prefixes = ""
        base = "affiliate"
        suffixes = ""
        extensions = "com"
        affiliate_id = "test-affiliate"

        # Mock is_domain_available to always return True (available)
        original_is_domain_available = is_domain_available
        def mock_is_domain_available_true(domain_name, nc_api_key, nc_api_user, nc_client_ip, nc_use_sandbox, include_expired=False):
            return (True, "Available")

        backend_logic = __import__('backend_logic')
        backend_logic.is_domain_available = mock_is_domain_available_true
        backend_logic.simple_mock_domain_check = lambda domain_name: (True, "Available")

        mock_config = {'user_preferences': {'demo_account': False}}
        results = list(check_domain(
            prefixes, base, suffixes, extensions,
            registrar_choice="Namecheap API",
            nc_api_key="dummy", nc_api_user="dummy", nc_client_ip="dummy",
            nc_affiliate_id=affiliate_id,
            config=mock_config
        ))

        # Restore original function
        backend_logic.is_domain_available = original_is_domain_available

        # Find the domain result
        domain_result = None
        for item in results:
            if item[0] == "affiliate.com":
                domain_result = item
                break

        self.assertIsNotNone(domain_result, "Domain result not found in generator output.")

        domain, available, status, search_url, buy_url = domain_result

        self.assertTrue(available)
        self.assertIn(affiliate_id, search_url)
        self.assertIn("affiliate.com", search_url)
        self.assertIn(affiliate_id, buy_url)
        self.assertIn("affiliate.com", buy_url)
        self.assertIn("action=addtocart", buy_url)

    def test_include_expired_domains(self):
        """Test that expired domains are included when the flag is set."""
        original_is_domain_available = is_domain_available

        def mock_is_domain_available_expired(domain_name, nc_api_key, nc_api_user, nc_client_ip, nc_use_sandbox, include_expired=False):
            if domain_name == "expired.com":
                return (True, "Expired (Live Check)") if include_expired else (False, "Taken (Live Check)")
            return (False, "Taken (Live Check)")

        backend_logic = __import__('backend_logic')
        backend_logic.is_domain_available = mock_is_domain_available_expired

        mock_config = {'user_preferences': {'demo_account': False}}

        # Case 1: include_expired=True
        results_with_expired = list(check_domain(
            "", "expired", "", "com",
            registrar_choice="Namecheap API",
            nc_api_key="dummy", nc_api_user="dummy", nc_client_ip="dummy",
            include_expired=True,
            config=mock_config
        ))

        expired_domain_found = any(item[0] == "expired.com" and item[1] for item in results_with_expired)
        self.assertTrue(expired_domain_found, "Expired domain was not found when include_expired=True")

        # Case 2: include_expired=False
        results_without_expired = list(check_domain(
            "", "expired", "", "com",
            registrar_choice="Namecheap API",
            nc_api_key="dummy", nc_api_user="dummy", nc_client_ip="dummy",
            include_expired=False,
            config=mock_config
        ))

        expired_domain_found = any(item[0] == "expired.com" and item[1] for item in results_without_expired)
        self.assertFalse(expired_domain_found, "Expired domain was found when include_expired=False")

        # Restore original function
        backend_logic.is_domain_available = original_is_domain_available

if __name__ == '__main__':
    unittest.main()
