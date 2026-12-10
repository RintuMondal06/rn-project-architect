import { Dimensions } from 'react-native';

// TODO: set to the Figma frame size (width x height) once a design is supplied.
const BASE_WIDTH = 375;
const BASE_HEIGHT = 812;

// Tablets get more room, not giant phone UI: cap the scale factor.
const MAX_SCALE = 1.25;

// Short/long sides keep the factors stable across rotation.
const { width, height } = Dimensions.get('window');
const horizontalFactor = Math.min(Math.min(width, height) / BASE_WIDTH, MAX_SCALE);
const verticalFactor = Math.min(Math.max(width, height) / BASE_HEIGHT, MAX_SCALE);

/** Horizontal scale: widths, horizontal padding/margins. */
export const hs = (size: number): number => horizontalFactor * size;

/** Vertical scale: heights, vertical padding/margins. */
export const vs = (size: number): number => verticalFactor * size;

/** Moderate scale: font sizes, icons, radii. factor 0 = fixed, 1 = fully scaled. */
export const ms = (size: number, factor = 0.5): number => size + (hs(size) - size) * factor;
