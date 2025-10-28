# Service Helper Inventory and API Contracts

## Domain Query Helpers (`backend_logic.py`)

| Function | Signature | Description |
| --- | --- | --- |
| `simple_mock_domain_check` | `simple_mock_domain_check(domain_name: str, expired: bool = False, pending_delete: bool = False) -> tuple[bool, str, float]` | Simulates domain availability with randomized outcomes for testing or demo purposes. |
| `is_domain_available` | `is_domain_available(domain_name: str, nc_api_key: str, nc_api_user: str, nc_client_ip: str, nc_use_sandbox: bool) -> tuple[bool, str, float | None]` | Performs a live Namecheap availability lookup when credentials are present, returning status messaging and price (if available). |
| `generate_smart_keyword_variations` | `generate_smart_keyword_variations(base_keyword: str) -> list[str]` | Normalises a user keyword and returns seed variations used to generate candidate domains. |
| `check_domain` | `check_domain(prefixes_str: str, base_keyword: str, suffixes_str: str, extensions_str: str, max_available_to_find: int = 0, registrar_choice: str = "Default Mock", config: dict | None = None, stop_event: threading.Event | None = None, joiner_char: str = "n/a", joiner_before_kw: int = 0, joiner_after_kw: int = 0, joiner_both_kw: int = 0, exclude_numbers: bool = False, max_chars: int = 0, min_price: float = 0, max_price: float = 100, expired: bool = False, pending_delete: bool = False) -> Generator` | Generator that yields domain availability tuples and summary objects while respecting registrar preferences and user constraints. |
| `send_email` | `send_email(sender_email_addr: str, sender_password: str, recipient_email_addr: str, subject: str, body: str, smtp_server_host: str, smtp_server_port: int = 465) -> bool` | Sends transactional email containing domain results through an SMTP server. |

## AI Suggestion Helpers (`ai_suggestions.py`)

| Function | Signature | Description |
| --- | --- | --- |
| `suggest_prefixes` | `suggest_prefixes(keyword: str, max_items: int = 5) -> list[str]` | Returns AI-generated or fallback prefixes to prepend to a keyword. |
| `suggest_suffixes` | `suggest_suffixes(keyword: str, max_items: int = 5) -> list[str]` | Returns suffix options sized for brandable domain ideas. |
| `suggest_keyword_synonyms` | `suggest_keyword_synonyms(keyword: str, max_items: int = 5) -> list[str]` | Produces alternative keywords via the OpenAI API with deterministic fallbacks. |
| `generate_ai_suggestions` | `generate_ai_suggestions(base_word: str, max_suggestions: int = 10, prefixes: list[str] | None = None, suffixes: list[str] | None = None, extensions: list[str] | None = None) -> list[str]` | Combines prefixes, suffixes, and extensions to build candidate domain names anchored on the provided base word. |

## Email Delivery Helpers (`email_sender.py`)

| Function | Signature | Description |
| --- | --- | --- |
| `is_domain_available` | `is_domain_available(domain_name: str) -> tuple[bool, str]` | Mock HTTP check returning availability or an HTTP-style failure summary. |
| `check_domain` | `check_domain(name: str) -> list[tuple[str, bool, str]]` | Enumerates domain variations for the provided label and returns availability results. |
| `send_email` | `send_email(receiver_email: str, subject: str, results: list[tuple[str, bool, str]]) -> None` | Formats and delivers an SMTP email summarising availability results. |
| `periodic_task` | `periodic_task() -> None` | Scheduled job that performs recurring domain availability checks and logging. |
| `main` | `main() -> None` | Entry-point responsible for bootstrapping the scheduler loop. |

---

## REST API Endpoint Contracts

### `POST /api/domains`
- **Purpose:** Request domain availability checks aligned with the `check_domain` helper behaviour.
- **Request Body (JSON):**
  ```json
  {
    "prefixes": "list,str,values",
    "base_keyword": "string",
    "suffixes": "list,str,values",
    "extensions": "com,net,io",
    "max_available_to_find": 0,
    "registrar_choice": "Namecheap API",
    "config": { "user_preferences": {"namecheap_api_username": "", "namecheap_api_key": "", "namecheap_client_ip": "", "namecheap_use_sandbox": true, "namecheap_affiliate_id": ""}, "registrars": [] },
    "joiner": {"char": "-", "before_keyword": 0, "after_keyword": 1, "both": 0},
    "constraints": {"exclude_numbers": false, "max_chars": 0, "min_price": 0, "max_price": 100, "expired": false, "pending_delete": false}
  }
  ```
- **Response (Stream / JSON Lines):** Each chunk mirrors generator outputs from `check_domain`.
  ```json
  {
    "event": "result",
    "domain": "example.com",
    "available": true,
    "status": "Available (Live Check) - Price: $9.99",
    "search_url": "https://registrar/search",
    "buy_url": "https://registrar/buy"
  }
  ```
  ```json
  {
    "event": "keyword_group_summary",
    "keyword": "example",
    "totals": {"total_checked": 50, "available_found": 3}
  }
  ```
  ```json
  {
    "event": "system_limit",
    "keyword": "example",
    "message": "Checked 1000 variations for the keyword group starting with 'example'. System limit reached."
  }
  ```

### `POST /api/suggestions`
- **Purpose:** Generate brandable keyword, prefix, and suffix ideas using AI helpers.
- **Request Body (JSON):**
  ```json
  {
    "base_word": "vibe",
    "max_suggestions": 10,
    "include_prefixes": true,
    "include_suffixes": true,
    "include_synonyms": true,
    "overrides": {
      "prefixes": ["go", "get"],
      "suffixes": ["ly", "app"],
      "extensions": [".com", ".io"]
    }
  }
  ```
- **Response Body (JSON):**
  ```json
  {
    "prefixes": ["go", "get", "my", "try"],
    "suffixes": ["ly", "app", "hub"],
    "synonyms": ["mood", "energy", "groove"],
    "suggestions": ["govibe.com", "getvibe.io", "myvibe.app"]
  }
  ```

### `POST /api/notifications`
- **Purpose:** Deliver or schedule email notifications using the SMTP helpers.
- **Request Body (JSON):**
  ```json
  {
    "recipient": "user@example.com",
    "subject": "Domain results",
    "results": [
      {"domain": "example.com", "available": true, "status": "Available"}
    ],
    "smtp": {
      "sender": "sender@example.com",
      "password": "string",
      "host": "smtp.example.com",
      "port": 465
    }
  }
  ```
- **Response Body (JSON):**
  ```json
  {
    "sent": true,
    "dispatched_at": "2024-05-17T12:00:00Z"
  }
  ```
  or, on failure:
  ```json
  {
    "sent": false,
    "error": "SMTP authentication failed"
  }
  ```

---

*All field names match the underlying Python helper arguments to simplify traceability between API calls and business logic.*
