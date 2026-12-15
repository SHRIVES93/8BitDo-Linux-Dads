import type { BrowserClient } from './client.js';
import { object, type Data } from './types.js';

export interface WakeResearch {
  prompt: string;
  report: Data;
  documentation_url: string;
  contribution_url: string;
}

function documentLink(value: unknown): value is string {
  if (typeof value !== 'string') return false;
  try {
    return new URL(value).protocol === 'https:';
  } catch {
    return false;
  }
}

/** This is a blank contribution draft, independent of controller diagnostics. */
export async function readWakeResearch(client: BrowserClient): Promise<WakeResearch> {
  const result = await client.read('wake_research');
  if (
    typeof result.prompt !== 'string' ||
    !result.prompt.trim() ||
    !object(result.report) ||
    !documentLink(result.documentation_url) ||
    !documentLink(result.contribution_url)
  )
    throw new Error(
      'The wake research resources could not be read. Reopen Button Buddy from your launcher and try again.',
    );
  return {
    prompt: result.prompt,
    report: result.report,
    documentation_url: result.documentation_url,
    contribution_url: result.contribution_url,
  };
}
