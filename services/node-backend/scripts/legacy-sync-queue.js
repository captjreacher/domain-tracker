#!/usr/bin/env node
/**
 * Legacy client synchronisation worker.
 *
 * This script polls Supabase for pending `legacy_backfill_jobs` and writes each
 * payload to a local delivery queue so that desktop clients can synchronise
 * with the cloud configuration during the migration period.
 */

const { randomUUID } = require('crypto');
const fsp = require('fs/promises');
const path = require('path');

const DEFAULT_POLL_INTERVAL_MS = 5000;
const DEFAULT_BATCH_SIZE = 10;
const DEFAULT_CONCURRENCY = 4;

function readEnv(name, fallback) {
  const value = process.env[name];
  if (!value && fallback === undefined) {
    throw new Error(`Missing required environment variable ${name}`);
  }
  return value ?? fallback;
}

async function supabaseRpc({ url, key, functionName, body }) {
  const endpoint = `${url.replace(/\/$/, '')}/rest/v1/rpc/${functionName}`;
  const response = await fetch(endpoint, {
    method: 'POST',
    headers: {
      apikey: key,
      Authorization: `Bearer ${key}`,
      'Content-Type': 'application/json',
      Accept: 'application/json'
    },
    body: JSON.stringify(body ?? {})
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`Supabase RPC ${functionName} failed with ${response.status}: ${text}`);
  }

  return response.json();
}

class DelayQueue {
  constructor(concurrency) {
    this.concurrency = concurrency;
    this.active = 0;
    this.queue = [];
  }

  enqueue(task) {
    return new Promise((resolve, reject) => {
      const wrapped = async () => {
        try {
          this.active += 1;
          const result = await task();
          resolve(result);
        } catch (error) {
          reject(error);
        } finally {
          this.active -= 1;
          this._drain();
        }
      };
      this.queue.push(wrapped);
      process.nextTick(() => this._drain());
    });
  }

  _drain() {
    while (this.active < this.concurrency && this.queue.length > 0) {
      const next = this.queue.shift();
      next();
    }
  }
}

class QueuePublisher {
  async publish() {
    throw new Error('Not implemented');
  }
}

class StdoutPublisher extends QueuePublisher {
  async publish(job) {
    console.log(`[legacy-sync] job=${job.id} payload=${JSON.stringify(job.payload)}`);
  }
}

class FilePublisher extends QueuePublisher {
  constructor(directory) {
    super();
    this.directory = directory;
  }

  async initialise() {
    await fsp.mkdir(this.directory, { recursive: true });
  }

  async publish(job) {
    const fileName = `${new Date().toISOString().replace(/[:.]/g, '-')}-${job.id}.json`;
    const filePath = path.join(this.directory, fileName);
    await fsp.writeFile(filePath, JSON.stringify(job.payload, null, 2), 'utf8');
  }
}

async function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

class LegacySyncWorker {
  constructor(options) {
    this.supabaseUrl = options.supabaseUrl;
    this.supabaseKey = options.supabaseKey;
    this.batchSize = options.batchSize ?? DEFAULT_BATCH_SIZE;
    this.pollInterval = options.pollInterval ?? DEFAULT_POLL_INTERVAL_MS;
    this.queue = new DelayQueue(options.concurrency ?? DEFAULT_CONCURRENCY);
    this.publisher = options.publisher;
    this.workerId = randomUUID();
    this.running = false;
  }

  async start() {
    if (this.publisher.initialise) {
      await this.publisher.initialise();
    }

    this.running = true;
    while (this.running) {
      try {
        const jobs = await supabaseRpc({
          url: this.supabaseUrl,
          key: this.supabaseKey,
          functionName: 'claim_legacy_backfill_jobs',
          body: { p_batch_size: this.batchSize, p_worker_id: this.workerId }
        });

        if (!Array.isArray(jobs) || jobs.length === 0) {
          await delay(this.pollInterval);
          continue;
        }

        await Promise.all(
          jobs.map((job) =>
            this.queue.enqueue(async () => {
              try {
                await this.publisher.publish(job);
                await supabaseRpc({
                  url: this.supabaseUrl,
                  key: this.supabaseKey,
                  functionName: 'complete_legacy_backfill_job',
                  body: { p_job_id: job.id, p_success: true }
                });
              } catch (error) {
                console.error(`[legacy-sync] job ${job.id} failed:`, error);
                await supabaseRpc({
                  url: this.supabaseUrl,
                  key: this.supabaseKey,
                  functionName: 'complete_legacy_backfill_job',
                  body: {
                    p_job_id: job.id,
                    p_success: false,
                    p_error: error instanceof Error ? error.message : String(error)
                  }
                });
              }
            })
          )
        );
      } catch (error) {
        console.error('[legacy-sync] poll loop error:', error);
        await delay(this.pollInterval);
      }
    }
  }

  stop() {
    this.running = false;
  }
}

function parseArgs(argv) {
  const args = {
    mode: 'stdout',
    outboxDir: path.resolve(process.cwd(), 'services/node-backend/outbox'),
    batchSize: DEFAULT_BATCH_SIZE,
    pollInterval: DEFAULT_POLL_INTERVAL_MS,
    concurrency: DEFAULT_CONCURRENCY
  };

  for (let i = 2; i < argv.length; i += 1) {
    const arg = argv[i];
    switch (arg) {
      case '--mode':
        args.mode = argv[++i] ?? args.mode;
        break;
      case '--outbox-dir':
        args.outboxDir = path.resolve(argv[++i] ?? args.outboxDir);
        break;
      case '--batch-size':
        args.batchSize = Number(argv[++i] ?? args.batchSize);
        break;
      case '--poll-interval':
        args.pollInterval = Number(argv[++i] ?? args.pollInterval);
        break;
      case '--concurrency':
        args.concurrency = Number(argv[++i] ?? args.concurrency);
        break;
      default:
        throw new Error(`Unknown argument: ${arg}`);
    }
  }

  return args;
}

async function main(argv) {
  if (typeof fetch !== 'function') {
    try {
      const nodeFetch = await import('node-fetch');
      global.fetch = nodeFetch.default;
    } catch (error) {
      throw new Error('Global fetch API not available. Install the `node-fetch` package or upgrade to Node.js 18+.');
    }
  }

  const args = parseArgs(argv);
  const supabaseUrl = readEnv('SUPABASE_URL');
  const supabaseKey = readEnv('SUPABASE_SERVICE_ROLE_KEY');

  let publisher;
  if (args.mode === 'file') {
    publisher = new FilePublisher(args.outboxDir);
  } else {
    publisher = new StdoutPublisher();
  }

  const worker = new LegacySyncWorker({
    supabaseUrl,
    supabaseKey,
    batchSize: args.batchSize,
    pollInterval: args.pollInterval,
    concurrency: args.concurrency,
    publisher
  });

  process.on('SIGINT', () => {
    console.log('Received SIGINT, shutting down legacy sync worker...');
    worker.stop();
  });

  await worker.start();
}

main(process.argv).catch((error) => {
  console.error('[legacy-sync] fatal error:', error);
  process.exitCode = 1;
});
