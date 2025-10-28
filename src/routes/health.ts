import type { FastifyPluginAsync } from 'fastify';
import { type ZodTypeProvider } from 'fastify-type-provider-zod';
import { healthQuerySchema, healthResponseSchema, type HealthQuery } from '../validation/health';

const healthRoutes: FastifyPluginAsync = async (fastify) => {
  const app = fastify.withTypeProvider<ZodTypeProvider>();

  app.get(
    '/health',
    {
      schema: {
        querystring: healthQuerySchema,
        response: {
          200: healthResponseSchema
        }
      }
    },
    async (request) => {
      const { detailed } = request.query as HealthQuery;
      const response = {
        status: 'ok' as const,
        detailed,
        timestamp: new Date().toISOString(),
        uptime: detailed ? process.uptime() : undefined
      };

      return response;
    }
  );
};

export default healthRoutes;
