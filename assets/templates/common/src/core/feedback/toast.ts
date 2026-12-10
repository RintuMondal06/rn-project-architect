import Toast from 'react-native-toast-message';

import { getErrorMessage } from '@/core/api/ApiError';

export type ToastKind = 'success' | 'error' | 'info';

/** App-wide toasts. Call from anywhere (hooks, mutations); the host is mounted in AppProviders. */
export const showToast = ({ kind = 'info', title, message }: { kind?: ToastKind; title: string; message?: string }) =>
  Toast.show({ type: kind, text1: title, text2: message });

/** Standard error toast with a safe, user-facing message. */
export const showErrorToast = (error: unknown, title = 'Error') =>
  showToast({ kind: 'error', title, message: getErrorMessage(error) });

export const hideToast = () => Toast.hide();

export { ToastHost } from './ToastHost';
