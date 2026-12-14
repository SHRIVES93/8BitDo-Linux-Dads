import { createRoot } from 'react-dom/client';
import { App, ErrorBoundary } from './App.js';
import { BrowserClient, takeLaunchToken } from './client.js';

// Do this before rendering or starting any asynchronous work. Launch secrets
// never enter storage, error text, resource URLs, logs or browser history.
const token = takeLaunchToken(window.location, window.history);
const client = new BrowserClient();
const session = client.session(token);
// Attach immediately: initial failure is presented by App, not an unhandled
// promise rejection in the console before React mounts.
void session.catch(() => {});
const root = document.getElementById('root');
if (root)
  createRoot(root).render(
    <ErrorBoundary>
      <App client={client} session={session} />
    </ErrorBoundary>,
  );
