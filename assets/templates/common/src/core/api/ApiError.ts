/** `session`: an authenticated request stayed unauthorized and the user was signed out. */
export type ApiErrorKind = 'config' | 'network' | 'timeout' | 'cancelled' | 'http' | 'parse' | 'session';

/** The only error type the API layer throws. `data` is the raw server body: never log it. */
export class ApiError extends Error {
  readonly kind: ApiErrorKind;
  readonly status?: number;
  readonly data?: unknown;

  constructor(kind: ApiErrorKind, message: string, details: { status?: number; data?: unknown } = {}) {
    super(message);
    this.name = 'ApiError';
    this.kind = kind;
    this.status = details.status;
    this.data = details.data;
  }
}

export const isApiError = (error: unknown): error is ApiError => error instanceof ApiError;

const USER_MESSAGES: Record<ApiErrorKind, string> = {
  config: 'The app is not configured correctly.',
  network: 'No connection. Check your network and try again.',
  timeout: 'The request took too long. Please try again.',
  cancelled: 'The request was cancelled.',
  http: 'Something went wrong. Please try again.',
  parse: 'Unexpected response from the server.',
  session: 'Your session has expired. Please sign in again.',
};

/** Safe, non-technical message for toasts and inline errors. */
export const getErrorMessage = (error: unknown): string => {
  if (!isApiError(error)) return USER_MESSAGES.http;
  return USER_MESSAGES[error.kind];
};
