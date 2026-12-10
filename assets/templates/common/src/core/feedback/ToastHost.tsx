import { useSafeAreaInsets } from 'react-native-safe-area-context';
import Toast, { BaseToast, type BaseToastProps, type ToastConfig } from 'react-native-toast-message';

import { makeStyles } from '@/core/theme/useTheme';

type ToastKind = 'success' | 'error' | 'info';

const useStyles = makeStyles(({ colors }) => ({
  toast: { backgroundColor: colors.surface.raised },
  title: { color: colors.text.primary },
  message: { color: colors.text.secondary },
  success: { borderLeftColor: colors.status.success },
  error: { borderLeftColor: colors.status.error },
  info: { borderLeftColor: colors.action.primary },
}));

const ThemedToast = ({ kind, ...props }: BaseToastProps & { kind: ToastKind }) => {
  const styles = useStyles();
  return <BaseToast {...props} style={[styles.toast, styles[kind]]} text1Style={styles.title} text2Style={styles.message} />;
};

const toastOf = (kind: ToastKind) =>
  function KindToast(props: BaseToastProps) {
    return <ThemedToast kind={kind} {...props} />;
  };

const TOAST_CONFIG: ToastConfig = { success: toastOf('success'), error: toastOf('error'), info: toastOf('info') };

const EDGE_GAP = 8;

/** Toast host themed for light/dark, clear of the notch/Dynamic Island; mounted once inside SafeAreaProvider. */
export const ToastHost = () => {
  const insets = useSafeAreaInsets();
  return <Toast config={TOAST_CONFIG} topOffset={insets.top + EDGE_GAP} bottomOffset={insets.bottom + EDGE_GAP} />;
};
