import { z } from 'zod';

export const healthQuerySchema = z.object({
  detailed: z.coerce.boolean().optional().default(false)
});

export const healthResponseSchema = z.object({
  status: z.literal('ok'),
  detailed: z.boolean(),
  timestamp: z.string(),
  uptime: z.number().nonnegative().optional()
});

export type HealthQuery = z.infer<typeof healthQuerySchema>;
export type HealthResponse = z.infer<typeof healthResponseSchema>;
