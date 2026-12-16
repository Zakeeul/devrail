export function autoName(ticketKey: string, label: string): string {
  return `AUTO-${ticketKey}-${label}-${Date.now().toString(36)}`;
}

export const AUTO_PREFIX = 'AUTO-';
