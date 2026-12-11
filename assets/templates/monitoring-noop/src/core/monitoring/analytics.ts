// @rn-architect:monitoring-noop - no analytics vendor chosen at setup (Firebase declined).
type EventParams = Record<string, string | number | boolean>;

export type Analytics = {
  /** snake_case event names; no personal data in params. */
  track: (name: string, params?: EventParams) => void;
  /** Route pattern, not the concrete URL (no ids or personal data). */
  screen: (name: string) => void;
  setUser: (id: string | null) => void;
  setEnabled: (enabled: boolean) => void;
};

const ignore = (): void => undefined;

/**
 * App-owned analytics API, currently a no-op. Callers (screen tracking, features) keep using it unchanged;
 * to add a vendor implement these methods here, or set `"firebase": true` in .rn-architect/blueprint.json and rerun
 * `scaffold.py generate --refresh` (this file is then replaced by the Firebase version).
 */
export const analytics: Analytics = { track: ignore, screen: ignore, setUser: ignore, setEnabled: ignore };
