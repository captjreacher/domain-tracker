import { z } from 'zod';

export const checkDomainsRequestSchema = z.object({
  keywords: z.array(z.string().trim().min(1, 'Each keyword must be at least one character long.')).min(1, 'Provide at least one keyword.'),
  tlds: z.array(z.string().trim().min(2, 'Each TLD must be at least two characters.')).min(1, 'Provide at least one TLD.'),
  prefixes: z.array(z.string().trim()).optional(),
  suffixes: z.array(z.string().trim()).optional(),
  joiner: z.enum(['', '-', '_']).optional(),
  includeUnavailable: z.boolean().optional().default(true),
  maxResults: z.number().int().min(0).max(1000).optional().default(0),
  registrar: z.string().trim().optional()
});

export const domainAvailabilitySchema = z.object({
  domain: z.string(),
  available: z.boolean(),
  status: z.string(),
  price: z.number().min(0).optional(),
  registrar: z.string().nullable(),
  keyword: z.string(),
  tld: z.string()
});

export const checkDomainsResponseSchema = z.object({
  metadata: z.object({
    totalCandidates: z.number().int().nonnegative(),
    totalReturned: z.number().int().nonnegative(),
    includeUnavailable: z.boolean()
  }),
  results: z.array(domainAvailabilitySchema)
});

export type CheckDomainsRequest = z.infer<typeof checkDomainsRequestSchema>;
export type CheckDomainsResponse = z.infer<typeof checkDomainsResponseSchema>;
export type DomainAvailability = z.infer<typeof domainAvailabilitySchema>;
