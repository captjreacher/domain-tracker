import { createClient, SupabaseClient } from '@supabase/supabase-js';

type RawConfigStrings = {
  registrars?: string;
  aiProviders?: string;
  email?: string;
};

export interface RegistrarConfig {
  apiKey: string;
  apiSecret?: string;
  endpoint?: string;
  [key: string]: unknown;
}

export interface RegistrarsConfig {
  defaultRegistrar: string;
  registrars: Record<string, RegistrarConfig>;
}

export interface AiProviderConfig {
  apiKey: string;
  model?: string;
  baseUrl?: string;
  [key: string]: unknown;
}

export interface AiProvidersConfig {
  defaultProvider: string;
  providers: Record<string, AiProviderConfig>;
}

export interface EmailSettings {
  from: string;
  smtpHost: string;
  smtpPort: number;
  username?: string;
  password?: string;
  secure?: boolean;
  [key: string]: unknown;
}

export interface AppConfig {
  registrars: RegistrarsConfig;
  aiProviders: AiProvidersConfig;
  email: EmailSettings;
}

const REQUIRED_KEYS: Array<keyof RawConfigStrings> = ['registrars', 'aiProviders', 'email'];

const REMOTE_KEY_OVERRIDES: Partial<Record<keyof RawConfigStrings, string>> = {
  registrars: process.env.CONFIG_REMOTE_REGISTRARS_KEY,
  aiProviders: process.env.CONFIG_REMOTE_AI_PROVIDERS_KEY,
  email: process.env.CONFIG_REMOTE_EMAIL_KEY,
};

let cachedConfig: AppConfig | null = null;
let loadPromise: Promise<AppConfig> | null = null;
let cachedSupabaseClient: SupabaseClient | null = null;

const PLACEHOLDER_SUPABASE_URLS = new Set([
  'https://your-project.supabase.co',
  'https://project.supabase.co',
  'your-project.supabase.co',
  'project.supabase.co',
]);

const PLACEHOLDER_SUPABASE_KEYS = new Set([
  'supabase-anon-key',
  'your-supabase-anon-key',
  'your-anon-key',
  'anon-key',
]);

const isPlaceholderSupabaseUrl = (value: string | undefined): boolean => {
  if (!value) {
    return false;
  }

  return PLACEHOLDER_SUPABASE_URLS.has(value.trim().toLowerCase());
};

const isPlaceholderSupabaseKey = (value: string | undefined): boolean => {
  if (!value) {
    return false;
  }

  return PLACEHOLDER_SUPABASE_KEYS.has(value.trim().toLowerCase());
};

const REMOTE_TABLE = process.env.CONFIG_REMOTE_TABLE ?? 'configuration';
const REMOTE_KEY_COLUMN = process.env.CONFIG_REMOTE_KEY_COLUMN ?? 'key';
const REMOTE_VALUE_COLUMN = process.env.CONFIG_REMOTE_VALUE_COLUMN ?? 'value';

function getSupabaseClient(): SupabaseClient | null {
  const url = process.env.SUPABASE_URL;
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY ?? process.env.SUPABASE_ANON_KEY;

  if (!url || !key || isPlaceholderSupabaseUrl(url) || isPlaceholderSupabaseKey(key)) {
    return null;
  }

  if (!cachedSupabaseClient) {
    cachedSupabaseClient = createClient(url, key, {
      auth: { persistSession: false },
    });
  }

  return cachedSupabaseClient;
}

function parseJson<T>(value: string, key: keyof RawConfigStrings): T {
  try {
    return JSON.parse(value) as T;
  } catch (error) {
    throw new Error(`Configuration section "${String(key)}" is not valid JSON: ${(error as Error).message}`);
  }
}

function readConfigFromEnv(): RawConfigStrings {
  return {
    registrars: process.env.REGISTRARS_CONFIG,
    aiProviders: process.env.AI_PROVIDERS_CONFIG,
    email: process.env.EMAIL_CONFIG,
  };
}

async function readConfigFromRemote(keys: Array<keyof RawConfigStrings>): Promise<RawConfigStrings> {
  if (keys.length === 0) {
    return {};
  }

  const client = getSupabaseClient();

  if (!client) {
    return {};
  }

  type RemoteRow = Record<string, unknown>;
  const remoteKeys = keys.map((key) => REMOTE_KEY_OVERRIDES[key] ?? key);

  const { data, error } = await client
    .from(REMOTE_TABLE as string)
    .select(`${REMOTE_KEY_COLUMN}, ${REMOTE_VALUE_COLUMN}`)
    .in(REMOTE_KEY_COLUMN, remoteKeys);

  if (error) {
    throw new Error(`Failed to load remote configuration: ${error.message}`);
  }

  const result: RawConfigStrings = {};
  const keyMap = new Map(remoteKeys.map((remoteKey, index) => [remoteKey, keys[index]]));

  const rows: RemoteRow[] = Array.isArray(data) ? ((data as unknown) as RemoteRow[]) : [];

  for (const row of rows) {
    const remoteKeyValue = row[REMOTE_KEY_COLUMN];
    if (typeof remoteKeyValue !== 'string') {
      continue;
    }

    const remoteKey = remoteKeyValue;
    const targetKey = keyMap.get(remoteKey);

    if (!targetKey) {
      continue;
    }

    const rawValue = row[REMOTE_VALUE_COLUMN];
    if (typeof rawValue === 'string' && rawValue.length > 0) {
      result[targetKey] = rawValue;
    }
  }

  return result;
}

function validateRegistrars(config: RegistrarsConfig): void {
  if (!config.defaultRegistrar) {
    throw new Error('Registrars configuration must include a "defaultRegistrar" value.');
  }

  if (!config.registrars || Object.keys(config.registrars).length === 0) {
    throw new Error('Registrars configuration must include at least one registrar entry.');
  }

  if (!config.registrars[config.defaultRegistrar]) {
    throw new Error(`Default registrar "${config.defaultRegistrar}" is not defined in registrars configuration.`);
  }

  for (const [name, registrar] of Object.entries(config.registrars)) {
    if (!registrar.apiKey) {
      throw new Error(`Registrar "${name}" is missing required property "apiKey".`);
    }
  }
}

function validateAiProviders(config: AiProvidersConfig): void {
  if (!config.defaultProvider) {
    throw new Error('AI providers configuration must include a "defaultProvider" value.');
  }

  if (!config.providers || Object.keys(config.providers).length === 0) {
    throw new Error('AI providers configuration must include at least one provider entry.');
  }

  if (!config.providers[config.defaultProvider]) {
    throw new Error(`Default AI provider "${config.defaultProvider}" is not defined in providers configuration.`);
  }

  for (const [name, provider] of Object.entries(config.providers)) {
    if (!provider.apiKey) {
      throw new Error(`AI provider "${name}" is missing required property "apiKey".`);
    }
  }
}

function validateEmail(config: EmailSettings): void {
  if (!config.from) {
    throw new Error('Email configuration must include a "from" address.');
  }

  if (!config.smtpHost) {
    throw new Error('Email configuration must include an "smtpHost" value.');
  }

  if (typeof config.smtpPort !== 'number' || Number.isNaN(config.smtpPort)) {
    throw new Error('Email configuration must include a numeric "smtpPort" value.');
  }
}

function buildConfig(raw: RawConfigStrings): AppConfig {
  for (const key of REQUIRED_KEYS) {
    if (!raw[key]) {
      throw new Error(`Missing required configuration section "${String(key)}".`);
    }
  }

  const registrars = parseJson<RegistrarsConfig>(raw.registrars!, 'registrars');
  const aiProviders = parseJson<AiProvidersConfig>(raw.aiProviders!, 'aiProviders');
  const email = parseJson<EmailSettings>(raw.email!, 'email');

  validateRegistrars(registrars);
  validateAiProviders(aiProviders);
  validateEmail(email);

  return {
    registrars,
    aiProviders,
    email,
  };
}

async function loadConfigInternal(): Promise<AppConfig> {
  const envConfig = readConfigFromEnv();
  const missingKeys = REQUIRED_KEYS.filter((key) => !envConfig[key]);

  const remoteConfig = await readConfigFromRemote(missingKeys);
  const merged: RawConfigStrings = { ...envConfig, ...remoteConfig };

  return buildConfig(merged);
}

export async function loadConfig(forceReload = false): Promise<AppConfig> {
  if (cachedConfig && !forceReload) {
    return cachedConfig;
  }

  if (loadPromise && !forceReload) {
    return loadPromise;
  }

  loadPromise = loadConfigInternal();

  try {
    const config = await loadPromise;
    cachedConfig = config;
    return config;
  } finally {
    loadPromise = null;
  }
}

export async function getRegistrarsConfig(): Promise<RegistrarsConfig> {
  const config = await loadConfig();
  return config.registrars;
}

export async function getRegistrarConfig(name?: string): Promise<RegistrarConfig> {
  const { defaultRegistrar, registrars } = await getRegistrarsConfig();
  const target = name ?? defaultRegistrar;
  const registrar = registrars[target];

  if (!registrar) {
    throw new Error(`Registrar configuration for "${target}" was not found.`);
  }

  return registrar;
}

export async function getAiProvidersConfig(): Promise<AiProvidersConfig> {
  const config = await loadConfig();
  return config.aiProviders;
}

export async function getAiProviderConfig(name?: string): Promise<AiProviderConfig> {
  const { defaultProvider, providers } = await getAiProvidersConfig();
  const target = name ?? defaultProvider;
  const provider = providers[target];

  if (!provider) {
    throw new Error(`AI provider configuration for "${target}" was not found.`);
  }

  return provider;
}

export async function getEmailSettings(): Promise<EmailSettings> {
  const config = await loadConfig();
  return config.email;
}

export function resetConfigCache(): void {
  cachedConfig = null;
  loadPromise = null;
}
