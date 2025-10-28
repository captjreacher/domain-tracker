import { jest } from '@jest/globals';
import fs from 'fs';
import os from 'os';
import path from 'path';
import { loadConfig, saveConfig, DEFAULT_CONFIG } from '../src/services/configUtils.js';

describe('config utils', () => {
  let tempDir;
  let configPath;

  beforeEach(() => {
    tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'config-tests-'));
    configPath = path.join(tempDir, 'config.json');
  });

  afterEach(() => {
    jest.restoreAllMocks();
    if (fs.existsSync(tempDir)) {
      fs.rmSync(tempDir, { recursive: true, force: true });
    }
  });

  test('loadConfig creates default when missing', () => {
    const [config, message] = loadConfig({ path: configPath });
    expect(config).toEqual(DEFAULT_CONFIG);
    expect(message).toContain('Warning: Config file not found');
    expect(fs.existsSync(configPath)).toBe(true);
  });

  test('loadConfig reads valid file', () => {
    const custom = {
      user_preferences: {
        ...DEFAULT_CONFIG.user_preferences,
        default_tlds_preset: 'io,ai',
        default_num_domains_limit: 5
      },
      registrars: DEFAULT_CONFIG.registrars,
      tlds_presets: ['io,ai', 'com,net'],
      num_domains_presets: [{ label: 'Top 5', value: 5 }],
      faqs: DEFAULT_CONFIG.faqs,
      license_key: '',
      user_role: 'admin'
    };
    fs.writeFileSync(configPath, JSON.stringify(custom, null, 2));
    const [config, message] = loadConfig({ path: configPath });
    expect(message).toBeNull();
    expect(config.user_preferences.default_tlds_preset).toBe('io,ai');
    expect(config.user_preferences.default_num_domains_limit).toBe(5);
  });

  test('loadConfig handles invalid json', () => {
    fs.writeFileSync(configPath, "{'invalid_json': ");
    const spy = jest.spyOn(console, 'error').mockImplementation(() => {});
    const [config, message] = loadConfig({ path: configPath });
    expect(config).toEqual(DEFAULT_CONFIG);
    expect(message).toContain('Error: Could not decode JSON');
    expect(spy).toHaveBeenCalled();
  });

  test('loadConfig fills missing keys', () => {
    const partial = {
      user_preferences: { default_tlds_preset: 'dev,app', default_num_domains_limit: 7 }
    };
    fs.writeFileSync(configPath, JSON.stringify(partial, null, 2));
    const [config, message] = loadConfig({ path: configPath });
    expect(config.user_preferences.default_tlds_preset).toBe('dev,app');
    expect(config.user_preferences.default_num_domains_limit).toBe(7);
    expect(config.registrars).toEqual(DEFAULT_CONFIG.registrars);
    expect(message).toContain("Warning: Key 'tlds_presets' missing");
    expect(message).toContain('Config updated with default values');
  });

  test('saveConfig writes data', () => {
    const payload = { setting1: 'value1', numbers: [1, 2, 3] };
    saveConfig(payload, { path: configPath });
    const loaded = JSON.parse(fs.readFileSync(configPath, 'utf-8'));
    expect(loaded).toEqual(payload);
  });

  test('loadConfig after default creation returns without warnings', () => {
    const [, initialMessage] = loadConfig({ path: configPath });
    expect(initialMessage).toContain('Warning: Config file not found');
    const [config, message] = loadConfig({ path: configPath });
    expect(config).toEqual(DEFAULT_CONFIG);
    expect(message).toBeNull();
  });

  test('environment variables override credentials', () => {
    process.env.NAMECHEAP_API_KEY = 'env-key';
    try {
      const [config] = loadConfig({ path: configPath });
      const namecheap = config.registrars.find((item) => item.name === 'Namecheap API');
      expect(namecheap.api_key).toBe('env-key');
      expect(config.user_preferences.namecheap_api_key).toBe('env-key');
    } finally {
      delete process.env.NAMECHEAP_API_KEY;
    }
  });
});
