import express from 'express';

import { authenticateRequest, requireRole } from './middleware/auth';
import registrarsRouter from './routes/registrars';

const app = express();

app.use(express.json());

app.get('/health', (_req, res) => {
  res.json({ status: 'ok' });
});

app.use('/api/registrars', authenticateRequest, requireRole('user'), registrarsRouter);

export default app;
