import Fastify from "fastify";
import domainsRoutes from "./routes/domains";
import suggestionsRoutes from "./routes/suggestions";
import notificationsRoutes from "./routes/notifications";

const buildServer = () => {
  const fastify = Fastify({ logger: true });

  fastify.register(domainsRoutes);
  fastify.register(suggestionsRoutes);
  fastify.register(notificationsRoutes);

  return fastify;
};

const server = buildServer();

export default server;

if (require.main === module) {
  const port = Number(process.env.PORT ?? "3000");
  const host = process.env.HOST ?? "0.0.0.0";
  server
    .listen({ port, host })
    .then(() => {
      server.log.info(`Server listening on http://${host}:${port}`);
    })
    .catch((err) => {
      server.log.error(err);
      process.exit(1);
    });
}
