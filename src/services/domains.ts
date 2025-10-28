import { setTimeout as delay } from "node:timers/promises";
import { XMLParser } from "fast-xml-parser";

type SimpleMockResult = [boolean, string, number];
type AvailabilityResult = [boolean, string, number | null];
type AvailabilityResponse = [string, boolean, string, string, string];

type StopEvent = {
  is_set: () => boolean;
};

type RegistrarModule = {
  search_url: (domain: string, config: Record<string, unknown>) => string;
  purchase_url: (domain: string, config: Record<string, unknown>) => string;
};

const PREFIX_WILDCARD_COMMON_STRINGS = [
  "in",
  "my",
  "ex",
  "go",
  "be",
  "pro",
  "co",
  "re",
  "un",
  "de",
  "ai",
  "up",
  "on",
  "we",
  "me",
  "us",
  "our",
  "top",
  "new",
  "best",
  "get",
  "hot",
  "max",
  "digi",
  "tech",
  "data",
  "info",
  "web",
  "net",
  "org",
  "app",
];

const PREFIX_WILDCARD_SINGLE_CHARS = ["a", "i", "o", "u", "x", "z", "e", "c", "s", "d", "m", "p", "g"];

const SUFFIX_WILDCARD_COMMON_STRINGS = [
  "ly",
  "er",
  "io",
  "app",
  "net",
  "com",
  "zen",
  "box",
  "hub",
  "lab",
  "ify",
  "ity",
  "est",
  "ist",
  "ful",
  "ble",
  "ing",
  "tic",
  "cal",
  "now",
  "me",
  "go",
  "do",
  "buy",
  "art",
  "dev",
  "digital",
  "live",
  "pro",
  "guru",
  "global",
  "guide",
  "tech",
  "data",
  "zone",
  "spot",
  "link",
  "pad",
  "site",
  "store",
  "shop",
];

const SUFFIX_WILDCARD_SINGLE_CHARS = ["s", "r", "d", "l", "y", "z", "x", "c", "k", "e", "a", "o", "u", "p", "m", "g"];

const SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP = 1000;

export async function simple_mock_domain_check(
  domain_name: string,
  expired = false,
  pending_delete = false,
): Promise<SimpleMockResult> {
  await delay(50);
  const price = Number((Math.random() * (100 - 5) + 5).toFixed(2));
  let status = "Taken (Mock)";
  if (expired) {
    status = "Expired (Mock)";
  } else if (pending_delete) {
    status = "Pending Delete (Mock)";
  }
  if (
    domain_name.includes("taken") ||
    domain_name.includes("error") ||
    [false, false, false, true][Math.floor(Math.random() * 4)]
  ) {
    return [false, status, price];
  }
  return [true, "Available (Mock)", price];
}

export async function is_domain_available(
  domain_name: string,
  nc_api_key: string,
  nc_api_user: string,
  nc_client_ip: string,
  nc_use_sandbox: boolean,
): Promise<AvailabilityResult> {
  if (!nc_api_key || !nc_api_user || !nc_client_ip || !domain_name) {
    return [false, "Error: Missing API credentials or domain for live check.", 0];
  }

  const api_endpoint = nc_use_sandbox
    ? "https://api.sandbox.namecheap.com/xml.response"
    : "https://api.namecheap.com/xml.response";

  const params = new URLSearchParams({
    ApiUser: nc_api_user,
    ApiKey: nc_api_key,
    UserName: nc_api_user,
    Command: "namecheap.domains.check",
    ClientIp: nc_client_ip,
    DomainList: domain_name,
  });

  let responseText = "";

  try {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 20000);
    const response = await fetch(`${api_endpoint}?${params.toString()}`, { signal: controller.signal });
    clearTimeout(timeout);
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    responseText = await response.text();

    const parser = new XMLParser({ ignoreAttributes: false, attributeNamePrefix: "" });
    const parsed = parser.parse(responseText);
    const apiResponse = parsed?.ApiResponse ?? {};
    const errorsNode = apiResponse.Errors ?? {};
    const rawErrors = errorsNode.Error ?? [];
    const apiErrors = Array.isArray(rawErrors) ? rawErrors : rawErrors ? [rawErrors] : [];

    if (apiErrors.length) {
      const errorMessages: string[] = [];
      for (const err of apiErrors) {
        if (typeof err === "string") {
          errorMessages.push(err);
        } else if (typeof err?._text === "string") {
          errorMessages.push(err._text);
        } else if (typeof err?.["#text"] === "string") {
          errorMessages.push(err["#text"]);
        }
        const errorNumber = err?.Number ?? err?.number ?? err?.["@_Number"];
        const errorText =
          typeof err === "string"
            ? err
            : err?._text ?? err?.["#text"] ?? err?.Text ?? err?.text ?? "";
        if (errorNumber === "1011150") {
          const match = /Invalid request IP: ([\d\.]+)/.exec(errorText);
          const detected_ip_by_namecheap = match ? match[1] : "unknown";
          const user_configured_ip = nc_client_ip;
          const custom_error_msg =
            "Error: Namecheap API - Invalid request IP. " +
            `Namecheap rejected the request because it came from IP: ${detected_ip_by_namecheap}. ` +
            `Your configured 'ClientIp' in the application is: ${user_configured_ip}. ` +
            `Please ensure the IP address ${detected_ip_by_namecheap} (or your current public IP if different) ` +
            "is whitelisted in your Namecheap API settings, and that 'namecheap_client_ip' in your " +
            "config.json matches this whitelisted IP.";
          return [false, custom_error_msg, 0];
        }
      }
      return [false, `Error: API - ${errorMessages.join(", ")}`, 0];
    }

    const commandResponse = apiResponse.CommandResponse ?? {};
    const domainResults = commandResponse.DomainCheckResult;
    const domainArray = Array.isArray(domainResults) ? domainResults : domainResults ? [domainResults] : [];
    const domainCheckResult = domainArray.find(
      (item) => item?.Domain === domain_name || item?.domain === domain_name,
    );

    if (!domainCheckResult) {
      const apiStatusAttr = apiResponse.Status ?? "UNKNOWN";
      if (apiStatusAttr === "ERROR" && !apiErrors.length) {
        return [false, `Error: API returned Status='ERROR' for ${domain_name} (no specific error text provided by API).`, 0];
      }
      return [
        false,
        `Error: No DomainCheckResult for '${domain_name}' in API response. Overall API Status: ${apiStatusAttr}`,
        0,
      ];
    }

    const is_avail_str =
      domainCheckResult.Available ??
      domainCheckResult.available ??
      domainCheckResult["@_Available"] ??
      domainCheckResult["@_available"];
    const price: number | null = null;

    if (is_avail_str === "true" || is_avail_str === true) {
      return [true, "Available (Live Check)", price];
    }
    if (is_avail_str === "false" || is_avail_str === false) {
      return [false, "Taken (Live Check)", price];
    }
    return [
      false,
      `Error: Unknown IsAvailable status '${is_avail_str}' for ${domain_name}. XML Attribute was: '${is_avail_str}'`,
      0,
    ];
  } catch (error) {
    if ((error as Error).name === "AbortError") {
      return [false, "Error: Namecheap API request timed out.", 0];
    }
    if (error instanceof Error && /^HTTP/.test(error.message)) {
      return [false, `Error: HTTP error from Namecheap API - ${error.message}`, 0];
    }
    if (error instanceof Error) {
      return [false, `Error: Network request to Namecheap failed - ${error.message}`, 0];
    }
    return [false, "Error: An unexpected error occurred during live check. Please check logs or consult support.", 0];
  }
}

function generate_smart_keyword_variations(base_keyword: unknown): string[] {
  if (typeof base_keyword !== "string") {
    return [];
  }
  const trimmed = base_keyword.trim();
  return trimmed ? [trimmed] : [];
}

function _expand_prefixes(prefixes: string | Iterable<unknown>): string[] {
  const items: string[] = [];
  if (typeof prefixes === "string") {
    items.push(...prefixes.split(",").map((p) => p.trim()));
  } else {
    for (const item of prefixes) {
      items.push(String(item).trim());
    }
  }

  const expanded = new Set<string>();
  let include_blank = false;

  for (const prefix of items) {
    if (prefix === "") {
      include_blank = true;
      continue;
    }
    const star = prefix.indexOf("*");
    if (star !== -1) {
      const before = prefix.slice(0, star);
      const after = prefix.slice(star + 1);
      for (const common of PREFIX_WILDCARD_COMMON_STRINGS) {
        expanded.add(`${before}${common}${after}`);
      }
      for (const char of PREFIX_WILDCARD_SINGLE_CHARS) {
        expanded.add(`${before}${char}${after}`);
      }
    } else {
      expanded.add(prefix);
    }
  }

  if (include_blank || expanded.size === 0) {
    expanded.add("");
  }
  return Array.from(expanded);
}

function _expand_suffixes(suffixes: string | Iterable<unknown>): string[] {
  const items: string[] = [];
  if (typeof suffixes === "string") {
    items.push(...suffixes.split(",").map((s) => s.trim()));
  } else {
    for (const item of suffixes) {
      items.push(String(item).trim());
    }
  }

  const expanded = new Set<string>();
  let include_blank = false;

  for (const suffix of items) {
    if (suffix === "") {
      include_blank = true;
      continue;
    }
    const star = suffix.indexOf("*");
    if (star !== -1) {
      const before = suffix.slice(0, star);
      const after = suffix.slice(star + 1);
      for (const common of SUFFIX_WILDCARD_COMMON_STRINGS) {
        expanded.add(`${before}${common}${after}`);
      }
      for (const char of SUFFIX_WILDCARD_SINGLE_CHARS) {
        expanded.add(`${before}${char}${after}`);
      }
    } else {
      expanded.add(suffix);
    }
  }

  if (include_blank || expanded.size === 0) {
    expanded.add("");
  }
  return Array.from(expanded);
}

function cleanRepeatedJoiners(name_core: string, before_joiner: string, after_joiner: string): string {
  const joiners = [before_joiner, after_joiner];
  if (joiners.some((value) => value && value.includes("-"))) {
    name_core = name_core.replace(/-+/g, "-");
  }
  if (joiners.some((value) => value && value.includes("_"))) {
    name_core = name_core.replace(/_+/g, "_");
  }
  return name_core;
}

function _build_domain(
  prefix: string,
  base: string,
  suffix: string,
  ext: string,
  before_joiner = "",
  after_joiner = "",
): string | null {
  const parts: string[] = [];
  if (prefix) {
    parts.push(prefix);
  }
  if (base && before_joiner && !prefix.endsWith(before_joiner)) {
    parts.push(before_joiner);
  }
  parts.push(base);
  if (base && after_joiner && !suffix.startsWith(after_joiner)) {
    parts.push(after_joiner);
  }
  if (suffix) {
    parts.push(suffix);
  }
  let name_core = parts.join("");
  name_core = cleanRepeatedJoiners(name_core, before_joiner, after_joiner);
  if (!prefix && before_joiner && name_core.startsWith(before_joiner) && !base.startsWith(before_joiner)) {
    name_core = name_core.slice(before_joiner.length);
  }
  if (!suffix && after_joiner && name_core.endsWith(after_joiner) && !base.endsWith(after_joiner)) {
    name_core = name_core.slice(0, -after_joiner.length);
  }
  if (name_core === before_joiner || name_core === after_joiner) {
    name_core = "";
  }
  if (!name_core || name_core.includes("*")) {
    return null;
  }
  let domain = `${name_core}.${ext}`;
  if (ext.startsWith(".") && !name_core.endsWith(ext.replace(/^\./, ""))) {
    domain = `${name_core}${ext}`;
  }
  return domain;
}

async function loadRegistrarModule(_registrar_choice: string): Promise<RegistrarModule | null> {
  return null;
}

async function _check_availability(
  domain: string,
  registrar_choice: string,
  expired: boolean,
  pending_delete: boolean,
  min_price: number,
  max_price: number,
  config: Record<string, any> | null,
  can_use_live_check: boolean,
  nc_api_user: string,
  nc_api_key: string,
  nc_client_ip: string,
  nc_use_sandbox: boolean,
  nc_affiliate_id: string,
): Promise<AvailabilityResponse | null> {
  let is_avail: boolean;
  let status: string;
  let price: number | null;

  if (can_use_live_check) {
    await delay(200);
    [is_avail, status, price] = await is_domain_available(
      domain,
      nc_api_key,
      nc_api_user,
      nc_client_ip,
      nc_use_sandbox,
    );
  } else {
    const err =
      registrar_choice === "Namecheap API"
        ? "Error: Namecheap API selected but credentials missing or incomplete. Using Mock."
        : "";
    const mockResult = await simple_mock_domain_check(domain, expired, pending_delete);
    is_avail = mockResult[0];
    const mock_status = mockResult[1];
    price = mockResult[2];
    status = err ? `${mock_status} (Fallback from: ${err})` : `${mock_status} (${registrar_choice})`;
  }

  if (price !== null) {
    const price_in_range = min_price <= price && price <= max_price;
    if (!price_in_range) {
      return null;
    }
  }

  const registrar_config =
    config?.registrars?.find((r: Record<string, unknown>) => r?.name === registrar_choice) ?? {};

  let search_url = "";
  let buy_url = "";
  if (is_avail) {
    if (registrar_choice === "Namecheap API" && nc_affiliate_id) {
      search_url =
        `https://www.namecheap.com/domains/registration/results.aspx?domain=${domain}&affid=${nc_affiliate_id}`;
      buy_url = `${search_url}&action=addtocart`;
    } else {
      const registrar_module = await loadRegistrarModule(registrar_choice);
      if (registrar_module) {
        try {
          search_url = registrar_module.search_url(domain, registrar_config);
          buy_url = registrar_module.purchase_url(domain, registrar_config);
        } catch (error) {
          // ignore - defensive parity with Python code
        }
      }
    }
  }

  const price_text =
    price === null
      ? "Price: check registrar"
      : can_use_live_check
      ? `Price: $${price.toFixed(2)}`
      : `Price: $${price.toFixed(2)} (simulated)`;

  return [domain, is_avail, `${status} - ${price_text}`, search_url, buy_url];
}

export interface CheckDomainSummary {
  total_checked: number;
  available_found: number;
}

export type CheckDomainYield =
  | ["stopped", null, string]
  | ["system_limit", string, string]
  | ["keyword_group_summary", string, CheckDomainSummary]
  | [string, boolean, string, string, string];

export async function* check_domain(
  prefixes_str: string | Iterable<unknown>,
  base_keyword: string,
  suffixes_str: string | Iterable<unknown>,
  extensions_str: string,
  max_available_to_find = 0,
  registrar_choice = "Default Mock",
  config: Record<string, any> | null = null,
  stop_event: StopEvent | null = null,
  joiner_char = "n/a",
  joiner_before_kw = 0,
  joiner_after_kw = 0,
  joiner_both_kw = 0,
  exclude_numbers = false,
  max_chars = 0,
  min_price = 0,
  max_price = 100,
  expired = false,
  pending_delete = false,
): AsyncGenerator<CheckDomainYield, void, unknown> {
  const user_prefs = config?.user_preferences ?? {};
  const nc_api_user = user_prefs.namecheap_api_username ?? "";
  const nc_api_key = user_prefs.namecheap_api_key ?? "";
  const nc_client_ip = user_prefs.namecheap_client_ip ?? "";
  const nc_use_sandbox = user_prefs.namecheap_use_sandbox ?? true;
  const nc_affiliate_id = user_prefs.namecheap_affiliate_id ?? "";
  const is_demo_mode = user_prefs.demo_account ?? false;

  let effective_registrar = registrar_choice;
  if (is_demo_mode) {
    effective_registrar = "Default Mock";
  }

  const can_use_live_check =
    !!(nc_api_user && nc_api_key && nc_client_ip) && effective_registrar === "Namecheap API";

  if (!base_keyword.trim()) {
    return;
  }

  const original_user_keyword = base_keyword.trim();
  const keywords_to_process = generate_smart_keyword_variations(original_user_keyword);
  const parsed_prefixes = _expand_prefixes(prefixes_str);
  const parsed_suffixes = _expand_suffixes(suffixes_str);
  const parsed_extensions =
    extensions_str
      .split(",")
      .map((ext) => ext.trim())
      .filter(Boolean) || [];
  const extensions = parsed_extensions.length ? parsed_extensions : ["com", "net", "org"];

  let available_found_count = 0;
  let variations_checked_count = 0;

  let before_joiner = "";
  let after_joiner = "";
  if (joiner_char !== "n/a" && joiner_char.trim()) {
    const valid = joiner_char.trim();
    if (joiner_both_kw === 1) {
      before_joiner = valid;
      after_joiner = valid;
    } else {
      if (joiner_before_kw === 1) {
        before_joiner = valid;
      }
      if (joiner_after_kw === 1) {
        after_joiner = valid;
      }
    }
  }

  for (const kw_variant of keywords_to_process) {
    if (kw_variant.includes("*")) {
      continue;
    }
    if (stop_event?.is_set()) {
      yield ["stopped", null, "Domain checking was stopped by the user."];
      return;
    }
    for (const prefix of parsed_prefixes) {
      if (stop_event?.is_set()) {
        yield ["stopped", null, "Domain checking was stopped by the user."];
        return;
      }
      for (const suffix of parsed_suffixes) {
        if (stop_event?.is_set()) {
          yield ["stopped", null, "Domain checking was stopped by the user."];
          return;
        }
        for (const ext of extensions) {
          if (stop_event?.is_set()) {
            yield ["stopped", null, "Domain checking was stopped by the user."];
            return;
          }
          if (variations_checked_count >= SYSTEM_MAX_VARIATIONS_PER_KEYWORD_GROUP) {
            yield [
              "system_limit",
              original_user_keyword,
              `Checked ${variations_checked_count} variations for the keyword group starting with '${original_user_keyword}'. System limit reached.`,
            ];
            yield [
              "keyword_group_summary",
              original_user_keyword,
              { total_checked: variations_checked_count, available_found: available_found_count },
            ];
            return;
          }
          const domain_to_check = _build_domain(prefix, kw_variant, suffix, ext, before_joiner, after_joiner);
          if (!domain_to_check) {
            continue;
          }
          const name_core = domain_to_check.split(".")[0];
          if (exclude_numbers && /\d/.test(domain_to_check)) {
            continue;
          }
          if (max_chars > 0 && name_core.length > max_chars) {
            continue;
          }
          variations_checked_count += 1;
          const result = await _check_availability(
            domain_to_check,
            effective_registrar,
            expired,
            pending_delete,
            min_price,
            max_price,
            config,
            can_use_live_check,
            nc_api_user,
            nc_api_key,
            nc_client_ip,
            nc_use_sandbox,
            nc_affiliate_id,
          );
          if (!result) {
            continue;
          }
          const [domain_checked, is_avail, status_msg, search_url, buy_url] = result;
          if (is_avail) {
            available_found_count += 1;
            yield [domain_checked, true, status_msg, search_url, buy_url];
            if (max_available_to_find > 0 && available_found_count >= max_available_to_find) {
              yield [
                "keyword_group_summary",
                original_user_keyword,
                { total_checked: variations_checked_count, available_found: available_found_count },
              ];
              return;
            }
          } else {
            yield [domain_checked, false, status_msg, "", ""];
          }
        }
      }
    }
  }

  yield [
    "keyword_group_summary",
    original_user_keyword,
    { total_checked: variations_checked_count, available_found: available_found_count },
  ];
}

export const __private__ = {
  _expand_prefixes,
  _expand_suffixes,
  _build_domain,
  _check_availability,
};
