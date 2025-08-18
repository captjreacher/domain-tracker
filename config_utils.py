# config_utils.py
import json
import os
import logging

logger = logging.getLogger(__name__)

CONFIG_FILE_PATH = "config.json"
SECRETS_FILE_PATH = "secrets.json"

DEFAULT_CONFIG = {
  "registrars": [
    {
      "name": "Default Mock",
      "search_url_template": "https://api.example.com/search?domain={domain}",
      "purchase_url_template": "https://api.example.com/buy?domain={domain}"
    },
    {
      "name": "Namecheap API",
      "api_key": "",
      "api_user": "",
      "client_ip": "",
      "use_sandbox": True,
      "affiliate_id": "",
      "search_url_template": "https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}",
      "purchase_url_template": "https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}&action=addtocart"
    },
    {
      "name": "GoDaddy",
      "search_url_template": "https://www.godaddy.com/domainsearch/find?domainToCheck={domain}",
      "purchase_url_template": "https://www.godaddy.com/domainsearch/buy?domainToCheck={domain}"
    }
  ],
  "tlds_presets": ["com,net,org"],
  "num_domains_presets": [{"label": "10 (Max)", "value": 10}],
  "faqs": [{"question": "Default Q", "answer": "Default A"}],
  # Placeholder for a persisted license key. An empty string indicates
  # that the application will prompt the user on first run.
  "license_key": "",
  "user_preferences": {
    "default_tlds_preset": "com,net,org",
    "default_num_domains_limit": 10,
    "demo_account": False
  }
}


def apply_external_credentials(config_data):
    """Override credential fields with environment variables or values from SECRETS_FILE_PATH."""
    prefs = config_data.get("user_preferences", {})

    env_map = {
        "namecheap_api_key": os.getenv("NAMECHEAP_API_KEY"),
        "namecheap_api_username": os.getenv("NAMECHEAP_API_USERNAME"),
        "namecheap_client_ip": os.getenv("NAMECHEAP_CLIENT_IP"),
    }

    for key, value in env_map.items():
        if value:
            prefs[key] = value

    missing = [k for k, v in env_map.items() if not v]
    if missing and os.path.exists(SECRETS_FILE_PATH):
        try:
            with open(SECRETS_FILE_PATH, "r") as f:
                secrets = json.load(f)
            for key in missing:
                if key in secrets:
                    prefs[key] = secrets[key]
        except Exception as e:
            print(f"Error loading secrets from {SECRETS_FILE_PATH}: {e}")

    config_data["user_preferences"] = prefs

def load_config():
    """Loads configuration from CONFIG_FILE_PATH.
    Returns a tuple: (config_data, status_message).
    status_message is None if successful, or an error/warning string if issues occurred.
    """
    logger.debug("load_config called. CWD: %s", os.getcwd())
    absolute_config_path = os.path.abspath(CONFIG_FILE_PATH)
    logger.debug("load_config - Effective CONFIG_FILE_PATH: %s", absolute_config_path)
    status_message = None
    try:
        if not os.path.exists(CONFIG_FILE_PATH):
            status_message = f"Warning: Config file not found at {absolute_config_path}. Creating with default settings."
            logger.debug("load_config - %s NOT found. Will create with default settings.", absolute_config_path)
            save_config(DEFAULT_CONFIG) # Create with defaults if not exists
            return DEFAULT_CONFIG, status_message

        logger.debug("load_config - %s exists. Reading...", absolute_config_path)
        try:
            with open(CONFIG_FILE_PATH, 'r') as f_raw:
                raw_content = f_raw.read()
            logger.debug("load_config - Raw content of %s (first 500 chars):\n%s", absolute_config_path, raw_content[:500])
        except Exception as e_read:
            logger.error("load_config - Error reading raw file content: %s", e_read)

        with open(CONFIG_FILE_PATH, 'r') as f:
            config_data = json.load(f)

        # Basic validation and merging with defaults for missing keys
        updated = False
        for key, default_value in DEFAULT_CONFIG.items():
            if key not in config_data:
                config_data[key] = default_value
                updated = True
                warning_msg = f"Warning: Key '{key}' missing in config.json. Using default value."
                logger.warning(warning_msg)
                if status_message is None: status_message = "" # Initialize if this is the first issue
                status_message += warning_msg + " "

        if updated:
            status_message = (status_message if status_message else "") + "Config updated with default values for missing top-level keys. "
            # Not saving automatically here to avoid unexpected writes. User can save via settings.

        # Deep merge for user_preferences
        if "user_preferences" in config_data and isinstance(config_data["user_preferences"], dict) and \
           "user_preferences" in DEFAULT_CONFIG and isinstance(DEFAULT_CONFIG["user_preferences"], dict):

            default_user_prefs = DEFAULT_CONFIG["user_preferences"]
            loaded_user_prefs = config_data["user_preferences"]
            user_prefs_updated = False
            for pref_key, pref_default_value in default_user_prefs.items():
                if pref_key not in loaded_user_prefs:
                    loaded_user_prefs[pref_key] = pref_default_value
                    user_prefs_updated = True
                    warning_msg_pref = f"Warning: User preference key '{pref_key}' missing. Using default."
                    logger.warning(warning_msg_pref)
                    if status_message is None: status_message = ""
                    status_message += warning_msg_pref + " "

            if user_prefs_updated:
                status_message = (status_message if status_message else "") + "User preferences updated with defaults. Consider saving settings."

        # Check for keys in config_data that are not in DEFAULT_CONFIG (optional, for stricter validation)
        # extra_keys = [key for key in config_data if key not in DEFAULT_CONFIG]
        # if extra_keys:
        #     print(f"Warning: Unknown keys found in config.json: {extra_keys}. These will be ignored.")
        #     if status_message is None: status_message = ""
        #     status_message += f"Unknown keys ignored: {', '.join(extra_keys)}. "

        apply_external_credentials(config_data)
        print(f"DEBUG_CONFIG: load_config - Returning user_preferences: {config_data.get('user_preferences', 'USER_PREFS_KEY_MISSING_IN_CONFIG_DATA')}")
        return config_data, status_message

    except FileNotFoundError: # This case is handled by os.path.exists, but as a safeguard
        status_message = f"Error: Config file disappeared before it could be read. Using default settings."
        logger.error(status_message)
        return DEFAULT_CONFIG, status_message
    except json.JSONDecodeError as e:
        status_message = f"Error: Could not decode JSON from {CONFIG_FILE_PATH}. File may be corrupted. Using default settings. Details: {e}"
        logger.error(status_message)
        return DEFAULT_CONFIG, status_message
    except Exception as e:
        status_message = f"An unexpected error occurred while loading config: {e}. Using default settings."
        logger.error(status_message)
        return DEFAULT_CONFIG, status_message


def save_config(data):
    """Saves the given data to CONFIG_FILE_PATH as JSON."""
    logger.debug("save_config called. CWD: %s", os.getcwd())
    absolute_config_path = os.path.abspath(CONFIG_FILE_PATH)
    logger.debug("save_config - Attempting to save to: %s", absolute_config_path)
    logger.debug("save_config - Data for user_preferences: %s", data.get('user_preferences', 'USER_PREFS_KEY_MISSING_IN_DATA_TO_SAVE'))
    try:
        with open(CONFIG_FILE_PATH, 'w') as f:
            json.dump(data, f, indent=2)
        # print(f"Configuration saved to {CONFIG_FILE_PATH}") # Original debug print, removed per new spec
    except Exception as e:
        logger.error("Error saving configuration to %s: %s", absolute_config_path, e)

if __name__ == '__main__':
    # Test functions
    logger.info("Testing config_utils...")
    config, message = load_config() # Adjusted for two return values
    logger.info("\nLoad status message: %s", message)
    logger.info("\nLoaded config:")
    logger.info(json.dumps(config, indent=2))

    # Example of modifying and saving (optional test)
    # print("\nAttempting to modify and save 'default_num_domains_limit'...")
    # config["user_preferences"]["default_num_domains_limit"] = 25
    # save_config(config)
    # print("\nRe-loading to verify save...")
    # config, message = load_config() # Adjusted for two return values
    # print(f"\nLoad status message: {message}")
    # print(json.dumps(config, indent=2))
    # if config["user_preferences"]["default_num_domains_limit"] == 25:
    #    print("Modification verified.")
    # else:
    #    print("Modification NOT verified.")
    # # Revert change for consistency if other tests depend on original config.json
    # config["user_preferences"]["default_num_domains_limit"] = 10
    # save_config(config)
    # print("\nReverted 'default_num_domains_limit' to original for next runs.")
