import unittest
import json
import os
from pathlib import Path
import shutil  # For rmtree

from config_utils import load_config, save_config, DEFAULT_CONFIG

class TestConfigUtils(unittest.TestCase):

    def setUp(self):
        """Set up a temporary test directory and config file path for tests."""
        self.test_dir = Path("temp_test_config_dir_for_unittest")
        self.test_dir.mkdir(exist_ok=True)
        self.test_config_path = self.test_dir / "test_config.json"

    def tearDown(self):
        """Clean up the temporary test directory."""
        shutil.rmtree(self.test_dir)

    def test_load_config_file_not_found(self):
        """Test load_config when the config file does not exist."""
        # Ensure file does not exist at the test path
        if self.test_config_path.exists():
            self.test_config_path.unlink()

        config, message = load_config(path=self.test_config_path)
        self.assertEqual(config, DEFAULT_CONFIG)
        self.assertIsNotNone(message)
        self.assertIn("Warning: Config file not found", message)
        # Check if a default config file was created
        self.assertTrue(self.test_config_path.exists())

    def test_load_config_valid_file(self):
        """Test load_config with a valid config file."""
        # Ensure all default user_preference keys are present for the message to be None
        valid_user_preferences = DEFAULT_CONFIG["user_preferences"].copy()
        valid_user_preferences.update({
            "default_tlds_preset": "io,ai",
            "default_num_domains_limit": 5
            # You can override other specific namecheap settings here if needed for the test,
            # otherwise, they will take values from DEFAULT_CONFIG["user_preferences"]
        })

        test_data = {
            "user_preferences": valid_user_preferences,
            "registrars": DEFAULT_CONFIG["registrars"],
            "tlds_presets": ["io,ai", "com,net"],
            "num_domains_presets": [{"label": "Top 5", "value": 5}],
            "faqs": DEFAULT_CONFIG["faqs"],
            "license_key": "",
            "user_role": "admin",
        }
        with open(self.test_config_path, 'w') as f:
            json.dump(test_data, f, indent=2)

        config, message = load_config(path=self.test_config_path)
        self.assertEqual(config["user_preferences"]["default_tlds_preset"], "io,ai")
        self.assertEqual(config["user_preferences"]["default_num_domains_limit"], 5)
        # With all user_preference keys present (either default or overridden), message should be None
        self.assertIsNone(message)

    def test_load_config_invalid_json(self):
        """Test load_config with a malformed JSON file."""
        with open(self.test_config_path, 'w') as f:
            f.write("{'invalid_json': ")  # Malformed JSON

        with self.assertLogs('config_utils', level='ERROR') as cm:
            config, message = load_config(path=self.test_config_path)
        self.assertEqual(config, DEFAULT_CONFIG)
        self.assertIsNotNone(message)
        self.assertIn("Error: Could not decode JSON", message)
        self.assertTrue(any("Could not decode JSON" in log for log in cm.output))

    def test_load_config_missing_keys(self):
        """Test load_config with a file missing some top-level keys."""
        partial_data = {
            "user_preferences": {"default_tlds_preset": "dev,app", "default_num_domains_limit": 7}
            # "registrars", "tlds_presets", "num_domains_presets", "faqs", "license_key" are missing
        }
        with open(self.test_config_path, 'w') as f:
            json.dump(partial_data, f, indent=2)

        config, message = load_config(path=self.test_config_path)

        # Check that existing data is preserved
        self.assertEqual(config['user_preferences']['default_tlds_preset'], "dev,app")
        self.assertEqual(config['user_preferences']['default_num_domains_limit'], 7)

        # Check that missing keys are filled with defaults
        self.assertEqual(config['registrars'], DEFAULT_CONFIG['registrars'])
        self.assertEqual(config['tlds_presets'], DEFAULT_CONFIG['tlds_presets'])
        self.assertEqual(config['num_domains_presets'], DEFAULT_CONFIG['num_domains_presets'])
        self.assertEqual(config['faqs'], DEFAULT_CONFIG['faqs'])

        self.assertIsNotNone(message)
        self.assertIn("Warning: Key 'registrars' missing", message)
        self.assertIn("Warning: Key 'tlds_presets' missing", message)
        self.assertIn("Warning: Key 'license_key' missing", message)
        self.assertIn("Warning: Key 'user_role' missing", message)
        self.assertIn("Config updated with default values", message)


    def test_save_config(self):
        """Test save_config to ensure it writes data correctly."""
        test_data = {"setting1": "value1", "numbers": [1, 2, 3]}
        save_config(test_data, path=self.test_config_path)

        self.assertTrue(self.test_config_path.exists())
        with open(self.test_config_path, 'r') as f:
            loaded_data = json.load(f)
        self.assertEqual(loaded_data, test_data)

    def test_load_config_after_save_default(self):
        """Test loading a config file that was just created with defaults by load_config itself."""
        if self.test_config_path.exists():
            self.test_config_path.unlink()

        # First load creates the default file
        _, initial_message = load_config(path=self.test_config_path)
        self.assertIn("Warning: Config file not found", initial_message)
        self.assertTrue(self.test_config_path.exists())

        # Second load should read the just-created default file without issues
        config, message = load_config(path=self.test_config_path)
        self.assertEqual(config, DEFAULT_CONFIG)
        self.assertIsNone(message, "Loading a freshly saved default config should not produce warnings.")

    def test_env_overrides(self):
        """Environment variables should override Namecheap credentials."""
        os.environ["NAMECHEAP_API_KEY"] = "env-key"
        config, _ = load_config(path=self.test_config_path)
        namecheap = next(r for r in config["registrars"] if r["name"] == "Namecheap API")
        self.assertEqual(namecheap["api_key"], "env-key")
        del os.environ["NAMECHEAP_API_KEY"]


if __name__ == '__main__':
    unittest.main()
