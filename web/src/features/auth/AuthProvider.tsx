import React, { PropsWithChildren, useEffect, useMemo, useState } from 'react';
import type { Session, User } from '@supabase/supabase-js';
import { supabaseClient } from '../../lib/supabaseClient';
import { authStore } from '../../lib/authStore';
import { AuthContext, type AuthContextValue } from './authContext';

export const AuthProvider = ({ children }: PropsWithChildren): JSX.Element => {
  const hasSupabaseClient = supabaseClient !== null;
  const [session, setSession] = useState<Session | null>(authStore.getState().session);
  const [user, setUser] = useState<User | null>(authStore.getState().user ?? null);
  const [loading, setLoading] = useState(hasSupabaseClient);

  useEffect(() => {
    if (!supabaseClient) {
      setSession(null);
      setUser(null);
      setLoading(false);
      return;
    }

    let mounted = true;

    supabaseClient.auth.getSession().then(({ data }) => {
      if (!mounted) return;
      setSession(data.session);
      setUser(data.session?.user ?? null);
      authStore.getState().setSession(data.session);
      setLoading(false);
    });

    const {
      data: { subscription },
    } = supabaseClient.auth.onAuthStateChange((_event, nextSession) => {
      setSession(nextSession);
      setUser(nextSession?.user ?? null);
      authStore.getState().setSession(nextSession);
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ session, user, loading, supabaseConfigured: hasSupabaseClient }),
    [hasSupabaseClient, loading, session, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
