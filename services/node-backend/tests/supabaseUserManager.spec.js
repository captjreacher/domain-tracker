import { jest } from '@jest/globals';
import { SupabaseUserManager } from '../src/services/supabaseUserManager.js';

describe('SupabaseUserManager', () => {
  test('signUp rejects invalid role level', async () => {
    const client = {
      auth: { signUp: jest.fn(), signInWithPassword: jest.fn() },
      from: jest.fn()
    };
    const manager = new SupabaseUserManager('http://example.com', 'key', client);
    await expect(manager.signUp('user@example.com', 'pw', 6)).rejects.toThrow('role_level must be between');
  });

  test('signIn and profile flow delegates to client', async () => {
    const auth = {
      signUp: jest.fn().mockResolvedValue({ user: { id: '123' } }),
      signInWithPassword: jest.fn().mockResolvedValue({})
    };

    const profileSelect = {
      eq: jest.fn().mockReturnThis(),
      single: jest.fn().mockResolvedValue({ data: { id: '123', role_level: 2 } })
    };
    const profilesTable = {
      select: jest.fn().mockReturnValue(profileSelect),
      upsert: jest.fn().mockResolvedValue({})
    };

    const preferencesSelect = {
      eq: jest.fn().mockReturnThis(),
      single: jest.fn().mockResolvedValue({ data: { theme: 'dark' } })
    };
    const preferencesTable = {
      select: jest.fn().mockReturnValue(preferencesSelect),
      upsert: jest.fn().mockResolvedValue({})
    };

    const client = {
      auth,
      from: jest.fn((table) => {
        if (table === 'profiles') return profilesTable;
        if (table === 'preferences') return preferencesTable;
        throw new Error(`Unexpected table ${table}`);
      })
    };

    const manager = new SupabaseUserManager('http://example.com', 'anon', client);

    await manager.signIn('user@example.com', 'pw');
    expect(auth.signInWithPassword).toHaveBeenCalledWith({ email: 'user@example.com', password: 'pw' });

    await manager.signUp('user@example.com', 'pw', 2);
    expect(profilesTable.upsert).toHaveBeenCalledWith({ id: '123', role_level: 2 });

    const profile = await manager.getProfile('123');
    expect(profile.role_level).toBe(2);

    await manager.updatePreferences('123', { theme: 'dark' });
    expect(preferencesTable.upsert).toHaveBeenCalledWith({ user_id: '123', theme: 'dark' });

    const hasLowRole = await manager.hasMinRole('123', 1);
    const hasHighRole = await manager.hasMinRole('123', 3);
    expect(hasLowRole).toBe(true);
    expect(hasHighRole).toBe(false);
  });
});
