export interface SupabaseAuthConfig {
  jwtSecret: string;
  issuer?: string;
  audience?: string;
}

const REQUIRED_ENV_VARS = {
  SUPABASE_JWT_SECRET: 'Supabase JWT secret key',
};

function readEnv(name: string): string | undefined {
  const value = process.env[name];
  return value === undefined || value === '' ? undefined : value;
}

function validateConfig(env: NodeJS.ProcessEnv): SupabaseAuthConfig {
  const missing = Object.keys(REQUIRED_ENV_VARS).filter(
    (key) => !env[key] || env[key]?.length === 0,
  );

  if (missing.length > 0) {
    const details = missing
      .map((key) => `${key} (${REQUIRED_ENV_VARS[key as keyof typeof REQUIRED_ENV_VARS]})`)
      .join(', ');
    throw new Error(`Missing required Supabase auth environment variables: ${details}`);
  }

  const config: SupabaseAuthConfig = {
    jwtSecret: env.SUPABASE_JWT_SECRET as string,
  };

  const issuer = readEnv('SUPABASE_JWT_ISSUER');
  const audience = readEnv('SUPABASE_JWT_AUDIENCE');

  if (issuer) {
    config.issuer = issuer;
  }
  if (audience) {
    config.audience = audience;
  }

  return config;
}

let cachedConfig: SupabaseAuthConfig | null = null;

export function getSupabaseAuthConfig(): SupabaseAuthConfig {
  if (cachedConfig) {
    return cachedConfig;
  }
  cachedConfig = validateConfig(process.env);
  return cachedConfig;
}

export function __resetSupabaseAuthConfigCache(): void {
  cachedConfig = null;
}
