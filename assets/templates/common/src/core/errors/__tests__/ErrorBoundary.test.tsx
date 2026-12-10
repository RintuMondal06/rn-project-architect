import { fireEvent, render, screen } from '@testing-library/react-native';
import { Text } from 'react-native';

import { logger } from '@/core/logging/logger';

import { ErrorBoundary } from '../ErrorBoundary';

let shouldThrow = true;
const Flaky = () => {
  if (shouldThrow) throw new Error('render failed');
  return <Text>Recovered</Text>;
};

describe('ErrorBoundary', () => {
  beforeEach(() => {
    shouldThrow = true;
    jest.spyOn(console, 'error').mockImplementation(() => undefined);
  });
  afterEach(() => jest.restoreAllMocks());

  it('shows the fallback, logs, and recovers on retry', async () => {
    const logError = jest.spyOn(logger, 'error');
    await render(
      <ErrorBoundary>
        <Flaky />
      </ErrorBoundary>,
    );

    expect(screen.getByText('Something went wrong')).toBeTruthy();
    expect(logError).toHaveBeenCalledWith('Unhandled render error', expect.objectContaining({ message: 'render failed' }));

    shouldThrow = false;
    await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
    expect(screen.getByText('Recovered')).toBeTruthy();
  });

  it('renders a custom fallback', async () => {
    await render(
      <ErrorBoundary fallback={() => <Text>Custom fallback</Text>}>
        <Flaky />
      </ErrorBoundary>,
    );
    expect(screen.getByText('Custom fallback')).toBeTruthy();
  });
});
