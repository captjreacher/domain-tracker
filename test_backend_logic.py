import unittest
import threading
from backend_logic import check_domain, SYSTEM_MAX_VARIATIONS_PER_KEYWORD, is_domain_available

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
        for domain, available, status in check_domain(prefixes, base, suffixes, extensions):
            generated_domains.append(domain)

        self.assertListEqual(sorted(generated_domains), sorted(expected_domains))

    def test_empty_inputs(self):
        """Test behavior with empty strings for prefixes, suffixes, and default extensions."""
        # Test case 1: Empty prefixes and suffixes
        base = "test"
        extensions = "org"
        expected_domains = ["test.org"]
        generated_domains = [res[0] for res in check_domain("", base, "", extensions)]
        self.assertListEqual(sorted(generated_domains), sorted(expected_domains))

        # Test case 2: Empty extensions (should use defaults: com, net, org)
        expected_domains_default_ext = ["test.com", "test.net", "test.org"]
        generated_domains_default_ext = [res[0] for res in check_domain("", base, "", "")]
        self.assertListEqual(sorted(generated_domains_default_ext), sorted(expected_domains_default_ext))

        # Test case 3: All empty (except base)
        generated_domains_all_empty_but_base = [res[0] for res in check_domain("", base, "", "")]
        self.assertListEqual(sorted(generated_domains_all_empty_but_base), sorted(expected_domains_default_ext))


    def test_max_available_to_find_limit(self):
        """Test that check_domain stops after finding max_available_to_find domains."""
        original_is_domain_available = is_domain_available # Save original

        # Mock is_domain_available to always return True (available)
        def mock_is_domain_available_true(domain_name):
            return (True, "Available")

        backend_logic = __import__('backend_logic') # Import module to allow patching
        backend_logic.is_domain_available = mock_is_domain_available_true

        prefixes = ""
        base = "limittest"
        suffixes = ""
        extensions = "com,net,org,dev,io,ai,co,uk" # Ensure enough potential domains
        max_to_find = 3

        results = []
        available_count = 0
        for domain, available, status in check_domain(prefixes, base, suffixes, extensions, max_available_to_find=max_to_find):
            results.append((domain, available, status))
            if available:
                available_count +=1

        self.assertEqual(available_count, max_to_find,
                         f"Should have found {max_to_find} available domains, but found {available_count}")
        self.assertTrue(len(results) >= max_to_find,
                        "Generator should yield at least max_available_to_find results if all are available.")

        # Restore original function
        backend_logic.is_domain_available = original_is_domain_available


    def test_system_max_variations_limit(self):
        """Test that check_domain stops after SYSTEM_MAX_VARIATIONS_PER_KEYWORD."""
        # This test relies on the default SYSTEM_MAX_VARIATIONS_PER_KEYWORD value.
        # We need inputs that generate more than this.
        # Example: 10 prefixes * 10 suffixes * 6 extensions = 600 variations
        prefixes = ",".join([f"p{i}" for i in range(10)])
        base = "syslimit"
        suffixes = ",".join([f"s{i}" for i in range(10)])
        extensions = "com,net,org,io,ai,dev" # 6 extensions

        # If SYSTEM_MAX_VARIATIONS_PER_KEYWORD is 500, this will generate 10*10*6 = 600 variations.
        # It should stop at 500 and yield the system_limit message.

        results = []
        limit_message_received = False
        for item in check_domain(prefixes, base, suffixes, extensions):
            results.append(item)
            if item[0] == "system_limit":
                limit_message_received = True
                self.assertEqual(item[1], base) # Check base_keyword in message
                self.assertTrue(str(SYSTEM_MAX_VARIATIONS_PER_KEYWORD) in item[2]) # Check count in message
                break # Stop checking once limit message is received

        self.assertTrue(limit_message_received, "System limit message was not received.")
        # The number of results before the system_limit message should be SYSTEM_MAX_VARIATIONS_PER_KEYWORD
        # The results list includes the system_limit message itself.
        self.assertEqual(len(results) -1 , SYSTEM_MAX_VARIATIONS_PER_KEYWORD,
                         f"Should have checked {SYSTEM_MAX_VARIATIONS_PER_KEYWORD} domains before system limit.")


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
        for item in check_domain(prefixes, base, suffixes, extensions, stop_event=stop_event):
            results.append(item)
            if item[0] == "stopped":
                stopped_message_received = True
                self.assertEqual(item[2], "Domain checking was stopped by the user.")
                break

        self.assertTrue(stopped_message_received, "Stop event was not honored or yielded wrong message.")
        # We expect it to stop very quickly, likely after the first check or even before.
        self.assertTrue(len(results) <= 2, f"Should stop quickly, but got {len(results)} results.")

if __name__ == '__main__':
    unittest.main()
