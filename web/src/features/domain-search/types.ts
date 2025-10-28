export type DomainAvailability = 'available' | 'registered' | 'unknown' | 'error';

export type DomainResult = {
  id: string;
  domain: string;
  registrar: string;
  price?: number;
  currency?: string;
  status: DomainAvailability;
  expiresAt?: string;
  updatedAt?: string;
  notes?: string;
  contactEmail?: string;
  registrant?: string;
  tld?: string;
  link?: string;
};

export type DomainSearchResponse = {
  query: string;
  results: DomainResult[];
  total: number;
  completedAt: string;
};

export type DomainSearchPayload = {
  query: string;
  registrars: string[];
};
