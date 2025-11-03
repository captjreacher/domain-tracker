import type { FastifyPluginAsync, FastifyRequest } from 'fastify';
import { type ZodTypeProvider } from 'fastify-type-provider-zod';
import {
  healthQuerySchema,
  healthResponseSchema,
  type HealthQuery,
  type HealthResponse
} from '../validation/health';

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
    async (
      request: FastifyRequest<{ Querystring: HealthQuery }>,
    ): Promise<HealthResponse> => {
      const { detailed } = request.query;
      const response: HealthResponse = {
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
