import { createContext, useContext } from 'react';
import type { BrowserClient, ClientState } from './client.js';
import type { Confirmation } from './components.js';
import type { Catalog, Data, Profile, Profiles, Target } from './types.js';

export type View = 'home' | 'setup' | 'controllers' | 'settings' | 'bluetooth' | 'history' | 'help';
export interface AppContextValue {
  client: BrowserClient;
  connection: ClientState;
  canChange: boolean;
  catalog: Catalog | null;
  profiles: Profiles;
  status: Data | null;
  selected: Profile | null;
  target: Target | null;
  setTarget: (target: Target | null) => void;
  navigate: (view: View, profile?: Profile | null) => void;
  refresh: () => Promise<void>;
  refreshProfiles: () => Promise<void>;
  run: <T = Data>(action: string, parameters?: Data, label?: string) => Promise<T | null>;
  report: (error: unknown) => void;
  message: (message: string) => void;
  confirm: (request: Confirmation) => void;
}
export const AppContext = createContext<AppContextValue | null>(null);
export function useApp(): AppContextValue {
  const value = useContext(AppContext);
  if (!value) throw new Error('App context missing');
  return value;
}
