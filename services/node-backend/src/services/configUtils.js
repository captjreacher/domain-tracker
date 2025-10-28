import fs from 'fs';
import path from 'path';

export const SECRETS_FILE_PATH = 'secrets.json';

export const DEFAULT_CONFIG = {
  registrars: [
    {
      name: 'Default Mock',
      search_url_template: 'https://api.example.com/search?domain={domain}',
      purchase_url_template: 'https://api.example.com/buy?domain={domain}'
    },
    {
      name: 'Namecheap API',
      api_key: '',
      api_user: '',
      client_ip: '',
      use_sandbox: true,
      affiliate_id: '',
      search_url_template: 'https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}',
      purchase_url_template: 'https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}&action=addtocart'
    },
    {
      name: 'GoDaddy',
      search_url_template: 'https://www.godaddy.com/domainsearch/find?domainToCheck={domain}',
      purchase_url_template: 'https://www.godaddy.com/domainsearch/buy?domainToCheck={domain}'
    }
  ],
  tlds_presets: ['com,net,org'],
  num_domains_presets: [{ label: '10 (Max)', value: 10 }],
  faqs: [{ question: 'Default Q', answer: 'Default A' }],
  license_key: '',
  user_role: 'user',
  user_preferences: {
    default_tlds_preset: 'com,net,org',
    default_num_domains_limit: 10,
    demo_account: false
  }
};

function deepCopy(obj) {
  return JSON.parse(JSON.stringify(obj));
}

export function applyExternalCredentials(configData) {
  const copy = configData;
  let secrets = {};
  try {
    if (fs.existsSync(SECRETS_FILE_PATH)) {
      const raw = fs.readFileSync(SECRETS_FILE_PATH, 'utf-8');
      secrets = JSON.parse(raw);
    }
  } catch (error) {
    console.error('configUtils.applyExternalCredentials - Error reading secrets file:', error);
    secrets = {};
  }

  const keyMap = {
    api_key: ['NAMECHEAP_API_KEY', 'namecheap_api_key'],
    api_user: ['NAMECHEAP_API_USERNAME', 'namecheap_api_username'],
    client_ip: ['NAMECHEAP_CLIENT_IP', 'namecheap_client_ip'],
    use_sandbox: ['NAMECHEAP_USE_SANDBOX', 'namecheap_use_sandbox'],
    affiliate_id: ['NAMECHEAP_AFFILIATE_ID', 'namecheap_affiliate_id']
  };

  const registrarList = copy.registrars ?? [];
  for (const registrar of registrarList) {
    if (registrar.name !== 'Namecheap API') {
      continue;
    }
    for (const [key, [envVar, secretKey]] of Object.entries(keyMap)) {
      let value = process.env[envVar];
      if (value === undefined) {
        value = secrets[secretKey];
      }
      if (value !== undefined) {
        if (key === 'use_sandbox' && typeof value !== 'boolean') {
          value = String(value).toLowerCase() === 'true' || value === '1';
        }
        registrar[key] = value;
      }
    }
  }

  const userPrefs = copy.user_preferences ?? {};
  const prefMap = {
    namecheap_api_key: ['NAMECHEAP_API_KEY', 'namecheap_api_key'],
    namecheap_api_username: ['NAMECHEAP_API_USERNAME', 'namecheap_api_username'],
    namecheap_client_ip: ['NAMECHEAP_CLIENT_IP', 'namecheap_client_ip'],
    namecheap_use_sandbox: ['NAMECHEAP_USE_SANDBOX', 'namecheap_use_sandbox'],
    namecheap_affiliate_id: ['NAMECHEAP_AFFILIATE_ID', 'namecheap_affiliate_id']
  };

  for (const [prefKey, [envVar, secretKey]] of Object.entries(prefMap)) {
    let value = process.env[envVar];
    if (value === undefined) {
      value = secrets[secretKey];
    }
    if (value !== undefined) {
      if (prefKey === 'namecheap_use_sandbox' && typeof value !== 'boolean') {
        value = String(value).toLowerCase() === 'true' || value === '1';
      }
      userPrefs[prefKey] = value;
    }
  }
  copy.user_preferences = userPrefs;
  return copy;
}

export function saveConfig(configData, { path: configPath = 'config.json' } = {}) {
  const absolutePath = path.resolve(configPath);
  const dir = path.dirname(absolutePath);
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }
  fs.writeFileSync(absolutePath, JSON.stringify(configData, null, 2));
}

export function loadConfig({ path: configPath = 'config.json' } = {}) {
  const absolutePath = path.resolve(configPath);
  let statusMessage = null;
  try {
    if (!fs.existsSync(configPath)) {
      statusMessage = `Warning: Config file not found at ${absolutePath}. Creating with default settings.`;
      const defaults = applyExternalCredentials(deepCopy(DEFAULT_CONFIG));
      saveConfig(defaults, { path: configPath });
      return [defaults, statusMessage];
    }

    let rawContent = '';
    try {
      rawContent = fs.readFileSync(configPath, 'utf-8');
    } catch (error) {
      console.error('configUtils.loadConfig - Error reading config file:', error);
      throw error;
    }

    let configData;
    try {
      configData = JSON.parse(rawContent);
    } catch (error) {
      console.error('configUtils.loadConfig - Could not decode JSON:', error);
      const defaults = applyExternalCredentials(deepCopy(DEFAULT_CONFIG));
      statusMessage = `Error: Could not decode JSON at ${absolutePath}. Config reset to defaults.`;
      return [defaults, statusMessage];
    }

    const messages = [];
    for (const [key, defaultValue] of Object.entries(DEFAULT_CONFIG)) {
      if (!(key in configData)) {
        configData[key] = deepCopy(defaultValue);
        messages.push(`Warning: Key '${key}' missing in config.json. Using default value.`);
      }
    }
    if (messages.length > 0) {
      messages.push('Config updated with default values for missing top-level keys.');
    }

    if (configData.user_preferences && typeof configData.user_preferences === 'object') {
      const defaults = DEFAULT_CONFIG.user_preferences;
      for (const [prefKey, prefValue] of Object.entries(defaults)) {
        if (!(prefKey in configData.user_preferences)) {
          configData.user_preferences[prefKey] = prefValue;
          messages.push(`Warning: User preference key '${prefKey}' missing. Using default.`);
        }
      }
    } else {
      configData.user_preferences = deepCopy(DEFAULT_CONFIG.user_preferences);
      messages.push('Warning: User preference key set missing. Using defaults.');
    }

    if (messages.length > 0) {
      statusMessage = `${messages.join(' ')}`.trim();
    }

    return [configData, statusMessage];
  } catch (error) {
    console.error('configUtils.loadConfig - Unexpected error:', error);
    const defaults = applyExternalCredentials(deepCopy(DEFAULT_CONFIG));
    const fallbackMsg = 'Error: Unexpected issue loading config. Defaults returned.';
    return [defaults, fallbackMsg];
  }
}

export default {
  loadConfig,
  saveConfig,
  applyExternalCredentials,
  DEFAULT_CONFIG
};
