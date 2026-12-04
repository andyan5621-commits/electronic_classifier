// Identification heads supply either a measured value in base units or a resolved
// catalog part number. Physical outlet confirmation stays with the controller.
export function routeIdentification(part, bins) {
  const { type, display, value, partNumber } = part ?? {};
  const measured = Number.isFinite(value);
  const catalogued = typeof partNumber === 'string' && partNumber.trim().length > 0;
  if (!type || !display || measured === catalogued) {
    return { binId: 0, status: 'review', type: 'unknown', display: 'Unresolved',
      message: part?.message || 'The station could not identify this part.' };
  }
  const matches = bins.filter(bin => {
    if (bin.id === 0 || bin.type !== type) return false;
    if (catalogued) return bin.partNumber === partNumber;
    return Number.isFinite(bin.nominal) && Math.abs(value / bin.nominal - 1) <= bin.tolerance + 1e-12;
  });
  const match = matches.length === 1 ? matches[0] : null;
  const identity = measured ? { type, display, value } : { type, display, partNumber };
  if (!match) {
    return { ...identity, binId: 0, status: 'review',
      message: matches.length ? 'More than one bin accepts this reading.' :
        measured ? 'No configured bin accepts this value.' : 'No configured bin accepts this part number.' };
  }
  return { ...identity, binId: match.id, status: 'sorted',
    message: measured ? `Within ±${match.tolerance * 100}% of ${match.display}.` : `Matched catalog part ${partNumber}.` };
}
