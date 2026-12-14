import type { BrowserClient } from './client.js';
import { object, type Target } from './types.js';

/** The server supplies an allowlisted report for one selected connection. */
export async function exportReport(client: BrowserClient, target: Target): Promise<void> {
  const result = await client.read('support_report', { target });
  if (!object(result.report))
    throw new Error(
      'The selected support report could not be read. Refresh its current state and try again.',
    );
  const blob = new Blob([JSON.stringify(result.report, null, 2) + '\n'], {
    type: 'application/json',
  });
  const url = URL.createObjectURL(blob),
    link = document.createElement('a');
  link.href = url;
  link.download = `button-buddy-report-${new Date().toISOString().slice(0, 10)}.json`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
