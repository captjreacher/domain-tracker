# Observability

The domain-tracker stack ships with end-to-end observability primitives across logging, tracing, metrics, and error tracking for both the Node.js backend and the web client.

## Backend (services/node-backend)

### Structured logging
- `services/node-backend/src/logger.js` exports a pre-configured [Pino](https://github.com/pinojs/pino) logger.
- Logs include service metadata (service name, deployment environment) and automatically inject a `correlationId` using Node's `AsyncLocalStorage` API.
- Use `runWithCorrelationId(id, fn)` or the `correlationContextMiddleware` to tie logs, traces, and downstream calls together.
- In local development (`NODE_ENV !== 'production'`) the logger streams through `pino-pretty` for human-readable output.
- In production the structured JSON payloads should be forwarded by the container runtime to the platform log router (e.g., Firelens/FluentBit) and delivered to **CloudWatch Logs** or **LogDNA**.

> **Routing tips**
> - Ensure the task/service definition enables stdout/stderr collection.
> - In AWS ECS set the log driver to `awsfirelens` with an output to CloudWatch Logs. Use a filter on the `service` field for dashboard queries.
> - For LogDNA, configure the agent/daemonset to tail the container log file path. The `correlationId` attribute can be promoted to a facet for cross-service debugging.

### Traces & metrics
- `services/node-backend/src/telemetry.js` boots the OpenTelemetry `NodeSDK`.
- Exporters default to the OTLP HTTP endpoints discovered via environment variables (`OTEL_EXPORTER_OTLP_*`). IaC should provide a collector URL (e.g., `https://otel-collector.internal:4318`).
- Auto-instrumentations capture HTTP, gRPC, database, and common library spans with your correlation IDs flowing through via W3C trace context.
- Metrics use the OTLP metric exporter and rely on the same collector endpoint. Ensure the collector forwards data to your APM destination (e.g., AWS X-Ray, Grafana Tempo, or New Relic).
- Register dashboards in your APM of choice with at least:
  - Request rate, latency (p50/p95/p99), and error counts per route.
  - External dependency latency (database, Supabase, registrar APIs).
  - Resource metrics (CPU, memory) correlated with deployment versions.

### Error tracking
- `services/node-backend/src/errorTracking.js` initialises Sentry when a DSN is supplied.
- Tags enrich events with service, region, release, and environment metadata.
- Import `getHandlers()` for framework middleware (Express/Koa) or call `Sentry.captureException` manually.
- Forward Sentry alerts to the incident channel and link the dashboard to merge request templates.

## Frontend (web)

### Error tracking
- `web/src/observability.js` exposes `initSentry` for browser error capture via `@sentry/browser`.
- Runtime configuration can be provided through globals (`window.__SENTRY_*`) or via explicit options when initialising.
- Events inherit deployment metadata and can be correlated back to backend traces by copying the `correlationId` into request headers.

### Browser telemetry
- `initBrowserTelemetry` configures a `WebTracerProvider` with auto-instrumentations for document load, `fetch`, and `XMLHttpRequest`.
- Traces export via OTLP HTTP to the collector (`/__APP__/v1/traces` by default). Align this endpoint with the collector defined in IaC—typically an ingress or CDN path routing to the shared collector service.
- Use dashboards in your tracing backend (Tempo, Jaeger, X-Ray) to visualise frontend spans alongside backend services. Key charts include navigation timings, SPA route transitions, and API request latency.

### Putting it together

Call `initObservability` early in your application startup on both backend and frontend:

```js
// Backend bootstrap
const { initializeObservability } = require('./src');
initializeObservability();

// Frontend entry point
import { initObservability } from './observability';
initObservability();
```

## Dashboards & alerts

1. **Logging:**
   - Create CloudWatch Logs Insights queries filtering by `service="node-backend"` and `correlationId` to trace requests end-to-end.
   - In LogDNA, define views grouped by `environment` and `service`. Enable live tail for incident response.
2. **Tracing:**
   - Configure the OTLP collector to forward traces to your APM. Build service maps showing dependency graphs between the browser, backend, Supabase, and registrar integrations.
   - Define alerts on high error rate spans or elevated latency percentiles.
3. **Metrics:**
   - Surface RED metrics (rate, errors, duration) per service along with infrastructure KPIs from CloudWatch.
   - Align dashboards with deployment pipelines—annotate with Git SHA (`COMMIT_SHA`) for release tracking.
4. **Error tracking:**
   - In Sentry create release health dashboards and alert rules for `issue.critical` and `error:count()` spikes.
   - Connect Sentry projects for `node-backend` and `web-client` so cross-service breadcrumbs flow automatically.

Maintain IaC outputs (collector URLs, log destinations, Sentry DSNs) in your secrets manager and inject them as environment variables during deployment. This keeps observability configuration declarative and portable across environments.
