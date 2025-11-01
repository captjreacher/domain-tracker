import Fastify from 'fastify';
import { ZodTypeProvider } from 'fastify-type-provider-zod';

import { authenticateRequest, requireRole } from './middleware/auth';
import registrarsRoutes from './routes/registrars';
import configRoutes from './routes/config';
import domainsRoutes from './routes/domains';
import healthRoutes from './routes/health';
import notificationsRoutes from './routes/notifications';
import suggestionsRoutes from './routes/suggestions';

const app = Fastify({
  logger: true,
}).withTypeProvider<ZodTypeProvider>();

app.register(configRoutes);
app.register(domainsRoutes);
app.register(healthRoutes);
app.register(notificationsRoutes);
app.register(suggestionsRoutes);

app.register(async (instance) => {
  instance.addHook('preHandler', authenticateRequest);
  instance.addHook('preHandler', requireRole('user'));
  instance.register(registrarsRoutes, { prefix: '/api/registrars' });
});

export default app;
