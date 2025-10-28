import type { NextFunction, Request, Response } from 'express';
import jwt, { type JwtPayload, type VerifyOptions } from 'jsonwebtoken';

import { getSupabaseAuthConfig, type SupabaseAuthConfig } from '../config/supabase';

export interface SupabaseJwtPayload extends JwtPayload {
  email?: string;
  phone?: string;
  role?: string;
  role_level?: number;
  app_metadata?: {
    role?: string;
    role_level?: number;
    [key: string]: unknown;
  };
  user_metadata?: {
    role?: string;
    role_level?: number;
    email?: string;
    [key: string]: unknown;
  };
  [key: string]: unknown;
}

export interface AuthenticatedUser {
  id: string;
  email?: string;
  role: 'admin' | 'user';
  roleLevel: number;
}

export interface AuthContext {
  token: string;
  payload: SupabaseJwtPayload;
  user: AuthenticatedUser;
}

export interface AuthenticatedRequest extends Request {
  auth?: AuthContext;
}

const DEFAULT_ROLE_LEVELS: Record<AuthenticatedUser['role'], number> = {
  user: 1,
  admin: 5,
};

function coerceRoleLevel(value: unknown): number | undefined {
  if (typeof value === 'number' && Number.isFinite(value)) {
    return value;
  }
  if (typeof value === 'string' && value.trim().length > 0) {
    const parsed = Number(value);
    if (!Number.isNaN(parsed)) {
      return parsed;
    }
  }
  return undefined;
}

function normaliseRole(role: unknown): AuthenticatedUser['role'] {
  if (typeof role === 'string' && role.toLowerCase() === 'admin') {
    return 'admin';
  }
  return 'user';
}

function extractRoleInformation(payload: SupabaseJwtPayload): Pick<AuthenticatedUser, 'role' | 'roleLevel'> {
  const roleSources: Array<unknown> = [
    payload.role,
    payload.app_metadata?.role,
    payload.user_metadata?.role,
  ];

  const levelSources: Array<unknown> = [
    payload.role_level,
    payload.app_metadata?.role_level,
    payload.user_metadata?.role_level,
  ];

  let roleLevel = levelSources
    .map((value) => coerceRoleLevel(value))
    .find((value): value is number => value !== undefined);

  let role = roleSources
    .map((value) => (typeof value === 'string' ? value : undefined))
    .filter((value): value is string => Boolean(value))
    .map((value) => value.toLowerCase())
    .find((value) => value === 'admin');

  const normalisedRole = role ? 'admin' : normaliseRole(roleSources[0]);

  if (roleLevel === undefined) {
    roleLevel = DEFAULT_ROLE_LEVELS[normalisedRole];
  }

  if (roleLevel >= DEFAULT_ROLE_LEVELS.admin) {
    return { role: 'admin', roleLevel };
  }

  return { role: 'user', roleLevel };
}

function buildVerifyOptions(config: SupabaseAuthConfig): VerifyOptions {
  const options: VerifyOptions = {
    algorithms: ['HS256'],
  };

  if (config.issuer) {
    options.issuer = config.issuer;
  }

  if (config.audience) {
    options.audience = config.audience;
  }

  return options;
}

export function authenticateRequest(
  req: AuthenticatedRequest,
  res: Response,
  next: NextFunction,
): void {
  const header = req.headers.authorization;

  if (!header) {
    res.status(401).json({ error: 'Authorization header missing' });
    return;
  }

  const [scheme, token] = header.split(' ');

  if (!token || scheme.toLowerCase() !== 'bearer') {
    res.status(401).json({ error: 'Authorization header must be a Bearer token' });
    return;
  }

  let payload: SupabaseJwtPayload;
  try {
    const config = getSupabaseAuthConfig();
    const verifyOptions = buildVerifyOptions(config);
    payload = jwt.verify(token, config.jwtSecret, verifyOptions) as SupabaseJwtPayload;
  } catch (error) {
    res.status(401).json({ error: 'Invalid or expired token' });
    return;
  }

  const userId = typeof payload.sub === 'string' && payload.sub.length > 0 ? payload.sub : '';
  if (!userId) {
    res.status(401).json({ error: 'Token payload missing subject identifier' });
    return;
  }

  const email = typeof payload.email === 'string'
    ? payload.email
    : typeof payload.user_metadata?.email === 'string'
      ? payload.user_metadata.email
      : undefined;

  const { role, roleLevel } = extractRoleInformation(payload);

  req.auth = {
    token,
    payload,
    user: {
      id: userId,
      email,
      role,
      roleLevel,
    },
  };

  next();
}

export function requireRole(minimumRole: AuthenticatedUser['role'] | number) {
  const minimumLevel =
    typeof minimumRole === 'number' ? minimumRole : DEFAULT_ROLE_LEVELS[minimumRole];

  return function requireRoleMiddleware(
    req: AuthenticatedRequest,
    res: Response,
    next: NextFunction,
  ): void {
    if (!req.auth) {
      res.status(401).json({ error: 'Authentication required' });
      return;
    }

    if (req.auth.user.roleLevel < minimumLevel) {
      res.status(403).json({ error: 'Insufficient role' });
      return;
    }

    next();
  };
}

export function getUserRole(req: AuthenticatedRequest): AuthenticatedUser['role'] {
  return req.auth?.user.role ?? 'user';
}
