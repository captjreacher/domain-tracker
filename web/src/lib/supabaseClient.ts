import { createClient, type SupabaseClient } from '@supabase/supabase-js';
import { env } from './env';

const shouldPersistSession = typeof window !== 'undefined';

let client: SupabaseClient | null = null;

if (env.isSupabaseConfigured) {
  client = createClient(env.supabaseUrl, env.supabaseAnonKey, {
    auth: {
      persistSession: shouldPersistSession,
      autoRefreshToken: shouldPersistSession,
    },
  });
} else if (typeof console !== 'undefined' && typeof console.warn === 'function') {
  console.warn(
    'Supabase credentials are not configured. Set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY to enable authentication. Placeholder values such as https://your-project.supabase.co are ignored.',
  );
}

export const supabaseClient = client;
