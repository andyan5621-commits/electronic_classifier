import { components } from './components.js';
import { decimalPattern, formatValue, scaleDecimal } from './engineering.js';
import { trainMarkingModel } from './marking-model.js';

const model = trainMarkingModel(components);

export function listComponents() {
  return components.map(({ type, label }) => ({ type, label }));
}

function candidateFor(component, parsed) {
  if (!parsed || !Number.isFinite(parsed.value)) return null;
  if (parsed.value === 0 && !component.allowsZero) return null;

  const { type, label, unit } = component;
  return {
    type,
    label,
    value: parsed.value,
    unit,
    display: formatValue(parsed.value, unit),
    explanation: parsed.explanation,
  };
}

function findCandidates(text, parser) {
  return components.flatMap((component) => {
    const candidate = candidateFor(component, component[parser](text));
    return candidate ? [candidate] : [];
  });
}

function parseBareValue(text, component) {
  const value = scaleDecimal(text, component.bareValuePower);
  if (value === null) return null;

  return candidateFor(component, {
    value,
    explanation: `The ${component.label.toLowerCase()} hint interprets a bare value in ${component.bareValueUnit}.`,
  });
}

export function classify(input, hint = 'auto') {
  const original = typeof input === 'string' ? input : '';
  const text = original.trim().normalize('NFC').replaceAll('µ', 'μ');
  const unrecognized = (message) => ({ status: 'unrecognized', input: original, candidates: [], message });

  if (!text) return unrecognized('Enter a component value or marking.');
  if (typeof hint === 'string') hint = hint.trim().toLowerCase();
  const selected = components.find(({ type }) => type === hint);
  if (!selected && hint !== 'auto') return unrecognized('Choose one of the supported component types.');

  const explicit = findCandidates(text, 'parseExplicit');
  const candidates = explicit.length ? explicit : findCandidates(text, 'parseMarking');
  const validForHint = selected ? candidates.filter(({ type }) => type === selected.type) : candidates;

  if (selected && !validForHint.length && !explicit.length) {
    const bare = parseBareValue(text, selected);
    if (bare) validForHint.push(bare);
  }

  if (!validForHint.length) {
    if (selected && candidates.length) {
      const knownTypes = candidates.map(({ label }) => label.toLowerCase()).join(' or ');
      return unrecognized(`The value matches ${knownTypes} notation. Check the component type or choose Auto.`);
    }
    if (!selected && decimalPattern.test(text)) {
      return unrecognized('Add a unit or choose a component type to interpret the bare number.');
    }
    return unrecognized('Use a supported component marking or enter a value with its unit.');
  }

  const predictedType = model.predict(text);
  // Shared numeric markings contain no text evidence that identifies the component.
  const preferredType = candidates.length > 1 && /^\d+$/.test(text) ? null : predictedType;
  if (validForHint.length > 1 && preferredType) {
    validForHint.sort((left, right) => Number(right.type === preferredType) - Number(left.type === preferredType));
  }

  const ambiguous = validForHint.length > 1;
  return {
    status: ambiguous ? 'ambiguous' : 'classified',
    input: original,
    candidates: validForHint,
    message: ambiguous
      ? 'This marking has more than one interpretation. Choose a component type if you know it.'
      : `${validForHint[0].label} value decoded.`,
    model: {
      method: model.method,
      trainingExamples: model.trainingExamples,
      preferredType,
    },
  };
}
