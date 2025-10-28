import Fastify from 'fastify';
import { checkDomain } from './services/domainLogic.js';
import { loadConfig, saveConfig } from './services/configUtils.js';
import { sendEmail } from './services/emailSender.js';

export function buildServer({ configPath } = {}) {
  const fastify = Fastify({ logger: false });

  fastify.post('/domains/check', async (request, reply) => {
    const body = request.body || {};
    const results = Array.from(
      checkDomain({
        prefixes: body.prefixes ?? '',
        baseKeyword: body.baseKeyword ?? '',
        suffixes: body.suffixes ?? '',
        extensions: body.extensions ?? '',
        maxAvailableToFind: body.maxAvailableToFind ?? 0,
        registrarChoice: body.registrarChoice ?? 'Default Mock',
        config: body.config ?? {},
        joinerChar: body.joinerChar ?? 'n/a',
        joinerBeforeKw: body.joinerBeforeKw ?? 0,
        joinerAfterKw: body.joinerAfterKw ?? 0,
        joinerBothKw: body.joinerBothKw ?? 0,
        excludeNumbers: body.excludeNumbers ?? false,
        maxChars: body.maxChars ?? 0,
        minPrice: body.minPrice ?? 0,
        maxPrice: body.maxPrice ?? 100,
        expired: body.expired ?? false,
        pendingDelete: body.pendingDelete ?? false
      })
    );
    return reply.code(200).send({ results });
  });

  fastify.get('/config', async (request, reply) => {
    const [config, message] = loadConfig({ path: configPath ?? 'config.json' });
    return reply.code(200).send({ config, message });
  });

  fastify.post('/config', async (request, reply) => {
    const body = request.body || {};
    if (!body.config) {
      return reply.code(400).send({ error: 'config payload required' });
    }
    saveConfig(body.config, { path: configPath ?? 'config.json' });
    return reply.code(204).send();
  });

  fastify.post('/email/send', async (request, reply) => {
    const body = request.body || {};
    const success = await sendEmail({
      from: body.from,
      password: body.password,
      to: body.to,
      subject: body.subject,
      body: body.body,
      host: body.host,
      port: body.port ?? 465
    });
    if (!success) {
      return reply.code(500).send({ success: false });
    }
    return reply.code(200).send({ success: true });
  });

  return fastify;
}

export default { buildServer };
