// Repository aggregation and types (lightweight, JS-only)

/**
 * ConfigRepository defines the minimal interface used by the API layer
 * so we can swap persistence (file → Postgres/Neon) without touching
 * the route/business logic.
 */
export class ConfigRepository {
  // eslint-disable-next-line class-methods-use-this
  async getAppConfig() {
    throw new Error('Not implemented');
  }

  // eslint-disable-next-line class-methods-use-this
  async saveAppConfig(_config) {
    throw new Error('Not implemented');
  }
}

/**
 * FileConfigRepository: wraps existing load/save functions so the rest of
 * the codebase can begin depending on the repository shape immediately.
 */
export class FileConfigRepository extends ConfigRepository {
  constructor({ loadConfig, saveConfig, configPath = 'config.json' }) {
    super();
    this._loadConfig = loadConfig;
    this._saveConfig = saveConfig;
    this._configPath = configPath;
  }

  async getAppConfig() {
    return this._loadConfig({ path: this._configPath });
  }

  async saveAppConfig(config) {
    return this._saveConfig(config, { path: this._configPath });
  }
}


