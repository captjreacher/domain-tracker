import type { FastifyPluginAsync } from "fastify";
import {
  generate_ai_suggestions,
  suggest_keyword_synonyms,
  suggest_prefixes,
  suggest_suffixes,
} from "../services/aiSuggestions";

interface SuggestBody {
  keyword: string;
  max_items?: number;
}

interface GenerateBody {
  base_word: string;
  max_suggestions?: number;
  prefixes?: string[] | null;
  suffixes?: string[] | null;
  extensions?: string[] | null;
}

const suggestionsRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.post<{ Body: SuggestBody }>("/suggestions/prefixes", async (request, reply) => {
    const body = request.body;
    const prefixes = await suggest_prefixes(body.keyword, body.max_items ?? 5);
    return reply.send({ prefixes });
  });

  fastify.post<{ Body: SuggestBody }>("/suggestions/suffixes", async (request, reply) => {
    const body = request.body;
    const suffixes = await suggest_suffixes(body.keyword, body.max_items ?? 5);
    return reply.send({ suffixes });
  });

  fastify.post<{ Body: SuggestBody }>("/suggestions/synonyms", async (request, reply) => {
    const body = request.body;
    const synonyms = await suggest_keyword_synonyms(body.keyword, body.max_items ?? 5);
    return reply.send({ synonyms });
  });

  fastify.post<{ Body: GenerateBody }>("/suggestions/domains", async (request, reply) => {
    const body = request.body;
    const suggestions = await generate_ai_suggestions(
      body.base_word,
      body.max_suggestions ?? 10,
      body.prefixes ?? null,
      body.suffixes ?? null,
      body.extensions ?? null,
    );
    return reply.send({ suggestions });
  });
};

export default suggestionsRoutes;
