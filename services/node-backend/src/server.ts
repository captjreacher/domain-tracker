import Fastify, { type FastifyInstance } from 'fastify';

export const buildServer = (): FastifyInstance => {
  const app = Fastify({
    logger: true,
  });

  app.get('/health', () => ({ status: 'ok' }));

  return app;
};

export const start = async (): Promise<void> => {
  const app = buildServer();
  const port = Number(process.env.PORT ?? 3000);
  const host = process.env.HOST ?? '0.0.0.0';

  try {
    await app.listen({ port, host });
  } catch (error) {
    app.log.error(error);
    process.exit(1);
  }
};

if (require.main === module) {
  void start();
}
