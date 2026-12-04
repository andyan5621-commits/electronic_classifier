export const DECIMAL = String.raw`\+?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][+-]?\d+)?`;

export const decimalPattern = new RegExp(`^${DECIMAL}$`);

const engineeringPrefixes = new Map([
  [-30, 'q'], [-27, 'r'], [-24, 'y'], [-21, 'z'], [-18, 'a'], [-15, 'f'],
  [-12, 'p'], [-9, 'n'], [-6, 'µ'], [-3, 'm'], [0, ''], [3, 'k'],
  [6, 'M'], [9, 'G'], [12, 'T'], [15, 'P'], [18, 'E'], [21, 'Z'],
  [24, 'Y'], [27, 'R'], [30, 'Q'],
]);

const prefixPowers = new Map(
  Array.from(engineeringPrefixes, ([power, symbol]) => [symbol.normalize('NFKC'), power]),
);

for (const [symbol, power] of [
  ['c', -2], ['d', -1], ['da', 1], ['h', 2],
  ['K', 3], ['N', -9], ['u', -6], ['U', -6],
]) {
  prefixPowers.set(symbol, power);
}

const namedPrefixPowers = new Map([
  ['quecto', -30], ['ronto', -27], ['yocto', -24], ['zepto', -21],
  ['atto', -18], ['femto', -15], ['pico', -12], ['nano', -9],
  ['micro', -6], ['milli', -3], ['centi', -2], ['deci', -1],
  ['deca', 1], ['deka', 1], ['hecto', 2], ['kilo', 3], ['mega', 6],
  ['meg', 6], ['giga', 9], ['tera', 12], ['peta', 15], ['exa', 18],
  ['zetta', 21], ['yotta', 24], ['ronna', 27], ['quetta', 30],
]);

export function scaleDecimal(text, power = 0) {
  if (!decimalPattern.test(text)) return null;

  const [coefficient, exponent = '0'] = text.replace(',', '.').split(/[eE]/);
  const value = Number(`${coefficient}e${Number(exponent) + power}`);

  if (!Number.isFinite(value)) return null;
  if (value === 0 && /[1-9]/.test(coefficient)) return null;
  return value;
}

export function explicitValuePattern(unitPattern) {
  return new RegExp(`^(${DECIMAL})\\s*([A-Za-zμ]*)\\s*(?:${unitPattern})$`);
}

export function parseExplicitValue(text, pattern) {
  const match = pattern.exec(text);
  if (!match) return null;

  const [, amount, prefix] = match;
  const power = prefixPowers.get(prefix) ?? namedPrefixPowers.get(prefix.toLowerCase());
  if (power === undefined) return null;

  const value = scaleDecimal(amount, power);
  if (value === null) return null;

  return {
    value,
    explanation: prefix ? 'Uses the written unit and its SI prefix.' : 'Uses the written unit.',
  };
}

export function parseLetterValue(text, letters, unit) {
  const suffix = new RegExp(`^(${DECIMAL})\\s*([${letters}])$`).exec(text);
  if (suffix) {
    const [, amount, letter] = suffix;
    const value = scaleDecimal(amount, unit.powers.get(letter));
    if (value === null) return null;
    return { value, explanation: `The ${letter} suffix gives the ${unit.name} scale.` };
  }

  const infix = new RegExp(`^(\\d*)([${letters}])(\\d+)$`).exec(text);
  if (!infix) return null;

  const [, whole, letter, fraction] = infix;
  const value = scaleDecimal(`${whole || '0'}.${fraction}`, unit.powers.get(letter));
  if (value === null) return null;
  return {
    value,
    explanation: `The ${letter} marks the decimal point and the ${unit.name} scale.`,
  };
}

export function formatValue(value, unit) {
  if (value === 0) return `0 ${unit}`;

  const [coefficient, exponentText] = value.toExponential().split('e');
  const exponent = Number(exponentText);
  const engineeringExponent = Math.floor(exponent / 3) * 3;
  const prefix = engineeringPrefixes.get(engineeringExponent);
  if (prefix === undefined) return `${value.toExponential()} ${unit}`;

  const amount = Number(`${coefficient}e${exponent - engineeringExponent}`);
  return `${amount} ${prefix}${unit}`;
}
