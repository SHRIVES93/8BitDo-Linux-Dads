// Static-only development/CI server. Production uses the authenticated Python
// service; this server has no API and never controls hardware or preferences.
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { resolve, extname } from 'node:path';
const port = Number(process.env.BUTTON_BUDDY_PREVIEW_PORT || 4173);
const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.webp': 'image/webp',
  '.png': 'image/png',
  '.txt': 'text/plain; charset=utf-8',
};
createServer(async (request, response) => {
  try {
    const path = new URL(request.url, `http://127.0.0.1:${port}`).pathname;
    let file;
    if (path === '/') file = resolve('dist/index.html');
    else if (['/assets/app.js', '/assets/app.css', '/THIRD_PARTY_LICENSES.txt'].includes(path))
      file = resolve('dist', '.' + path);
    else if (/^\/assets\/steam-(controller|chords|menu|binding)\.webp$/.test(path))
      file = resolve('..', '.' + path);
    else if (
      /^\/assets\/(controllers\/[a-z0-9-]+\.png|mascot\/dad\.png|8bitdo-linux-icon\.png)$/.test(
        path,
      )
    )
      file = resolve('..', '.' + path);
    if (request.method !== 'GET' || !file) {
      response.writeHead(404).end('Not found');
      return;
    }
    const data = await readFile(file);
    response.writeHead(200, {
      'Content-Type': types[extname(file)] || 'application/octet-stream',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
      'Content-Security-Policy':
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
    });
    response.end(data);
  } catch {
    response.writeHead(404).end('Not found');
  }
}).listen(port, '127.0.0.1', () =>
  process.stdout.write(`Static preview on http://127.0.0.1:${port}\n`),
);
