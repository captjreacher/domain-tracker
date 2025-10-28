import fs from 'fs';
import path from 'path';

export interface RegistrarConfig {
  name?: string;
  [key: string]: unknown;
}

export interface AppConfig {
  registrars?: RegistrarConfig[];
}

export interface RegistrarAccess {
  values: string[];
  state: 'normal' | 'disabled';
  defaultValue: string;
}

let cachedConfig: AppConfig | null = null;

export function loadAppConfig(): AppConfig {
  if (cachedConfig !== null) {
    return cachedConfig;
  }

  const configPath = process.env.APP_CONFIG_PATH
    ? path.resolve(process.env.APP_CONFIG_PATH)
    : path.join(process.cwd(), 'config.json');

  const fileContents = fs.readFileSync(configPath, 'utf8');
  cachedConfig = JSON.parse(fileContents) as AppConfig;
  return cachedConfig;
}

export function determineRegistrarAccess(
  role: 'admin' | 'user',
  config: AppConfig,
): RegistrarAccess {
  const registrarNames = (config.registrars ?? [])
    .map((registrar) => registrar?.name)
    .filter((name): name is string => Boolean(name && name.trim().length > 0));

  let effectiveNames: string[] = registrarNames;

  if (effectiveNames.length === 0) {
    effectiveNames = ['Default Mock', 'Namecheap API'];
  } else if (!effectiveNames.includes('Namecheap API')) {
    effectiveNames = [...effectiveNames, 'Namecheap API'];
  }

  const defaultRegistrar = effectiveNames[0];

  if (role === 'admin') {
    return {
      values: effectiveNames,
      state: 'normal',
      defaultValue: defaultRegistrar,
    };
  }

  return {
    values: [defaultRegistrar],
    state: 'disabled',
    defaultValue: defaultRegistrar,
  };
}

export function __resetAppConfigCache(): void {
  cachedConfig = null;
}
