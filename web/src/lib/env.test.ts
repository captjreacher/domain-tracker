import type { RawEnv } from './env';

describe('env', () => {
  const setEnv = (env?: Partial<RawEnv>) => {
    (globalThis as { __ENV__?: Partial<RawEnv> }).__ENV__ = env;
  };

  const loadEnvModule = async () => {
    jest.resetModules();
    return await import('./env');
  };

  afterEach(() => {
    delete (globalThis as { __ENV__?: Partial<RawEnv> }).__ENV__;
    jest.resetModules();
  });

  it('marks Supabase as unconfigured when values are missing', async () => {
    setEnv({});
    const { env } = await loadEnvModule();
    expect(env.supabaseUrl).toBe('');
    expect(env.supabaseAnonKey).toBe('');
    expect(env.isSupabaseConfigured).toBe(false);
  });

  it('ignores placeholder Supabase URL and keys', async () => {
    setEnv({
      VITE_SUPABASE_URL: 'https://your-project.supabase.co',
      VITE_SUPABASE_ANON_KEY: 'supabase-anon-key',
    });

    const { env } = await loadEnvModule();

    expect(env.supabaseUrl).toBe('');
    expect(env.supabaseAnonKey).toBe('');
    expect(env.isSupabaseConfigured).toBe(false);
  });

  it('returns trimmed values when Supabase is configured', async () => {
    setEnv({
      VITE_SUPABASE_URL: ' https://real-project.supabase.co ',
      VITE_SUPABASE_ANON_KEY: ' real-anon-key ',
    });

    const { env } = await loadEnvModule();

    expect(env.supabaseUrl).toBe('https://real-project.supabase.co');
    expect(env.supabaseAnonKey).toBe('real-anon-key');
    expect(env.isSupabaseConfigured).toBe(true);
  });
});
