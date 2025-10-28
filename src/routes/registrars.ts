import { Router } from 'express';

import { determineRegistrarAccess, loadAppConfig } from '../config/appConfig';
import type { AuthenticatedRequest } from '../middleware/auth';
import { getUserRole } from '../middleware/auth';

const router = Router();

router.get('/', (req: AuthenticatedRequest, res) => {
  const config = loadAppConfig();
  const role = getUserRole(req);
  const registrarAccess = determineRegistrarAccess(role, config);

  res.json({
    values: registrarAccess.values,
    state: registrarAccess.state,
    default: registrarAccess.defaultValue,
  });
});

export default router;
