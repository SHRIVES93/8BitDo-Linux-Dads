import type { BrowserClient } from './client.js';
import { object, type Target } from './types.js';

function downloadJson(report: object, filename: string): void {
  const blob = new Blob([JSON.stringify(report, null, 2) + '\n'], {
    type: 'application/json',
  });
  const url = URL.createObjectURL(blob),
    link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** The server supplies an allowlisted report for one selected connection. */
export async function exportReport(client: BrowserClient, target: Target): Promise<void> {
  const result = await client.read('support_report', { target });
  if (!object(result.report))
    throw new Error(
      'The selected support report could not be read. Refresh its current state and try again.',
    );
  downloadJson(result.report, `button-buddy-report-${new Date().toISOString().slice(0, 10)}.json`);
}

/** Keep the manual draft exactly as supplied; no test or hardware result is inferred. */
export function downloadSystemReport(report: unknown): void {
  if (!object(report)) throw new Error('A system report draft is not available. Reload it first.');
  downloadJson(report, `button-buddy-system-report-${new Date().toISOString().slice(0, 10)}.json`);
}
