import type { FastifyPluginAsync } from 'fastify';

import { determineRegistrarAccess, loadAppConfig } from '../config/appConfig';
import type { AuthenticatedRequest } from '../middleware/auth';
import { getUserRole } from '../middleware/auth';

const registrarsRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.get('/', async (request: AuthenticatedRequest, reply) => {
    const config = loadAppConfig();
    const role = getUserRole(request);
    const registrarAccess = determineRegistrarAccess(role, config);

    reply.send({
      values: registrarAccess.values,
      state: registrarAccess.state,
      default: registrarAccess.defaultValue,
    });
  });
};

export default registrarsRoutes;
