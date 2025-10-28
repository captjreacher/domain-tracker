/**
 * TypeScript counterparts for Python helper signatures.
 * These stubs exist for traceability and are not intended to run in production.
 */

// ------------------------------
// backend_logic.py helpers
// ------------------------------

export function simple_mock_domain_check(
  domain_name: string,
  expired: boolean = false,
  pending_delete: boolean = false
): [boolean, string, number] {
  throw new Error("Stub only");
}

export function is_domain_available(
  domain_name: string,
  nc_api_key: string,
  nc_api_user: string,
  nc_client_ip: string,
  nc_use_sandbox: boolean
): [boolean, string, number | null] {
  throw new Error("Stub only");
}

export function generate_smart_keyword_variations(
  base_keyword: string
): string[] {
  throw new Error("Stub only");
}

export type DomainCheckStreamEvent =
  | ["stopped", null, string]
  | ["system_limit", string, string]
  | ["keyword_group_summary", string, { total_checked: number; available_found: number }]
  | [string, boolean, string, string, string];

export function check_domain(
  prefixes_str: string,
  base_keyword: string,
  suffixes_str: string,
  extensions_str: string,
  max_available_to_find: number = 0,
  registrar_choice: string = "Default Mock",
  config: Record<string, unknown> | null = null,
  stop_event: { is_set(): boolean } | null = null,
  joiner_char: string = "n/a",
  joiner_before_kw: number = 0,
  joiner_after_kw: number = 0,
  joiner_both_kw: number = 0,
  exclude_numbers: boolean = false,
  max_chars: number = 0,
  min_price: number = 0,
  max_price: number = 100,
  expired: boolean = false,
  pending_delete: boolean = false
): IterableIterator<DomainCheckStreamEvent> {
  throw new Error("Stub only");
}

export function send_email(
  sender_email_addr: string,
  sender_password: string,
  recipient_email_addr: string,
  subject: string,
  body: string,
  smtp_server_host: string,
  smtp_server_port: number = 465
): boolean {
  throw new Error("Stub only");
}

// ------------------------------
// ai_suggestions.py helpers
// ------------------------------

export function suggest_prefixes(
  keyword: string,
  max_items: number = 5
): string[] {
  throw new Error("Stub only");
}

export function suggest_suffixes(
  keyword: string,
  max_items: number = 5
): string[] {
  throw new Error("Stub only");
}

export function suggest_keyword_synonyms(
  keyword: string,
  max_items: number = 5
): string[] {
  throw new Error("Stub only");
}

export function generate_ai_suggestions(
  base_word: string,
  max_suggestions: number = 10,
  prefixes: string[] | null = null,
  suffixes: string[] | null = null,
  extensions: string[] | null = null
): string[] {
  throw new Error("Stub only");
}

// ------------------------------
// email_sender.py helpers
// ------------------------------

export function email_sender_is_domain_available(
  domain_name: string
): [boolean, string] {
  throw new Error("Stub only");
}

export function email_sender_check_domain(
  name: string
): Array<[string, boolean, string]> {
  throw new Error("Stub only");
}

export function email_sender_send_email(
  receiver_email: string,
  subject: string,
  results: Array<[string, boolean, string]>
): void {
  throw new Error("Stub only");
}

export function periodic_task(): void {
  throw new Error("Stub only");
}

export function main(): void {
  throw new Error("Stub only");
}
