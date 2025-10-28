import Fastify, { type FastifyError, type FastifyInstance } from 'fastify';
import { type ZodTypeProvider } from 'fastify-type-provider-zod';
import { ZodError } from 'zod';
import configRoutes from './routes/config';
import domainsRoutes from './routes/domains';
import healthRoutes from './routes/health';

interface ProblemDetails {
  type: string;
  title: string;
  status: number;
  detail?: string;
  errors?: Array<{
    path: string;
    message: string;
    code?: string;
  }>;
}

const buildProblemDetails = (status: number, title: string, detail?: string): ProblemDetails => ({
  type: 'about:blank',
  status,
  title,
  ...(detail !== undefined ? { detail } : {})
});

const createErrorHandler = (server: FastifyInstance) => {
  server.setErrorHandler((error, request, reply) => {
    request.log.error({ err: error }, 'Request failed');

    if (error instanceof ZodError) {
      const issues = error.issues.map((issue) => ({
        path: issue.path.join('.') || '(root)',
        message: issue.message,
        code: issue.code
      }));

      const problem: ProblemDetails = {
        type: 'https://datatracker.ietf.org/doc/html/rfc9457',
        title: 'Request validation failed',
        status: 400,
        detail: 'One or more inputs did not match the required schema.',
        errors: issues
      };

      void reply.status(400).send(problem);
      return;
    }

    const fastifyError = error as FastifyError & { validation?: unknown };
    if (fastifyError.validation) {
      const details = Array.isArray(fastifyError.validation)
        ? (fastifyError.validation as Array<Record<string, any>>).map((issue) => ({
            path: (issue.instancePath || issue.dataPath || issue.schemaPath || '(unknown)') as string,
            message: (issue.message as string | undefined) ?? 'Invalid request payload.',
            code: (issue.keyword as string | undefined) ?? 'validation'
          }))
        : undefined;

      const problem = buildProblemDetails(400, 'Request validation failed', 'Fastify validation reported an error.');
      if (details && details.length > 0) {
        problem.errors = details;
      }
      void reply.status(400).send(problem);
      return;
    }

    const statusCode = typeof fastifyError.statusCode === 'number' && fastifyError.statusCode >= 400
      ? fastifyError.statusCode
      : 500;
    const isServerError = statusCode >= 500;

    const problem = buildProblemDetails(
      statusCode,
      isServerError ? 'Internal Server Error' : fastifyError.name || 'Request failed',
      isServerError ? 'An unexpected error occurred. Please try again later.' : fastifyError.message
    );

    void reply.status(statusCode).send(problem);
  });
};

export const createServer = (): FastifyInstance => {
  const baseServer = Fastify({
    logger: {
      level: process.env.LOG_LEVEL ?? 'info'
    }
  });
  const server = baseServer.withTypeProvider<ZodTypeProvider>();

  createErrorHandler(server);

  server.register(healthRoutes, { prefix: '/api' });
  server.register(configRoutes, { prefix: '/api' });
  server.register(domainsRoutes, { prefix: '/api' });

  return server;
};

const start = async () => {
  const server = createServer();
  const port = Number.parseInt(process.env.PORT ?? '3333', 10);
  const host = process.env.HOST ?? '0.0.0.0';

  try {
    await server.listen({ port, host });
    server.log.info(`Server listening on http://${host}:${port}`);
  } catch (err) {
    server.log.error(err);
    process.exitCode = 1;
  }
};

if (require.main === module) {
  void start();
}
