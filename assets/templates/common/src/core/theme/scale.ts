import { Dimensions } from 'react-native';

// TODO: set to the Figma frame size (width x height) once a design is supplied.
const BASE_WIDTH = 375;
const BASE_HEIGHT = 812;

const { width, height } = Dimensions.get('window');
const shortSide = Math.min(width, height);
const longSide = Math.max(width, height);

/** Horizontal scale: widths, horizontal padding/margins. */
export const hs = (size: number): number => (shortSide / BASE_WIDTH) * size;

/** Vertical scale: heights, vertical padding/margins. */
export const vs = (size: number): number => (longSide / BASE_HEIGHT) * size;

/** Moderate scale: font sizes, icons, radii. factor 0 = fixed, 1 = fully scaled. */
export const ms = (size: number, factor = 0.5): number => size + (hs(size) - size) * factor;
