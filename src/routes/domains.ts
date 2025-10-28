import type { FastifyPluginAsync } from 'fastify';
import { type ZodTypeProvider } from 'fastify-type-provider-zod';
import {
  checkDomainsRequestSchema,
  checkDomainsResponseSchema,
  type CheckDomainsRequest,
  type DomainAvailability
} from '../validation/domains';

const normalizeList = (values: string[] | undefined): string[] => {
  if (!values || values.length === 0) {
    return [''];
  }

  const cleaned = values
    .map((value) => value.trim())
    .filter((value) => value.length > 0);

  return cleaned.length > 0 ? cleaned : [''];
};

const deterministicAvailability = (domain: string): boolean => {
  let hash = 0;
  for (const char of domain) {
    hash = (hash + char.charCodeAt(0)) % 9973;
  }
  return hash % 3 !== 0;
};

const buildDomain = (prefix: string, keyword: string, suffix: string, joiner: string, tld: string): string => {
  const segments: string[] = [];
  if (prefix) {
    segments.push(prefix);
  }
  segments.push(keyword);
  if (suffix) {
    segments.push(suffix);
  }
  const base = segments.join(joiner);
  return `${base}.${tld}`;
};

const generateDomainAvailability = (payload: CheckDomainsRequest) => {
  const prefixes = normalizeList(payload.prefixes);
  const suffixes = normalizeList(payload.suffixes);
  const keywords = payload.keywords.map((keyword) => keyword.trim());
  const tlds = payload.tlds.map((tld) => tld.trim());
  const joiner = payload.joiner ?? '';
  const includeUnavailable = payload.includeUnavailable ?? true;
  const maxResults = payload.maxResults ?? 0;

  const results: DomainAvailability[] = [];
  let totalCandidates = 0;

  outer: for (const keyword of keywords) {
    for (const tld of tlds) {
      for (const prefix of prefixes) {
        for (const suffix of suffixes) {
          const domain = buildDomain(prefix, keyword, suffix, joiner, tld);
          totalCandidates += 1;
          const available = deterministicAvailability(domain);

          if (!includeUnavailable && !available) {
            if (maxResults && results.length >= maxResults) {
              break outer;
            }
            continue;
          }

          const price = Number((Math.max(domain.length * 0.85, 1) + (available ? 5 : 0)).toFixed(2));

          results.push({
            domain,
            available,
            status: available ? 'Available' : 'Taken',
            price,
            registrar: payload.registrar ?? null,
            keyword,
            tld
          });

          if (maxResults && results.length >= maxResults) {
            break outer;
          }
        }
      }
    }
  }

  return {
    totalCandidates,
    results,
    includeUnavailable
  };
};

const domainsRoutes: FastifyPluginAsync = async (fastify) => {
  const app = fastify.withTypeProvider<ZodTypeProvider>();

  app.post(
    '/domains/check',
    {
      schema: {
        body: checkDomainsRequestSchema,
        response: {
          200: checkDomainsResponseSchema
        }
      }
    },
    async (request) => {
      const payload = request.body as CheckDomainsRequest;
      const { totalCandidates, results, includeUnavailable } = generateDomainAvailability(payload);

      return {
        metadata: {
          totalCandidates,
          totalReturned: results.length,
          includeUnavailable
        },
        results
      };
    }
  );
};

export default domainsRoutes;
