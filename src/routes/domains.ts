import { FastifyInstance, FastifyPluginOptions } from "fastify";
import { check_domain, type CheckDomainYield } from "../services/domains";

interface DomainCheckBody {
  prefixes?: string | Iterable<unknown>;
  base_keyword: string;
  suffixes?: string | Iterable<unknown>;
  extensions?: string;
  max_available_to_find?: number;
  registrar_choice?: string;
  config?: Record<string, any> | null;
  joiner_char?: string;
  joiner_before_kw?: number;
  joiner_after_kw?: number;
  joiner_both_kw?: number;
  exclude_numbers?: boolean;
  max_chars?: number;
  min_price?: number;
  max_price?: number;
  expired?: boolean;
  pending_delete?: boolean;
}

const domainsRoutes = async (fastify: FastifyInstance, _opts: FastifyPluginOptions): Promise<void> => {
  fastify.post("/domains/check", async (request, reply) => {
    const body = request.body as DomainCheckBody;
    const prefixes = body.prefixes ?? "";
    const suffixes = body.suffixes ?? "";
    const extensions = body.extensions ?? "com,net,org";

    const results: CheckDomainYield[] = [];
    for await (const item of check_domain(
      prefixes,
      body.base_keyword,
      suffixes,
      extensions,
      body.max_available_to_find ?? 0,
      body.registrar_choice ?? "Default Mock",
      body.config ?? null,
      null,
      body.joiner_char ?? "n/a",
      body.joiner_before_kw ?? 0,
      body.joiner_after_kw ?? 0,
      body.joiner_both_kw ?? 0,
      body.exclude_numbers ?? false,
      body.max_chars ?? 0,
      body.min_price ?? 0,
      body.max_price ?? 100,
      body.expired ?? false,
      body.pending_delete ?? false,
    )) {
      results.push(item);
    }

    return reply.send({ results });
  });
};

export default domainsRoutes;
