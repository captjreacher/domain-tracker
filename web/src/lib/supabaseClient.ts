import { createClient } from '@supabase/supabase-js';
import { env } from './env';

const shouldPersistSession = typeof window !== 'undefined';

export const supabaseClient = createClient(env.supabaseUrl, env.supabaseAnonKey, {
  auth: {
    persistSession: shouldPersistSession,
    autoRefreshToken: shouldPersistSession,
  },
});
