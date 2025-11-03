import type { FastifyPluginAsync } from "fastify";
import {
  cancel_scheduled_tasks,
  check_domain,
  main as start_scheduler,
  periodic_task,
  send_email,
} from "../services/emailSender";

interface SendBody {
  receiver_email: string;
  subject: string;
  results: [string, boolean, string][];
}

interface CheckBody {
  name: string;
}

const notificationsRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.post<{ Body: SendBody }>("/notifications/send", async (request, reply) => {
    const body = request.body;
    const success = await send_email(body.receiver_email, body.subject, body.results);
    return reply.send({ success });
  });

  fastify.post<{ Body: CheckBody }>("/notifications/check", async (request, reply) => {
    const body = request.body;
    const results = await check_domain(body.name);
    return reply.send({ results });
  });

  fastify.post("/notifications/schedule", async (_request, reply) => {
    await start_scheduler();
    return reply.send({ scheduled: true });
  });

  fastify.post("/notifications/run", async (_request, reply) => {
    await periodic_task();
    return reply.send({ started: true });
  });

  fastify.post("/notifications/cancel", async (_request, reply) => {
    cancel_scheduled_tasks();
    return reply.send({ cancelled: true });
  });
};

export default notificationsRoutes;
