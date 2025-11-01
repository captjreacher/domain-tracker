import {
  DEFAULT_AI_PROVIDERS,
  DEFAULT_CONFIG,
  DEFAULT_EMAIL_CONFIG,
  DEFAULT_REGISTRARS,
} from './defaults';
import {
  AiProviderConfig,
  AiProviderCredentials,
  DomainTrackerConfig,
  EmailAuthConfig,
  EmailConfig,
  EmailTemplateConfig,
  EmailTransportConfig,
  JsonObject,
  RegistrarConfig,
  RegistrarCredentials,
  RemoteDomainTrackerConfig,
} from './types';

export interface AbortSignalLike {
  aborted?: boolean;
  addEventListener?: (type: 'abort', listener: () => void) => void;
  removeEventListener?: (type: 'abort', listener: () => void) => void;
}

export interface LoadRemoteConfigOptions {
  /** Optional AbortSignal forwarded to the fetch implementation. */
  signal?: AbortSignalLike;
  /** Custom fetch implementation (useful for tests). */
  fetchImpl?: FetchLike;
  /** Additional request init options. */
  init?: Record<string, unknown>;
}

export interface FetchResponseLike {
  ok: boolean;
  status: number;
  statusText: string;
  json(): Promise<unknown>;
}

export type FetchLike = (url: string, init?: Record<string, unknown>) => Promise<FetchResponseLike>;

const LEGACY_TRUE_VALUES = new Set(['true', '1', 'yes']);
const LEGACY_FALSE_VALUES = new Set(['false', '0', 'no']);

const deepClone = <T>(value: T): T => JSON.parse(JSON.stringify(value)) as T;

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null;

const toString = (value: unknown): string | undefined => {
  if (typeof value === 'string') {
    return value;
  }
  if (typeof value === 'number' || typeof value === 'boolean') {
    return String(value);
  }
  return undefined;
};

const toNumber = (value: unknown): number | undefined => {
  if (typeof value === 'number' && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === 'string' && value.trim()) {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : undefined;
  }
  return undefined;
};

const toBoolean = (value: unknown): boolean | undefined => {
  if (typeof value === 'boolean') {
    return value;
  }
  if (typeof value === 'string') {
    const normalised = value.trim().toLowerCase();
    if (LEGACY_TRUE_VALUES.has(normalised)) {
      return true;
    }
    if (LEGACY_FALSE_VALUES.has(normalised)) {
      return false;
    }
  }
  if (typeof value === 'number') {
    if (value === 1) {
      return true;
    }
    if (value === 0) {
      return false;
    }
  }
  return undefined;
};

const toStringArray = (value: unknown): string[] | undefined => {
  if (!Array.isArray(value)) {
    return undefined;
  }
  const result: string[] = [];
  for (const entry of value) {
    const str = toString(entry);
    if (typeof str === 'string') {
      result.push(str);
    }
  }
  return result.length ? result : undefined;
};

const pruneUndefined = <T extends Record<string, any>>(obj: T): T => {
  for (const key of Object.keys(obj)) {
    if (obj[key] === undefined) {
      delete obj[key];
    }
  }
  return obj;
};

const mergeMetadata = (base: JsonObject | undefined, extra: unknown): JsonObject | undefined => {
  if (!isRecord(extra)) {
    return base ? { ...base } : base;
  }
  return { ...(base ?? {}), ...extra } as JsonObject;
};

const mergeCredentials = <T extends Record<string, any>>(base: T | undefined, override: T | undefined): T | undefined => {
  if (!base && !override) {
    return undefined;
  }
  return pruneUndefined({ ...(base ?? {}), ...(override ?? {}) } as T);
};

const normaliseRegistrarCredentials = (
  record: Record<string, unknown>,
  fallback?: RegistrarCredentials,
): RegistrarCredentials | undefined => {
  const credentialsRecord = isRecord(record.credentials) ? record.credentials : undefined;
  const merged = pruneUndefined({
    apiKey:
      toString(credentialsRecord?.apiKey) ??
      toString(record.apiKey) ??
      toString((record as Record<string, unknown>).api_key) ??
      fallback?.apiKey,
    apiUser:
      toString(credentialsRecord?.apiUser) ??
      toString(record.apiUser) ??
      toString((record as Record<string, unknown>).api_user) ??
      fallback?.apiUser,
    apiSecret:
      toString(credentialsRecord?.apiSecret) ??
      toString(record.apiSecret) ??
      toString((record as Record<string, unknown>).api_secret) ??
      fallback?.apiSecret,
    clientIp:
      toString(credentialsRecord?.clientIp) ??
      toString(record.clientIp) ??
      toString((record as Record<string, unknown>).client_ip) ??
      fallback?.clientIp,
    affiliateId:
      toString(credentialsRecord?.affiliateId) ??
      toString(record.affiliateId) ??
      toString((record as Record<string, unknown>).affiliate_id) ??
      fallback?.affiliateId,
    useSandbox:
      toBoolean(credentialsRecord?.useSandbox) ??
      toBoolean(record.useSandbox) ??
      toBoolean((record as Record<string, unknown>).use_sandbox) ??
      fallback?.useSandbox,
  } as RegistrarCredentials);
  if (Object.keys(merged).length === 0) {
    return fallback ? { ...fallback } : undefined;
  }
  return merged;
};

const normaliseRegistrar = (
  value: unknown,
  existing: Map<string, RegistrarConfig>,
): RegistrarConfig | null => {
  if (!isRecord(value)) {
    return null;
  }
  const name = toString(value.name ?? value.id ?? value.provider);
  if (!name) {
    return null;
  }
  const key = name.toLowerCase();
  const fallback = existing.get(key);
  const searchUrlTemplate =
    toString((value as Record<string, unknown>).searchUrlTemplate) ??
    toString((value as Record<string, unknown>).search_url_template) ??
    fallback?.searchUrlTemplate;
  if (!searchUrlTemplate) {
    throw new TypeError(`Registrar "${name}" is missing a searchUrlTemplate value.`);
  }
  const purchaseUrlTemplate =
    toString((value as Record<string, unknown>).purchaseUrlTemplate) ??
    toString((value as Record<string, unknown>).purchase_url_template) ??
    fallback?.purchaseUrlTemplate;
  const availabilityEndpoint =
    toString((value as Record<string, unknown>).availabilityEndpoint) ??
    toString((value as Record<string, unknown>).availability_endpoint) ??
    toString((value as Record<string, unknown>).endpoint) ??
    fallback?.availabilityEndpoint;
  const credentials = normaliseRegistrarCredentials(value, fallback?.credentials);
  const enabled = toBoolean(value.enabled);
  const metadata = mergeMetadata(fallback?.metadata, value.metadata);

  const registrar: RegistrarConfig = pruneUndefined({
    name,
    enabled: enabled ?? fallback?.enabled,
    searchUrlTemplate,
    purchaseUrlTemplate,
    availabilityEndpoint,
    credentials,
    metadata,
  });

  const legacyFields = {
    apiKey:
      toString(value.apiKey) ??
      toString((value as Record<string, unknown>).api_key) ??
      credentials?.apiKey ??
      fallback?.apiKey,
    apiUser:
      toString(value.apiUser) ??
      toString((value as Record<string, unknown>).api_user) ??
      credentials?.apiUser ??
      fallback?.apiUser,
    apiSecret:
      toString(value.apiSecret) ??
      toString((value as Record<string, unknown>).api_secret) ??
      credentials?.apiSecret ??
      fallback?.apiSecret,
    clientIp:
      toString(value.clientIp) ??
      toString((value as Record<string, unknown>).client_ip) ??
      credentials?.clientIp ??
      fallback?.clientIp,
    useSandbox:
      toBoolean(value.useSandbox) ??
      toBoolean((value as Record<string, unknown>).use_sandbox) ??
      credentials?.useSandbox ??
      fallback?.useSandbox,
    affiliateId:
      toString(value.affiliateId) ??
      toString((value as Record<string, unknown>).affiliate_id) ??
      credentials?.affiliateId ??
      fallback?.affiliateId,
  } as RegistrarCredentials;
  Object.assign(registrar, pruneUndefined(legacyFields));
  if (!registrar.credentials && Object.keys(pruneUndefined({ ...legacyFields })).length > 0) {
    registrar.credentials = pruneUndefined({ ...legacyFields });
  }
  return registrar;
};

const mergeRegistrar = (base: RegistrarConfig | undefined, override: RegistrarConfig): RegistrarConfig => {
  if (!base) {
    return override;
  }
  const credentials = mergeCredentials(base.credentials, override.credentials);
  const metadata = mergeMetadata(base.metadata, override.metadata);
  return pruneUndefined({
    ...base,
    ...override,
    credentials,
    metadata,
    apiKey: override.apiKey ?? base.apiKey,
    apiUser: override.apiUser ?? base.apiUser,
    apiSecret: override.apiSecret ?? base.apiSecret,
    clientIp: override.clientIp ?? base.clientIp,
    useSandbox: override.useSandbox ?? base.useSandbox,
    affiliateId: override.affiliateId ?? base.affiliateId,
  });
};

const normaliseRegistrars = (
  values: RemoteDomainTrackerConfig['registrars'],
  defaults: RegistrarConfig[],
): RegistrarConfig[] => {
  const registry = new Map<string, RegistrarConfig>();
  defaults.forEach((registrar) => {
    registry.set(registrar.name.toLowerCase(), deepClone(registrar));
  });
  if (!Array.isArray(values)) {
    return Array.from(registry.values());
  }
  values.forEach((value) => {
    try {
      const normalised = normaliseRegistrar(value, registry);
      if (!normalised) {
        return;
      }
      const key = normalised.name.toLowerCase();
      const merged = mergeRegistrar(registry.get(key), normalised);
      registry.set(key, merged);
    } catch (error) {
      // Invalid registrar entries are ignored to keep the application resilient.
    }
  });
  return Array.from(registry.values());
};

const normaliseAiCredentials = (
  value: Record<string, unknown>,
  fallback?: AiProviderCredentials,
): AiProviderCredentials | undefined => {
  const credentialsRecord = isRecord(value.credentials) ? value.credentials : undefined;
  const merged = pruneUndefined({
    apiKey:
      toString(credentialsRecord?.apiKey) ??
      toString(value.apiKey) ??
      toString((value as Record<string, unknown>).api_key) ??
      fallback?.apiKey,
    organization:
      toString(credentialsRecord?.organization) ??
      toString(value.organization) ??
      toString((value as Record<string, unknown>).organisation) ??
      fallback?.organization,
    endpoint:
      toString(credentialsRecord?.endpoint) ??
      toString(value.endpoint) ??
      fallback?.endpoint,
  } as AiProviderCredentials);
  if (Object.keys(merged).length === 0) {
    return fallback ? { ...fallback } : undefined;
  }
  return merged;
};

const normaliseAiProvider = (
  value: unknown,
  existing: Map<string, AiProviderConfig>,
): AiProviderConfig | null => {
  if (!isRecord(value)) {
    return null;
  }
  const id = toString(value.id ?? value.provider ?? value.name);
  if (!id) {
    return null;
  }
  const key = id.toLowerCase();
  const fallback = existing.get(key);
  const label = toString(value.label) ?? fallback?.label ?? id;
  const defaultModel =
    toString(value.defaultModel ?? value.model ?? (value as Record<string, unknown>).default_model) ??
    fallback?.defaultModel;
  if (!defaultModel) {
    throw new TypeError(`AI provider "${id}" is missing a default model.`);
  }
  const availableModels =
    toStringArray(value.availableModels ?? value.models ?? (value as Record<string, unknown>).available_models) ??
    fallback?.availableModels ??
    [defaultModel];
  const baseUrl =
    toString(value.baseUrl ?? value.endpoint ?? (value as Record<string, unknown>).base_url) ??
    fallback?.baseUrl;
  const credentials = normaliseAiCredentials(value, fallback?.credentials);
  const enabled = toBoolean(value.enabled);
  const metadata = mergeMetadata(fallback?.metadata, value.metadata);

  const provider: AiProviderConfig = pruneUndefined({
    id,
    label,
    defaultModel,
    availableModels,
    baseUrl,
    credentials,
    enabled: enabled ?? fallback?.enabled,
    metadata,
  });

  provider.apiKey = provider.credentials?.apiKey ?? fallback?.apiKey;
  provider.organization = provider.credentials?.organization ?? fallback?.organization;
  provider.endpoint = provider.credentials?.endpoint ?? provider.baseUrl ?? fallback?.endpoint;

  const inlineApiKey = toString(value.apiKey ?? (value as Record<string, unknown>).api_key);
  if (inlineApiKey !== undefined) {
    provider.apiKey = inlineApiKey;
    provider.credentials = mergeCredentials(provider.credentials, { apiKey: inlineApiKey });
  }
  const inlineOrg = toString(value.organization ?? (value as Record<string, unknown>).organisation);
  if (inlineOrg !== undefined) {
    provider.organization = inlineOrg;
    provider.credentials = mergeCredentials(provider.credentials, { organization: inlineOrg });
  }
  const inlineEndpoint = toString(value.endpoint);
  if (inlineEndpoint !== undefined) {
    provider.endpoint = inlineEndpoint;
    provider.baseUrl = provider.baseUrl ?? inlineEndpoint;
    provider.credentials = mergeCredentials(provider.credentials, { endpoint: inlineEndpoint });
  }

  if (provider.credentials) {
    provider.credentials = pruneUndefined(provider.credentials);
  }

  return provider;
};

const mergeAiProvider = (base: AiProviderConfig | undefined, override: AiProviderConfig): AiProviderConfig => {
  if (!base) {
    return override;
  }
  const credentials = mergeCredentials(base.credentials, override.credentials);
  const metadata = mergeMetadata(base.metadata, override.metadata);
  return pruneUndefined({
    ...base,
    ...override,
    credentials,
    metadata,
    apiKey: override.apiKey ?? base.apiKey,
    organization: override.organization ?? base.organization,
    endpoint: override.endpoint ?? base.endpoint,
  });
};

const normaliseAiProviders = (
  values: RemoteDomainTrackerConfig['aiProviders'],
  defaults: AiProviderConfig[],
): AiProviderConfig[] => {
  const registry = new Map<string, AiProviderConfig>();
  defaults.forEach((provider) => {
    registry.set(provider.id.toLowerCase(), deepClone(provider));
  });
  if (!Array.isArray(values)) {
    return Array.from(registry.values());
  }
  values.forEach((value) => {
    try {
      const normalised = normaliseAiProvider(value, registry);
      if (!normalised) {
        return;
      }
      const key = normalised.id.toLowerCase();
      const merged = mergeAiProvider(registry.get(key), normalised);
      registry.set(key, merged);
    } catch (error) {
      // Ignore invalid AI providers but keep processing the rest.
    }
  });
  return Array.from(registry.values());
};

const mergeTemplates = (
  base: EmailTemplateConfig | undefined,
  override: unknown,
): EmailTemplateConfig | undefined => {
  if (!isRecord(override)) {
    return base ? { ...base } : base;
  }
  const merged: EmailTemplateConfig = { ...(base ?? {}) };
  Object.entries(override).forEach(([key, value]) => {
    const stringValue = toString(value);
    if (stringValue !== undefined) {
      merged[key] = stringValue;
    }
  });
  return merged;
};

const normaliseEmailTransport = (
  value: unknown,
  fallback: EmailTransportConfig,
  inline?: Record<string, unknown>,
): EmailTransportConfig => {
  const base = deepClone(fallback);
  const record = isRecord(value) ? value : {};
  const host = toString(record.host) ?? toString(inline?.smtpHost ?? inline?.smtp_host);
  if (host) {
    base.host = host;
  }
  const portCandidate = record.port ?? inline?.smtpPort ?? inline?.smtp_port;
  const port = toNumber(portCandidate);
  if (port !== undefined) {
    base.port = port;
  }
  const secureCandidate = record.secure ?? inline?.smtpSecure ?? inline?.smtp_secure;
  const secure = toBoolean(secureCandidate);
  if (secure !== undefined) {
    base.secure = secure;
  }
  const authRecord = isRecord(record.auth) ? record.auth : {};
  const authUser = toString(authRecord.user ?? inline?.smtpUser);
  const authPass = toString(authRecord.pass ?? authRecord.password ?? inline?.smtpPassword);
  if (authUser !== undefined || authPass !== undefined) {
    const auth: EmailAuthConfig = {
      user: authUser ?? fallback.auth?.user ?? '',
      pass: authPass ?? fallback.auth?.pass ?? '',
    };
    base.auth = pruneUndefined(auth);
  } else if (fallback.auth) {
    base.auth = deepClone(fallback.auth);
  }
  return base;
};

const normaliseEmailConfig = (
  value: RemoteDomainTrackerConfig['email'],
  fallback: EmailConfig,
): EmailConfig => {
  const base = deepClone(fallback);
  if (!value || !isRecord(value)) {
    return base;
  }
  const provider = toString(value.provider);
  if (provider) {
    base.provider = provider;
  }
  const enabled = toBoolean(value.enabled);
  if (enabled !== undefined) {
    base.enabled = enabled;
  }
  const fromAddress = toString(value.fromAddress ?? value.from_address ?? value.from);
  if (fromAddress) {
    base.fromAddress = fromAddress;
  }
  const replyTo = toString(value.replyTo ?? value.reply_to);
  if (replyTo !== undefined) {
    base.replyTo = replyTo;
  }
  const bcc = toStringArray(value.bcc);
  if (bcc) {
    base.bcc = bcc;
  }
  const templates = mergeTemplates(base.templates, value.templates);
  if (templates) {
    base.templates = templates;
  }
  const testMode = toBoolean(value.testMode ?? value.test_mode);
  if (testMode !== undefined) {
    base.testMode = testMode;
  }
  base.transport = normaliseEmailTransport(value.transport, base.transport, value as Record<string, unknown>);

  const smtpUser =
    toString(value.smtpUser ?? (value as Record<string, unknown>).smtp_user) ??
    base.transport.auth?.user ??
    base.smtpUser;
  if (smtpUser !== undefined) {
    base.smtpUser = smtpUser;
  }
  const smtpPassword =
    toString(value.smtpPassword ?? (value as Record<string, unknown>).smtp_password) ??
    base.transport.auth?.pass ??
    base.smtpPassword;
  if (smtpPassword !== undefined) {
    base.smtpPassword = smtpPassword;
  }
  const metadata = mergeMetadata(base.metadata, value.metadata);
  if (metadata) {
    base.metadata = metadata;
  }
  return base;
};

/**
 * Normalise an arbitrary remote payload into a strongly typed configuration
 * object, applying defaults for any missing optional fields.
 */
export const normaliseConfig = (raw: unknown): DomainTrackerConfig => {
  const remote = isRecord(raw) ? (raw as RemoteDomainTrackerConfig) : {};
  const defaults = deepClone(DEFAULT_CONFIG);
  const registrars = normaliseRegistrars(remote.registrars, defaults.registrars ?? DEFAULT_REGISTRARS);
  const aiProviders = normaliseAiProviders(remote.aiProviders, defaults.aiProviders ?? DEFAULT_AI_PROVIDERS);
  const email = normaliseEmailConfig(remote.email, defaults.email ?? DEFAULT_EMAIL_CONFIG);
  const metadata = mergeMetadata(defaults.metadata, remote.metadata);
  return pruneUndefined({
    registrars,
    aiProviders,
    email,
    metadata,
  });
};

/**
 * Fetch configuration from the provided URL, validating the shape against the
 * audited interfaces and falling back to defaults for missing values.
 */
export const loadRemoteConfig = async (
  url: string,
  options: LoadRemoteConfigOptions = {},
): Promise<DomainTrackerConfig> => {
  const fetchImpl =
    options.fetchImpl ?? (typeof fetch !== 'undefined' ? ((fetch as unknown) as FetchLike) : undefined);
  if (!fetchImpl) {
    throw new Error('No fetch implementation available to load remote configuration.');
  }
  const response = await fetchImpl(url, { ...(options.init ?? {}), signal: options.signal });
  if (!response.ok) {
    throw new Error(`Failed to load remote configuration (${response.status} ${response.statusText}).`);
  }
  const payload = await response.json();
  return normaliseConfig(payload);
};
