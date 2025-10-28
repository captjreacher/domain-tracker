# Configuration Key Usage Matrix

The table below enumerates every configuration key defined in `config.json`/`config_utils.py` and the companion `secrets.json` overrides. It captures default values, whether they are required, and the runtime components that consume each setting.

## `config.json` keys

| Key path | Default / expected value | Required? | Consuming components |
| --- | --- | --- | --- |
| `registrars` | Defaults to three registrar entries (Default Mock, Namecheap API, GoDaddy).【F:config_utils.py†L13-L38】 | Yes – registrar selection and URL generation expect this list. | Registrar dropdown and behavior resolution (`role_utils.determine_registrar_combobox`), runtime lookup logic (`backend_logic.check_domain`).【F:role_utils.py†L15-L24】【F:backend_logic.py†L252-L305】 |
| `registrars[].name` | Each registrar entry must provide a human-readable name (defaults shown above).【F:config_utils.py†L13-L34】 | Yes – used as identifiers. | Registrar dropdown population and selection (`role_utils.determine_registrar_combobox`), registrar lookup to load adapter modules (`backend_logic.check_domain`).【F:role_utils.py†L15-L24】【F:backend_logic.py†L252-L263】 |
| `registrars[].search_url_template` | Default HTTP templates for search URLs per registrar.【F:config_utils.py†L16-L33】 | Optional (falls back to internal defaults if missing). | Each registrar adapter formats outbound search links.【F:registrars/mock_registrar.py†L9-L14】【F:registrars/namecheap.py†L70-L75】【F:registrars/godaddy.py†L9-L13】 |
| `registrars[].purchase_url_template` | Default HTTP templates for purchase URLs per registrar.【F:config_utils.py†L16-L33】 | Optional (fallbacks exist). | Each registrar adapter formats purchase links.【F:registrars/mock_registrar.py†L15-L20】【F:registrars/namecheap.py†L78-L83】【F:registrars/godaddy.py†L15-L20】 |
| `registrars["Namecheap API"].api_key` / `api_user` / `client_ip` / `use_sandbox` / `affiliate_id` | Default blanks with sandbox enabled; filled by env/secrets overrides when available.【F:config_utils.py†L21-L28】【F:config_utils.py†L72-L123】 | Required for live API calls (otherwise mock fallback). | Namecheap adapter live checks and affiliate URL building; backend orchestrator pulls credentials from user preferences for live checks.【F:registrars/namecheap.py†L8-L83】【F:backend_logic.py†L252-L315】 |
| `registrars["GoDaddy"].api_key` / `api_secret` / `endpoint` | Present in `config.json` but not in defaults; currently unused by runtime code.【F:config.json†L18-L24】【31e4fa†L1-L3】 | No – GoDaddy adapter is mock-only today. | None (informational placeholder). |
| `tlds_presets` | Default list `['com,net,org']`.【F:config_utils.py†L36-L38】 | No, but settings UI assumes the list exists (will display “None” if empty). | Settings window manages preset CRUD and updates defaults shown in the main GUI.【F:settings_window.py†L194-L231】【F:settings_window.py†L295-L320】 |
| `num_domains_presets` | Default `[{'label': '10 (Max)', 'value': 10}]`.【F:config_utils.py†L36-L38】 | No, but removing all presets forces fallback logic to zero/first entry. | Settings window CRUD plus startup default resolution in the main GUI.【F:settings_window.py†L236-L332】【F:dotcomseekr_gui.py†L896-L913】 |
| `faqs` | Default single Q/A placeholder.【F:config_utils.py†L36-L38】 | No. | Help window renders the configured FAQs when available.【F:help_window.py†L14-L48】 |
| `license_key` | Empty string placeholder; persists purchased license when implemented.【F:config_utils.py†L39-L47】 | No (no runtime consumer yet). | Currently unused outside tests/config defaults.【20e590†L1-L10】 |
| `user_role` | Defaults to `'user'` (admins unlock registrar editing).【F:config_utils.py†L42-L47】 | No, but affects UI state. | Role helper functions and GUI refresh logic adjust registrar access based on this value.【F:role_utils.py†L3-L24】【F:dotcomseekr_gui.py†L892-L913】 |
| `user_preferences.default_tlds_preset` | Defaults to `'com,net,org'`.【F:config_utils.py†L43-L47】 | No. | Settings UI tracks changes and main GUI seeds the TLD entry from this preference.【F:settings_window.py†L60-L168】【F:dotcomseekr_gui.py†L892-L913】 |
| `user_preferences.default_num_domains_limit` | Defaults to `10`.【F:config_utils.py†L43-L47】 | No. | Settings UI writes updates; main GUI chooses the default results limit at load time.【F:settings_window.py†L60-L168】【F:dotcomseekr_gui.py†L896-L913】 |
| `user_preferences.namecheap_api_username` / `namecheap_api_key` / `namecheap_client_ip` / `namecheap_use_sandbox` | Not included in the static default but mirrored from Namecheap registrar credentials or external overrides.【F:config_utils.py†L72-L123】 | Required for live Namecheap checks (if empty, mock mode is used). | Backend logic loads these to decide whether live checks are possible; settings window edits the values; GUI reload reflects updates.【F:backend_logic.py†L293-L315】【F:settings_window.py†L81-L168】【F:dotcomseekr_gui.py†L892-L913】 |
| `user_preferences.namecheap_affiliate_id` | Empty unless provided via env/secrets/config; enables affiliate links.【F:config.json†L14-L16】【F:config_utils.py†L72-L123】 | No. | Used to append affiliate IDs to Namecheap URLs when generating results.【F:backend_logic.py†L252-L315】 |
| `user_preferences.demo_account` | Defaults to `False`.【F:config_utils.py†L43-L47】 | No. | Toggles mock-only behavior in backend logic, updates Settings UI checkbox, and decorates the GUI with demo-mode messaging.【F:backend_logic.py†L293-L315】【F:settings_window.py†L115-L168】【F:dotcomseekr_gui.py†L1208-L1222】 |

## `secrets.json` and environment overrides

`config_utils.apply_external_credentials` loads optional credentials from environment variables or `secrets.json` (same keys) before mirroring them into the configuration.【F:config_utils.py†L51-L123】 The supported mappings are:

| Environment variable | `secrets.json` key | Applies to | Notes |
| --- | --- | --- | --- |
| `NAMECHEAP_API_KEY` | `namecheap_api_key` | `registrars["Namecheap API"].api_key` and `user_preferences.namecheap_api_key` | Enables live Namecheap lookups when present.【F:config_utils.py†L72-L123】 |
| `NAMECHEAP_API_USERNAME` | `namecheap_api_username` | `registrars["Namecheap API"].api_user` and `user_preferences.namecheap_api_username` | Username for both API and login fields.【F:config_utils.py†L72-L123】 |
| `NAMECHEAP_CLIENT_IP` | `namecheap_client_ip` | `registrars["Namecheap API"].client_ip` and `user_preferences.namecheap_client_ip` | Must match the whitelisted IP for live calls.【F:config_utils.py†L72-L123】【F:backend_logic.py†L51-L90】 |
| `NAMECHEAP_USE_SANDBOX` | `namecheap_use_sandbox` | `registrars["Namecheap API"].use_sandbox` and `user_preferences.namecheap_use_sandbox` | Parsed into a boolean when provided as string.【F:config_utils.py†L72-L123】 |
| `NAMECHEAP_AFFILIATE_ID` | `namecheap_affiliate_id` | `registrars["Namecheap API"].affiliate_id` and `user_preferences.namecheap_affiliate_id` | Used to construct affiliate-aware search/purchase URLs.【F:config_utils.py†L72-L123】【F:backend_logic.py†L252-L315】 |

`secrets.json` is looked up in the project root (`SECRETS_FILE_PATH = "secrets.json"`) and is optional; missing files simply leave defaults in place.【F:config_utils.py†L11-L70】 If both environment variables and secrets provide a value, environment variables win.【F:config_utils.py†L51-L123】
