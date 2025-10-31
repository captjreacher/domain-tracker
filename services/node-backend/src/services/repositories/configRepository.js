// Config repository implementations (file-backed now, Neon later)

import { FileConfigRepository } from './index.js';
import { loadConfig, saveConfig } from '../configUtils.js';

/**
 * Factory returning the active ConfigRepository. For now, we return the
 * file-backed repository to avoid behavior changes. Once Neon is ready,
 * we will switch based on env (e.g., PERSISTENCE=neon, DATABASE_URL set).
 */
export function getConfigRepository() {
  return new FileConfigRepository({ loadConfig, saveConfig, configPath: 'config.json' });
}


