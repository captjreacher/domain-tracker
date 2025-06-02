# config_utils.py
import json
import os

CONFIG_FILE_PATH = "config.json"

DEFAULT_CONFIG = {
  "registrars": [
    {"name": "Default Mock", "api_mock_url": "https://api.example.com/check?domain="}
  ],
  "tlds_presets": ["com,net,org"],
  "num_domains_presets": [{"label": "10 (Max)", "value": 10}],
  "faqs": [{"question": "Default Q", "answer": "Default A"}],
  "user_preferences": {
    "default_tlds_preset": "com,net,org",
    "default_num_domains_limit": 10
  }
}

def load_config():
    """Loads configuration from CONFIG_FILE_PATH.
    Returns default config if file not found or if JSON is invalid.
    """
    if not os.path.exists(CONFIG_FILE_PATH):
        print(f"Config file not found at {CONFIG_FILE_PATH}. Creating with defaults.")
        save_config(DEFAULT_CONFIG) # Create with defaults if not exists
        return DEFAULT_CONFIG
    try:
        with open(CONFIG_FILE_PATH, 'r') as f:
            config_data = json.load(f)
            # Basic validation: check if top-level keys exist and merge if necessary
            # This ensures that if new keys are added to DEFAULT_CONFIG, existing user configs
            # are updated gracefully.
            updated = False
            for key in DEFAULT_CONFIG.keys():
                if key not in config_data:
                    print(f"Warning: Key '{key}' missing in config.json. Using default for this key.")
                    config_data[key] = DEFAULT_CONFIG[key]
                    updated = True
            # Optional: If you want to remove keys from config_data that are not in DEFAULT_CONFIG:
            # extra_keys = [key for key in config_data if key not in DEFAULT_CONFIG]
            # for key in extra_keys:
            #     print(f"Warning: Unknown key '{key}' in config.json. It will be ignored (or removed if save is called).")
            #     # del config_data[key] # Optionally remove
            if updated:
                 # If any default keys were missing and added, you might want to re-save the config.
                 # However, be cautious if you also remove extra_keys, as this could be destructive.
                 # For now, we'll just use the merged config in memory.
                 # A more robust solution might involve a config migration strategy.
                 pass # Not saving automatically here to avoid unexpected writes for now.
            return config_data
    except json.JSONDecodeError:
        print(f"Error decoding JSON from {CONFIG_FILE_PATH}. Using default config.")
        return DEFAULT_CONFIG # Fallback to default if JSON is corrupt
    except Exception as e:
        print(f"An unexpected error occurred loading config: {e}. Using default config.")
        return DEFAULT_CONFIG


def save_config(data):
    """Saves the given data to CONFIG_FILE_PATH as JSON."""
    try:
        with open(CONFIG_FILE_PATH, 'w') as f:
            json.dump(data, f, indent=2)
        print(f"Configuration saved to {CONFIG_FILE_PATH}") # For debugging
    except Exception as e:
        print(f"Error saving configuration to {CONFIG_FILE_PATH}: {e}")

if __name__ == '__main__':
    # Test functions
    print("Testing config_utils...")
    config = load_config()
    print("\nLoaded config:")
    print(json.dumps(config, indent=2))

    # Example of modifying and saving (optional test)
    # print("\nAttempting to modify and save 'default_num_domains_limit'...")
    # config["user_preferences"]["default_num_domains_limit"] = 25
    # save_config(config)
    # print("\nRe-loading to verify save...")
    # config = load_config()
    # print(json.dumps(config, indent=2))
    # if config["user_preferences"]["default_num_domains_limit"] == 25:
    #    print("Modification verified.")
    # else:
    #    print("Modification NOT verified.")
    # # Revert change for consistency if other tests depend on original config.json
    # config["user_preferences"]["default_num_domains_limit"] = 10 
    # save_config(config)
    # print("\nReverted 'default_num_domains_limit' to original for next runs.")
