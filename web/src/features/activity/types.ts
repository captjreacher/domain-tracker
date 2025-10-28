export type ActivityLevel = 'default' | 'success' | 'warning' | 'error';

export type ActivityLogEntry = {
  id: string;
  message: string;
  level: ActivityLevel;
  timestamp: string;
  registrar?: string;
  domain?: string;
};
