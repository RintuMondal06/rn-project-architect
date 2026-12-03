import { NavigationContainer } from '@react-navigation/native';

import { AppProviders } from '@/core/providers/AppProviders';
import { RootNavigator } from '@/navigation/RootNavigator';

export const App = () => (
  <AppProviders>
    <NavigationContainer>
      <RootNavigator />
    </NavigationContainer>
  </AppProviders>
);
