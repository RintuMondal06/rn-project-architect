type LogLevel = 'debug' | 'info' | 'warn' | 'error';
type LogContext = Record<string, unknown>;

const LEVEL_ORDER: Record<LogLevel, number> = { debug: 0, info: 1, warn: 2, error: 3 };
const MIN_LEVEL: LogLevel = __DEV__ ? 'debug' : 'warn';
const SENSITIVE_KEY = /token|password|secret|authorization|otp|cookie/i;

// Shallow redaction only: do not log nested payloads that may hold secrets.
const redact = (context: LogContext): LogContext =>
  Object.fromEntries(
    Object.entries(context).map(([key, value]) => [
      key,
      SENSITIVE_KEY.test(key) ? '[redacted]' : value,
    ]),
  );

const write = (level: LogLevel, message: string, context?: LogContext) => {
  if (LEVEL_ORDER[level] < LEVEL_ORDER[MIN_LEVEL]) return;
  const method = level === 'debug' ? 'log' : level;
  const args = context ? [redact(context)] : [];
  // eslint-disable-next-line no-console
  console[method](`[${level}] ${message}`, ...args);
};

export const logger = {
  debug: (message: string, context?: LogContext) => write('debug', message, context),
  info: (message: string, context?: LogContext) => write('info', message, context),
  warn: (message: string, context?: LogContext) => write('warn', message, context),
  error: (message: string, context?: LogContext) => write('error', message, context),
};
