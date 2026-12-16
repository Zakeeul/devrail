import * as fs from 'fs';
import * as path from 'path';

function loadDotEnv(): void {
  const file = process.env.DEVRAIL_TEST_ENV_FILE || path.join(__dirname, '..', '.env');
  if (!fs.existsSync(file)) return;
  for (const line of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/);
    if (m && process.env[m[1]] === undefined) process.env[m[1]] = m[2].replace(/^['"]|['"]$/g, '');
  }
}
loadDotEnv();

export function required(name: string): string {
  const v = process.env[name];
  if (!v) throw new Error(`${name} is not set: add it to .env (see .env.example)`);
  return v;
}

export function urlFor(repo: string, kind: 'web' | 'api'): string {
  const key = repo.toUpperCase().replace(/[^A-Z0-9]/g, '_');
  return required(kind === 'web' ? `E2E_${key}_URL` : `E2E_${key}_API_URL`);
}

export const budgetMs = Number(process.env.E2E_API_BUDGET_MS || 1000);
