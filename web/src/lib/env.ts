export type RawEnv = {
  VITE_SUPABASE_URL?: string;
  VITE_SUPABASE_ANON_KEY?: string;
  VITE_API_BASE_URL?: string;
  VITE_STRIPE_PUBLIC_KEY?: string;
};

const rawEnv: RawEnv =
  typeof import.meta !== 'undefined' && import.meta.env
    ? (import.meta.env as RawEnv)
    : (globalThis as unknown as { __ENV__?: RawEnv }).__ENV__ ?? {};

const fallback = {
  VITE_SUPABASE_URL: '',
  VITE_SUPABASE_ANON_KEY: '',
  VITE_API_BASE_URL: 'http://localhost:8000',
  VITE_STRIPE_PUBLIC_KEY: '',
} satisfies Required<RawEnv>;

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

const sanitizeSupabaseUrl = (value: string): string => {
  const trimmed = value.trim();
  if (!trimmed) {
    return '';
  }

  const normalized = trimmed.toLowerCase();
  if (PLACEHOLDER_SUPABASE_URLS.has(normalized)) {
    return '';
  }

  return trimmed;
};

const sanitizeSupabaseAnonKey = (value: string): string => {
  const trimmed = value.trim();
  if (!trimmed) {
    return '';
  }

  if (PLACEHOLDER_SUPABASE_KEYS.has(trimmed.toLowerCase())) {
    return '';
  }

  return trimmed;
};

const resolveEnvValue = <K extends keyof RawEnv>(key: K): string => {
  const value = rawEnv[key];
  if (value && typeof value === 'string') {
    return value;
  }
  return fallback[key] ?? '';
};

const resolvedEnv = {
  supabaseUrl: sanitizeSupabaseUrl(resolveEnvValue('VITE_SUPABASE_URL')),
  supabaseAnonKey: sanitizeSupabaseAnonKey(resolveEnvValue('VITE_SUPABASE_ANON_KEY')),
  apiBaseUrl: resolveEnvValue('VITE_API_BASE_URL').trim() || fallback.VITE_API_BASE_URL,
  stripePublicKey: resolveEnvValue('VITE_STRIPE_PUBLIC_KEY').trim(),
} as const;

export const env = {
  ...resolvedEnv,
  isSupabaseConfigured:
    resolvedEnv.supabaseUrl.trim().length > 0 && resolvedEnv.supabaseAnonKey.trim().length > 0,
} as const;
