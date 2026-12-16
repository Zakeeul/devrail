import { APIRequestContext, Page } from '@playwright/test';
import { required } from './env';

export type AuthMode = 'token' | 'form' | 'storage-state' | 'none';

export function authMode(): AuthMode {
  const m = required('E2E_AUTH');
  if (!['token', 'form', 'storage-state', 'none'].includes(m)) throw new Error(`E2E_AUTH must be token, form, storage-state or none, got ${m}`);
  return m as AuthMode;
}

export async function bearerHeaders(request: APIRequestContext): Promise<Record<string, string>> {
  if (authMode() !== 'token') return {};
  const res = await request.post(required('E2E_TOKEN_URL'), { data: { username: required('E2E_USER'), password: required('E2E_PASS') } });
  if (!res.ok()) throw new Error(`token request failed with status ${res.status()}`);
  const body = await res.json();
  return { Authorization: `Bearer ${body[process.env.E2E_TOKEN_FIELD || 'access_token']}` };
}

export async function loginForm(page: Page, loginPath: string): Promise<void> {
  if (authMode() !== 'form') return;
  await page.goto(loginPath);
  await page.getByLabel(/user|email/i).fill(required('E2E_USER'));
  await page.getByLabel(/password/i).fill(required('E2E_PASS'));
  await page.getByRole('button', { name: /log ?in|sign ?in/i }).click();
}
