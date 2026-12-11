// Jest stand-in for `*.svg` imports (Metro's SVG transformer does not run under Jest).
import { View } from 'react-native';
import type { SvgProps } from 'react-native-svg';

const SvgMock = ({ testID }: SvgProps) => <View testID={testID} />;

export default SvgMock;
