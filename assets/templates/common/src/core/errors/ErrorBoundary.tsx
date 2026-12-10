import { Component, type ErrorInfo, type ReactNode } from 'react';
import { Pressable, Text, View } from 'react-native';

import { logger } from '@/core/logging/logger';
import { crashReporter } from '@/core/monitoring/crashReporter';
import { makeStyles } from '@/core/theme/useTheme';

type ErrorBoundaryProps = {
  children: ReactNode;
  /** Custom fallback; receives a reset callback that re-renders the children. */
  fallback?: (reset: () => void) => ReactNode;
};

type ErrorBoundaryState = { hasError: boolean };

/** Catches render errors below it. Wrap the app root (done in AppProviders) and risky subtrees. */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    // Log first: the logger's breadcrumb then travels with this report.
    logger.error('Unhandled render error', {
      name: error.name,
      message: error.message,
      componentStack: info.componentStack ?? undefined,
    });
    crashReporter.recordError(error, 'render');
  }

  private reset = () => this.setState({ hasError: false });

  render() {
    if (!this.state.hasError) return this.props.children;
    return this.props.fallback ? this.props.fallback(this.reset) : <DefaultFallback onRetry={this.reset} />;
  }
}

// Neutral system fallback, not product UI: restyle once a design exists.
const DefaultFallback = ({ onRetry }: { onRetry: () => void }) => {
  const styles = useStyles();
  return (
    <View style={styles.container} accessibilityRole="alert">
      <Text style={styles.title}>Something went wrong</Text>
      <Pressable accessibilityRole="button" onPress={onRetry} style={styles.button} hitSlop={8}>
        <Text style={styles.buttonLabel}>Try again</Text>
      </Pressable>
    </View>
  );
};

const useStyles = makeStyles(({ colors, spacing, radius, typography }) => ({
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: spacing.md,
    padding: spacing.lg,
    backgroundColor: colors.surface.default,
  },
  title: { color: colors.text.primary, fontSize: typography.size.lg, fontWeight: '600' },
  button: {
    minHeight: 44,
    justifyContent: 'center',
    paddingHorizontal: spacing.lg,
    borderRadius: radius.md,
    backgroundColor: colors.action.primary,
  },
  buttonLabel: { color: colors.action.onPrimary, fontSize: typography.size.md },
}));
