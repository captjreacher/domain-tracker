import { render, screen } from '@testing-library/react';
import { RequireAuth } from '../RequireAuth';
import type { Session, User } from '@supabase/supabase-js';
import { useAuthContext } from '../useAuthContext';
import type { AuthContextValue } from '../authContext';

jest.mock('../useAuthContext', () => ({
  useAuthContext: jest.fn(),
}));
jest.mock('../components/AuthDialog', () => ({
  AuthDialog: () => <div data-testid="auth-dialog">auth dialog</div>,
}));
jest.mock('../components/MissingSupabaseConfig', () => ({
  MissingSupabaseConfig: () => <div data-testid="missing-supabase">missing supabase config</div>,
}));

const mockUseAuthContext = useAuthContext as jest.MockedFunction<typeof useAuthContext>;

describe('RequireAuth', () => {
  it('renders the auth dialog when no session is present', () => {
    const context: AuthContextValue = {
      session: null,
      user: null,
      loading: false,
      supabaseConfigured: true,
    };
    mockUseAuthContext.mockReturnValue(context);

    render(
      <RequireAuth>
        <div>Protected</div>
      </RequireAuth>,
    );

    expect(screen.getByTestId('auth-dialog')).toBeInTheDocument();
  });

  it('renders children when a session exists', () => {
    const session = { user: { id: '1' } } as unknown as Session;
    const user = { id: '1' } as unknown as User;
    const context: AuthContextValue = {
      session,
      user,
      loading: false,
      supabaseConfigured: true,
    };
    mockUseAuthContext.mockReturnValue(context);

    render(
      <RequireAuth>
        <div>Protected</div>
      </RequireAuth>,
    );

    expect(screen.getByText('Protected')).toBeInTheDocument();
  });

  it('renders a configuration helper when Supabase credentials are missing', () => {
    const context: AuthContextValue = {
      session: null,
      user: null,
      loading: false,
      supabaseConfigured: false,
    };
    mockUseAuthContext.mockReturnValue(context);

    render(
      <RequireAuth>
        <div>Protected</div>
      </RequireAuth>,
    );

    expect(screen.getByTestId('missing-supabase')).toBeInTheDocument();
  });
});
