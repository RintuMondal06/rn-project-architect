import { FONT_FAMILIES, fontStyle } from '../fonts';

describe('fonts', () => {
  const original = { ...FONT_FAMILIES };
  afterEach(() => Object.assign(FONT_FAMILIES, original));

  it('uses the system font at the requested weight when no family is set', () => {
    FONT_FAMILIES.semibold = undefined;
    expect(fontStyle('semibold')).toEqual({ fontWeight: '600' });
  });

  it('uses the custom family alone, never with fontWeight', () => {
    FONT_FAMILIES.bold = 'Inter-Bold';
    expect(fontStyle('bold')).toEqual({ fontFamily: 'Inter-Bold' });
  });
});
