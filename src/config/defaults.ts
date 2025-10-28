import { AiProviderConfig, DomainTrackerConfig, EmailConfig, RegistrarConfig } from './types';

export const DEFAULT_REGISTRARS: RegistrarConfig[] = [
  {
    name: 'Default Mock',
    searchUrlTemplate: 'https://api.example.com/search?domain={domain}',
    purchaseUrlTemplate: 'https://api.example.com/buy?domain={domain}',
    credentials: {},
    metadata: {},
  },
  {
    name: 'Namecheap API',
    searchUrlTemplate:
      'https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}',
    purchaseUrlTemplate:
      'https://www.namecheap.com/domains/registration/results.aspx?domain={domain}&affid={affiliate_id}&action=addtocart',
    credentials: {
      apiKey: '',
      apiUser: '',
      clientIp: '',
      useSandbox: false,
      affiliateId: '',
    },
    apiKey: '',
    apiUser: '',
    clientIp: '',
    useSandbox: false,
    affiliateId: '',
    metadata: {
      provider: 'namecheap',
    },
  },
  {
    name: 'GoDaddy',
    searchUrlTemplate: 'https://www.godaddy.com/domainsearch/find?domainToCheck={domain}',
    purchaseUrlTemplate: 'https://www.godaddy.com/domainsearch/buy?domainToCheck={domain}',
    availabilityEndpoint: 'https://api.godaddy.com/v1/domains/available',
    credentials: {
      apiKey: '',
      apiSecret: '',
    },
    apiKey: '',
    apiSecret: '',
    metadata: {
      provider: 'godaddy',
    },
  },
];

export const DEFAULT_AI_PROVIDERS: AiProviderConfig[] = [
  {
    id: 'openai',
    label: 'OpenAI',
    enabled: false,
    defaultModel: 'gpt-4o-mini',
    availableModels: ['gpt-4o-mini'],
    baseUrl: 'https://api.openai.com/v1',
    credentials: {
      apiKey: '',
      organization: '',
      endpoint: 'https://api.openai.com/v1',
    },
    apiKey: '',
    organization: '',
    endpoint: 'https://api.openai.com/v1',
    metadata: {},
  },
];

export const DEFAULT_EMAIL_CONFIG: EmailConfig = {
  provider: 'smtp',
  enabled: true,
  fromAddress: 'no-reply@dotcomseekr.app',
  replyTo: 'support@dotcomseekr.app',
  transport: {
    host: 'smtp.example.com',
    port: 465,
    secure: true,
    auth: {
      user: '',
      pass: '',
    },
  },
  templates: {
    availabilityNotification: 'emails/availability-notification.html',
    summaryDigest: 'emails/summary-digest.html',
  },
  testMode: true,
  smtpUser: '',
  smtpPassword: '',
  metadata: {},
};

export const DEFAULT_CONFIG: DomainTrackerConfig = {
  registrars: DEFAULT_REGISTRARS,
  aiProviders: DEFAULT_AI_PROVIDERS,
  email: DEFAULT_EMAIL_CONFIG,
  metadata: {},
};
