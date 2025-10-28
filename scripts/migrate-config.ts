#!/usr/bin/env ts-node
import { promises as fs } from 'fs';
import path from 'path';
import process from 'process';

type JsonValue = string | number | boolean | null | JsonValue[] | { [key: string]: JsonValue };

interface CLIOptions {
  dryRun: boolean;
  environment: string;
}

interface RemoteEntry {
  environment: string;
  key: string;
  value: string;
  source: 'config' | 'secret';
}

interface MigrationResult {
  migrated: RemoteEntry[];
  skipped: RemoteEntry[];
}

const DEFAULT_ENVIRONMENT = 'development';

function parseArgs(argv: string[]): CLIOptions {
  const options: CLIOptions = {
    dryRun: false,
    environment: DEFAULT_ENVIRONMENT,
  };

  const args = [...argv];
  while (args.length > 0) {
    const token = args.shift();
    if (!token) {
      continue;
    }

    switch (token) {
      case '--dry-run':
      case '--dryrun':
      case '-n':
        options.dryRun = true;
        break;
      case '--env':
      case '--environment':
        {
          const value = args.shift();
          if (!value) {
            throw new Error(`${token} flag requires a value.`);
          }
          options.environment = value;
        }
        break;
      case '--help':
      case '-h':
        printHelp();
        process.exit(0);
      default:
        throw new Error(`Unknown argument: ${token}`);
    }
  }

  return options;
}

function printHelp(): void {
  console.log(`Usage: ts-node scripts/migrate-config.ts [options]\n\n` +
    `Options:\n` +
    `  --env, --environment <name>  Target environment (default: ${DEFAULT_ENVIRONMENT})\n` +
    `  --dry-run, -n               Perform a dry run without writing data\n` +
    `  --help, -h                  Show this help message`);
}

async function readJsonFile(filePath: string): Promise<Record<string, JsonValue>> {
  try {
    const absolutePath = path.resolve(filePath);
    const raw = await fs.readFile(absolutePath, 'utf-8');
    const parsed = JSON.parse(raw);
    if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) {
      throw new Error(`File ${filePath} must contain a JSON object.`);
    }
    return parsed as Record<string, JsonValue>;
  } catch (error: unknown) {
    if ((error as NodeJS.ErrnoException).code === 'ENOENT') {
      return {};
    }
    throw error;
  }
}

function flatten(prefix: string, value: JsonValue, acc: Record<string, string>): void {
  if (value === null) {
    acc[prefix] = 'null';
    return;
  }
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
    acc[prefix] = String(value);
    return;
  }
  if (Array.isArray(value)) {
    acc[prefix] = JSON.stringify(value);
    return;
  }
  const keys = Object.keys(value);
  if (keys.length === 0) {
    acc[prefix] = '{}';
    return;
  }
  for (const key of keys) {
    const nextPrefix = prefix ? `${prefix}.${key}` : key;
    flatten(nextPrefix, value[key], acc);
  }
}

function mapToRemoteEntries(config: Record<string, JsonValue>, secrets: Record<string, JsonValue>, environment: string): RemoteEntry[] {
  const flattened: Record<string, string> = {};
  for (const key of Object.keys(config)) {
    flatten(key, config[key], flattened);
  }
  for (const key of Object.keys(secrets)) {
    flatten(`secrets.${key}`, secrets[key], flattened);
  }

  return Object.entries(flattened).map(([key, value]): RemoteEntry => ({
    environment,
    key,
    value,
    source: key.startsWith('secrets.') ? 'secret' : 'config',
  }));
}

async function getSupabaseClient() {
  const url = process.env.SUPABASE_URL;
  const key = process.env.SUPABASE_SERVICE_ROLE_KEY || process.env.SUPABASE_ANON_KEY;
  if (!url || !key) {
    return null;
  }
  const supabaseLib = await import('@supabase/supabase-js');
  return supabaseLib.createClient(url, key);
}

async function getSSMClient() {
  const region = process.env.AWS_REGION || process.env.AWS_DEFAULT_REGION;
  if (!region) {
    return null;
  }
  const awsLib = await import('@aws-sdk/client-ssm');
  const { SSM } = awsLib;
  return new SSM({ region });
}

async function migrateWithSupabase(entries: RemoteEntry[], options: CLIOptions): Promise<MigrationResult> {
  const client = await getSupabaseClient();
  if (!client) {
    throw new Error('Supabase credentials are not configured.');
  }

  const tableName = process.env.SUPABASE_CONFIG_TABLE || 'config_entries';
  const keys = entries.map((entry) => entry.key);
  const { data: existingRows, error } = await client
    .from(tableName)
    .select('key, environment')
    .eq('environment', entries[0]?.environment || '')
    .in('key', keys);

  if (error) {
    throw new Error(`Failed to fetch existing entries from Supabase: ${error.message}`);
  }

  const existing = new Set<string>((existingRows || []).map((row: { key: string; environment: string }) => `${row.environment}:${row.key}`));

  const toInsert = entries.filter((entry) => !existing.has(`${entry.environment}:${entry.key}`));
  const skipped = entries.filter((entry) => existing.has(`${entry.environment}:${entry.key}`));

  if (!options.dryRun && toInsert.length > 0) {
    const chunkSize = 100;
    for (let i = 0; i < toInsert.length; i += chunkSize) {
      const chunk = toInsert.slice(i, i + chunkSize);
      const { error: insertError } = await client.from(tableName).insert(
        chunk.map((entry) => ({
          environment: entry.environment,
          key: entry.key,
          value: entry.value,
          source: entry.source,
        })),
      );
      if (insertError) {
        throw new Error(`Failed to insert entries into Supabase: ${insertError.message}`);
      }
    }
  }

  return { migrated: toInsert, skipped };
}

async function migrateWithSSM(entries: RemoteEntry[], options: CLIOptions): Promise<MigrationResult> {
  const client = await getSSMClient();
  if (!client) {
    throw new Error('AWS credentials are not configured for SSM.');
  }

  const existing = new Set<string>();
  const names = entries.map((entry) => buildSSMParameterName(entry));

  const batchSize = 10; // GetParameters max
  for (let i = 0; i < names.length; i += batchSize) {
    const chunk = names.slice(i, i + batchSize);
    const response = await client.getParameters({ Names: chunk, WithDecryption: false });
    for (const parameter of response.Parameters || []) {
      if (parameter.Name) {
        existing.add(parameter.Name);
      }
    }
  }

  const toMigrate: RemoteEntry[] = [];
  const skipped: RemoteEntry[] = [];

  for (let i = 0; i < entries.length; i += 1) {
    const entry = entries[i];
    const name = names[i];
    if (existing.has(name)) {
      skipped.push(entry);
      continue;
    }

    toMigrate.push(entry);

    if (!options.dryRun) {
      await client.putParameter({
        Name: name,
        Value: entry.value,
        Type: entry.source === 'secret' ? 'SecureString' : 'String',
        Overwrite: false,
      });
    }
  }

  return { migrated: toMigrate, skipped };
}

function buildSSMParameterName(entry: RemoteEntry): string {
  const prefix = process.env.AWS_SSM_PREFIX || '/app/config';
  return `${prefix}/${entry.environment}/${entry.key.replace(/\./g, '/')}`;
}

async function main(): Promise<void> {
  let options: CLIOptions;
  try {
    options = parseArgs(process.argv.slice(2));
  } catch (error) {
    console.error((error as Error).message);
    printHelp();
    process.exit(1);
    return;
  }

  console.log(`Starting migration for environment: ${options.environment}`);
  if (options.dryRun) {
    console.log('Dry-run mode enabled. No changes will be written.');
  }

  const [config, secrets] = await Promise.all([
    readJsonFile('config.json'),
    readJsonFile('secrets.json'),
  ]);

  if (Object.keys(config).length === 0 && Object.keys(secrets).length === 0) {
    console.log('No configuration or secrets found. Nothing to migrate.');
    return;
  }

  const entries = mapToRemoteEntries(config, secrets, options.environment);
  console.log(`Prepared ${entries.length} entries for migration.`);

  let result: MigrationResult | null = null;
  const provider = process.env.MIGRATION_PROVIDER || process.env.CONFIG_PROVIDER || 'auto';

  try {
    if (provider === 'supabase' || (provider === 'auto' && process.env.SUPABASE_URL)) {
      result = await migrateWithSupabase(entries, options);
    } else if (provider === 'aws' || provider === 'ssm' || (provider === 'auto' && process.env.AWS_REGION)) {
      result = await migrateWithSSM(entries, options);
    } else {
      throw new Error('Unable to determine migration provider. Set MIGRATION_PROVIDER to "supabase" or "aws".');
    }
  } catch (error) {
    console.error('Migration failed:', (error as Error).message);
    process.exit(1);
    return;
  }

  if (!result) {
    console.log('No migration provider executed.');
    return;
  }

  if (options.dryRun) {
    console.log(`Dry-run summary: ${result.skipped.length} keys skipped (already exist). ${entries.length - result.skipped.length} keys would be migrated.`);
  } else {
    console.log(`Migration complete: ${result.migrated.length} keys migrated, ${result.skipped.length} keys skipped.`);
  }

  if (result.migrated.length > 0) {
    console.log('Migrated keys:');
    for (const entry of result.migrated) {
      console.log(`  - ${entry.key} (${entry.source})`);
    }
  }

  if (result.skipped.length > 0) {
    console.log('Skipped keys:');
    for (const entry of result.skipped) {
      console.log(`  - ${entry.key}`);
    }
  }
}

main().catch((error) => {
  console.error('Unexpected error:', error);
  process.exit(1);
});
