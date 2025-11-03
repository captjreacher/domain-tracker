import { promises as fs } from 'fs';
import path from 'path';
import type { FastifyPluginAsync, FastifyRequest } from 'fastify';
import { type ZodTypeProvider } from 'fastify-type-provider-zod';
import {
  getConfigQuerySchema,
  getConfigResponseSchema,
  configSchema,
  type GetConfigQuery,
  type GetConfigResponse
} from '../validation/config';

const CONFIG_FILENAME = 'config.json';

const redactValue = (value: unknown): unknown => {
  if (typeof value === 'string' && value.length > 0) {
    return '***REDACTED***';
  }
  return value;
};

const maybeRedactConfig = <T extends Record<string, any>>(config: T, redactSecrets: boolean): T => {
  if (!redactSecrets) {
    return config;
  }

  const clone = JSON.parse(JSON.stringify(config)) as T & {
    registrars?: Array<Record<string, unknown>>;
    user_preferences?: Record<string, unknown>;
  };

  if (Array.isArray(clone.registrars)) {
    clone.registrars = clone.registrars.map((registrar: Record<string, unknown>) => {
      const copy = { ...registrar };
      for (const key of ['api_key', 'api_secret', 'api_user', 'client_ip', 'affiliate_id']) {
        if (key in copy) {
          copy[key] = redactValue(copy[key]);
        }
      }
      return copy;
    });
  }

  if (clone.user_preferences && typeof clone.user_preferences === 'object') {
    const target = clone.user_preferences as Record<string, unknown>;
    for (const key of [
      'namecheap_api_key',
      'namecheap_api_username',
      'namecheap_client_ip',
      'namecheap_affiliate_id'
    ]) {
      if (key in target) {
        target[key] = redactValue(target[key]);
      }
    }
  }

  return clone;
};

const configRoutes: FastifyPluginAsync = async (fastify) => {
  const app = fastify.withTypeProvider<ZodTypeProvider>();

  app.get(
    '/config',
    {
      schema: {
        querystring: getConfigQuerySchema,
        response: {
          200: getConfigResponseSchema
        }
      }
    },
    async (
      request: FastifyRequest<{ Querystring: GetConfigQuery }>,
    ): Promise<GetConfigResponse> => {
      const { redactSecrets } = request.query;
      const configPath = path.join(process.cwd(), CONFIG_FILENAME);
      const [raw, stats] = await Promise.all([
        fs.readFile(configPath, 'utf-8'),
        fs
          .stat(configPath)
          .then((data) => data)
          .catch(() => undefined)
      ]);
      const parsed = configSchema.parse(JSON.parse(raw));

      const sanitized = maybeRedactConfig(parsed, redactSecrets ?? true);

      return {
        config: configSchema.parse(sanitized),
        metadata: {
          source: 'file' as const,
          lastModified: stats ? stats.mtime.toISOString() : undefined
        }
      } satisfies GetConfigResponse;
    }
  );
};

export default configRoutes;
