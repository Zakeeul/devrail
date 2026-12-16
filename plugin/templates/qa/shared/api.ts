import { APIRequestContext, APIResponse } from '@playwright/test';
import { budgetMs } from './env';

export async function timed(call: () => Promise<APIResponse>): Promise<{ res: APIResponse; ms: number }> {
  const t = Date.now();
  const res = await call();
  return { res, ms: Date.now() - t };
}

export function withinBudget(ms: number): boolean {
  return ms <= budgetMs;
}

export async function errorBodyIsClean(res: APIResponse): Promise<boolean> {
  const text = await res.text();
  return !/(stack ?trace|at [\w.$]+\(|SQLSTATE|System\.\w+Exception|Traceback)/i.test(text);
}

export type Request = APIRequestContext;
