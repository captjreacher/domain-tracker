import { createClient } from '@supabase/supabase-js';

export const MAX_ROLE_LEVEL = 5;

export class SupabaseUserManager {
  constructor(url, anonKey, client) {
    this.client = client ?? createClient(url, anonKey);
  }

  async signUp(email, password, roleLevel = 1) {
    if (roleLevel < 1 || roleLevel > MAX_ROLE_LEVEL) {
      throw new Error(`role_level must be between 1 and ${MAX_ROLE_LEVEL}`);
    }
    const result = await this.client.auth.signUp({ email, password });
    const user = result?.user;
    if (user?.id) {
      await this.client.from('profiles').upsert({ id: user.id, role_level: roleLevel });
    }
    return result;
  }

  async signIn(email, password) {
    return this.client.auth.signInWithPassword({ email, password });
  }

  async getProfile(userId) {
    const response = await this.client.from('profiles').select('*').eq('id', userId).single();
    return response?.data ?? {};
  }

  async updatePreferences(userId, preferences) {
    const data = { user_id: userId, ...preferences };
    return this.client.from('preferences').upsert(data);
  }

  async getPreferences(userId) {
    const response = await this.client.from('preferences').select('*').eq('user_id', userId).single();
    return response?.data ?? {};
  }

  async hasMinRole(userId, minimumLevel) {
    const profile = await this.getProfile(userId);
    return (profile?.role_level ?? 0) >= minimumLevel;
  }
}

export default {
  SupabaseUserManager,
  MAX_ROLE_LEVEL
};
