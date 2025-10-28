/**
 * Domain Tracker configuration type definitions.
 *
 * These interfaces were generated from the audited settings payload that the
 * desktop application downloads at runtime. They intentionally mirror the
 * server JSON structure while providing camelCased aliases for consumption in
 * the renderer process.
 */

/** Convenience alias for a JSON object */
export type JsonObject = Record<string, unknown>;

/** Shared shape for objects that expose a toggle. */
export interface ToggleableConfig {
  /** Whether this entry should be exposed to end users. Defaults to `true`. */
  enabled?: boolean;
}

/** Credentials used by registrar integrations. */
export interface RegistrarCredentials {
  apiKey?: string;
  apiUser?: string;
  apiSecret?: string;
  clientIp?: string;
  affiliateId?: string;
  useSandbox?: boolean;
}

/** Core registrar definition. */
export interface RegistrarConfig extends ToggleableConfig {
  /** Human readable display name. */
  name: string;
  /** Search endpoint template using `{domain}` placeholder. */
  searchUrlTemplate: string;
  /** Optional purchase flow template using `{domain}` placeholder. */
  purchaseUrlTemplate?: string;
  /** Optional real-time availability endpoint for API driven checks. */
  availabilityEndpoint?: string;
  /** Credential bundle for API driven registrars. */
  credentials?: RegistrarCredentials;
  /** Optional extra metadata exposed by audited settings. */
  metadata?: JsonObject;
  /**
   * @deprecated Legacy inline API key support. Use `credentials.apiKey` and
   *             persist values securely through the credentials bundle.
   */
  apiKey?: string;
  /**
   * @deprecated Legacy inline API user support. Use `credentials.apiUser`.
   */
  apiUser?: string;
  /**
   * @deprecated Legacy inline API secret support. Use `credentials.apiSecret`.
   */
  apiSecret?: string;
  /**
   * @deprecated Legacy inline client IP support. Use `credentials.clientIp`.
   */
  clientIp?: string;
  /**
   * @deprecated Legacy inline sandbox toggle. Use `credentials.useSandbox`.
   */
  useSandbox?: boolean;
  /**
   * @deprecated Legacy inline affiliate ID. Use `credentials.affiliateId`.
   */
  affiliateId?: string;
}

/** Credential bundle for AI providers. */
export interface AiProviderCredentials {
  apiKey?: string;
  organization?: string;
  endpoint?: string;
}

/** Description of an AI provider the desktop app can use. */
export interface AiProviderConfig extends ToggleableConfig {
  /** Stable identifier used internally (e.g. `openai`). */
  id: string;
  /** Human readable label shown in the UI. */
  label: string;
  /** Default model identifier to use when no override is supplied. */
  defaultModel: string;
  /** List of supported model identifiers for selection menus. */
  availableModels: string[];
  /** Optional REST endpoint override. */
  baseUrl?: string;
  /** Optional headers or provider specific metadata. */
  metadata?: JsonObject;
  /** Credential bundle. */
  credentials?: AiProviderCredentials;
  /**
   * @deprecated Legacy inline API key support. Use `credentials.apiKey`.
   */
  apiKey?: string;
  /**
   * @deprecated Legacy inline organization support. Use
   *             `credentials.organization`.
   */
  organization?: string;
  /**
   * @deprecated Legacy inline endpoint support. Use `credentials.endpoint` or
   *             `baseUrl` depending on provider semantics.
   */
  endpoint?: string;
}

/** Authentication data for SMTP transports. */
export interface EmailAuthConfig {
  user: string;
  pass: string;
}

/** Transport configuration for transactional email. */
export interface EmailTransportConfig {
  host: string;
  port: number;
  secure: boolean;
  auth?: EmailAuthConfig;
}

/** Template related settings for transactional email. */
export interface EmailTemplateConfig {
  availabilityNotification?: string;
  summaryDigest?: string;
  testMessage?: string;
  [templateName: string]: string | undefined;
}

/** Email delivery configuration audited for the desktop client. */
export interface EmailConfig extends ToggleableConfig {
  provider: 'smtp' | 'sendgrid' | 'mailgun' | string;
  fromAddress: string;
  replyTo?: string;
  bcc?: string[];
  transport: EmailTransportConfig;
  templates?: EmailTemplateConfig;
  testMode?: boolean;
  /** Optional provider specific metadata payload. */
  metadata?: JsonObject;
  /**
   * @deprecated Legacy inline SMTP username. Use `transport.auth.user`.
   */
  smtpUser?: string;
  /**
   * @deprecated Legacy inline SMTP password. Use `transport.auth.pass`.
   */
  smtpPassword?: string;
}

/**
 * Root configuration contract used by the renderer.
 */
export interface DomainTrackerConfig {
  registrars: RegistrarConfig[];
  aiProviders: AiProviderConfig[];
  email: EmailConfig;
  /** Additional arbitrary settings preserved for forwards compatibility. */
  metadata?: JsonObject;
}

/** Partial payload shape emitted by remote configuration service. */
export type RemoteDomainTrackerConfig = Partial<DomainTrackerConfig> & {
  registrars?: Array<Partial<RegistrarConfig> & JsonObject>;
  aiProviders?: Array<Partial<AiProviderConfig> & JsonObject>;
  email?: Partial<EmailConfig> & JsonObject;
};
