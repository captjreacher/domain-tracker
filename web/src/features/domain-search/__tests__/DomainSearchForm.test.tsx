import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { DomainSearchForm } from '../DomainSearchForm';
import { useDomainSearch } from '../useDomainSearch';
import { useRegistrarStore } from '../../registrars/store';

jest.mock('../useDomainSearch');
jest.mock('file-saver', () => ({ saveAs: jest.fn() }));
jest.mock('react-hotkeys-hook', () => ({ useHotkeys: jest.fn() }));
jest.mock('../../../lib/env', () => ({
  env: {
    supabaseUrl: '',
    supabaseAnonKey: '',
    stripePublicKey: '',
    apiBaseUrl: 'http://localhost',
  },
}));

const mockUseDomainSearch = useDomainSearch as jest.MockedFunction<typeof useDomainSearch>;

describe('DomainSearchForm', () => {
  let triggerSearch: jest.Mock;
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient();
    triggerSearch = jest.fn().mockResolvedValue({ results: [], query: 'dotcomseekr', total: 0, completedAt: new Date().toISOString() });
    act(() => {
      useRegistrarStore.setState({ selected: ['namecheap'] });
    });
    mockUseDomainSearch.mockReturnValue({
      triggerSearch,
      exportResult: jest.fn().mockResolvedValue(new Blob()),
      isPending: false,
      data: undefined,
      getCachedResult: jest.fn(() => null),
    } as unknown as ReturnType<typeof useDomainSearch>);
  });

  afterEach(() => {
    jest.clearAllMocks();
    act(() => {
      useRegistrarStore.setState({ selected: [] });
    });
    queryClient.clear();
  });

  it('submits a search with the current query and registrars', async () => {
    render(
      <MemoryRouter>
        <QueryClientProvider client={queryClient}>
          <DomainSearchForm />
        </QueryClientProvider>
      </MemoryRouter>,
    );

    fireEvent.change(screen.getByLabelText(/domain keywords/i), { target: { value: 'dotcomseekr' } });
    fireEvent.click(screen.getByRole('button', { name: /search/i }));

    await waitFor(() => {
      expect(triggerSearch).toHaveBeenCalledWith({ query: 'dotcomseekr', registrars: ['namecheap'] });
    });
  });
});
