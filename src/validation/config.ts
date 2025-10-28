import { z } from 'zod';

export const getConfigQuerySchema = z.object({
  redactSecrets: z.coerce.boolean().optional().default(true)
});

export const registrarSchema = z.object({
  name: z.string(),
}).passthrough();

export const configSchema = z.object({
  registrars: z.array(registrarSchema),
  tlds_presets: z.array(z.string()),
  num_domains_presets: z.array(
    z.object({
      label: z.string(),
      value: z.number()
    })
  ),
  faqs: z.array(
    z.object({
      question: z.string(),
      answer: z.string()
    })
  ).optional(),
  license_key: z.string().optional(),
  user_role: z.string().optional(),
  user_preferences: z.object({
    default_tlds_preset: z.string().optional(),
    default_num_domains_limit: z.number().optional(),
    namecheap_api_key: z.string().optional(),
    namecheap_api_username: z.string().optional(),
    namecheap_client_ip: z.string().optional(),
    namecheap_use_sandbox: z.boolean().optional(),
    namecheap_affiliate_id: z.string().optional(),
    demo_account: z.boolean().optional()
  }).optional()
}).passthrough();

export const getConfigResponseSchema = z.object({
  config: configSchema,
  metadata: z.object({
    source: z.literal('file'),
    lastModified: z.string().optional()
  })
});

export type GetConfigQuery = z.infer<typeof getConfigQuerySchema>;
export type GetConfigResponse = z.infer<typeof getConfigResponseSchema>;
