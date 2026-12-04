import { explicitValuePattern, parseExplicitValue, parseLetterValue, scaleDecimal } from './engineering.js';

const resistanceUnit = {
  name: 'resistance',
  powers: new Map([
    ['R', 0], ['r', 0], ['K', 3], ['k', 3], ['M', 6], ['G', 9],
    ['m', -3], ['L', -3], ['l', -3],
  ]),
};

const capacitanceUnit = {
  name: 'capacitance',
  powers: new Map([
    ['p', -12], ['P', -12], ['n', -9], ['N', -9], ['u', -6], ['U', -6],
    ['μ', -6], ['m', -3], ['F', 0],
  ]),
};

const resistorValue = explicitValuePattern('[Ωω]|[oO][hH][mM][sS]?');
const capacitorValue = explicitValuePattern('[fF]|[fF][aA][rR][aA][dD][sS]?');

function parseResistorMarking(text) {
  const letterValue = parseLetterValue(text, 'RrKkMGmLl', resistanceUnit);
  if (letterValue) return letterValue;

  if (/^0{1,4}$/.test(text)) {
    return { value: 0, explanation: 'A zero marking identifies a zero-ohm jumper.' };
  }

  if (!/^[1-9]\d{2,3}$/.test(text)) return null;

  const digits = text.slice(0, -1);
  const multiplier = Number(text.at(-1));
  return {
    value: scaleDecimal(digits, multiplier),
    explanation: `The ${text.length}-digit resistor code represents ${digits} × 10^${multiplier} Ω.`,
  };
}

const capacitorMultipliers = [0, 1, 2, 3, 4, 5, 6, 7, -2, -1];

function parseCapacitorMarking(text) {
  const letterValue = parseLetterValue(text, 'pPnNuUμmF', capacitanceUnit);
  if (letterValue) return letterValue;

  const decimal = /^(\d)[Rr](\d)$/.exec(text);
  if (decimal) {
    const [, whole, fraction] = decimal;
    return {
      value: scaleDecimal(`${whole}.${fraction}`, -12),
      explanation: 'In this capacitor code, the R marks a decimal point in picofarads.',
    };
  }

  const code = /^([1-9]\d)(\d)([ABCDFGHJKMNPQSTZ])?$/.exec(text);
  if (!code) return null;

  const [, digits, suffix, tolerance] = code;
  const multiplier = capacitorMultipliers[Number(suffix)];
  const toleranceNote = tolerance ? ` The ${tolerance} is a tolerance code.` : '';
  return {
    value: scaleDecimal(digits, multiplier - 12),
    explanation: `The three-digit capacitor code represents ${digits} × 10^${multiplier} pF.${toleranceNote}`,
  };
}

export const components = [
  {
    type: 'resistor',
    label: 'Resistor',
    unit: 'Ω',
    allowsZero: true,
    parseExplicit: (text) => parseExplicitValue(text, resistorValue),
    parseMarking: parseResistorMarking,
    bareValuePower: 0,
    bareValueUnit: 'ohms',
    examples: [
      '22 Ω', '330Ω', '1 ohm', '560 Ohms', '6.8 kΩ', '47 KΩ', '3.3 kohm', '100 kiloohms',
      '2.2 MΩ', '0.47 megohm', '5 mΩ', '15 milliOhms', '8 µΩ', '1.2 GΩ', '0Ω', '0R',
      '15R', 'R22', '1R0', '6R8', '82r', '3k', '12K', '8K2', '2k7', '31K6', '1M',
      '2M2', '3G3', '100m', '0m20', 'L47', '4L7', '000', '100', '101', '103', '104',
      '220', '330', '473', '682', '1001', '3302', '4990', '6801', '8202',
    ],
  },
  {
    type: 'capacitor',
    label: 'Capacitor',
    unit: 'F',
    allowsZero: false,
    parseExplicit: (text) => parseExplicitValue(text, capacitorValue),
    parseMarking: parseCapacitorMarking,
    bareValuePower: -12,
    bareValueUnit: 'picofarads',
    examples: [
      '1 F', '2.7 farads', '220 pF', '33pf', '15 picofarads', '22nF', '47 NF',
      '470 nanofarads', '4.7uF', '22 µF', '0.1 μF', '100 microfarads', '2.2 mF',
      '0.5 millifarad', '33p', 'p47', '6p8', '15n', 'n82', '2n2', '10N', '470n',
      '0.1u', '1u0', '100μ', 'μ47', '3μ3', '2F7', '100', '101', '103', '104',
      '220', '330', '473', '682', '104J', '224K', '105M', '471G', '151K', '332J',
      '823Z', '919', '2R2',
    ],
  },
];
