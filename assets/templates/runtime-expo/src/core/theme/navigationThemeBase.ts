// expo-router bundles its own React Navigation: theme objects and providers must come from it to reach its navigators.
export {
  DarkTheme,
  DefaultTheme,
  ThemeProvider,
  useTheme as useNavigatorTheme,
  type Theme as NavigationTheme,
} from 'expo-router';
