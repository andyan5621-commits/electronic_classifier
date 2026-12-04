function featuresFor(text) {
  const normalized = `^${text.replace(/\s+/g, '').replace(/\d/g, '#')}$`;
  const features = [];

  for (const size of [1, 2, 3]) {
    for (let index = 0; index <= normalized.length - size; index += 1) {
      features.push(normalized.slice(index, index + size));
    }
  }
  return features;
}

export function trainMarkingModel(components) {
  const vocabulary = new Set();
  let trainingExamples = 0;

  const classes = components.map(({ type, examples }) => {
    const counts = new Map();
    let total = 0;

    for (const example of examples) {
      trainingExamples += 1;
      for (const feature of featuresFor(example.normalize('NFC').replaceAll('µ', 'μ'))) {
        vocabulary.add(feature);
        counts.set(feature, (counts.get(feature) ?? 0) + 1);
        total += 1;
      }
    }

    return { type, counts, total };
  });

  return {
    method: 'Character n-gram naive Bayes',
    trainingExamples,
    predict(text) {
      const features = featuresFor(text).filter((feature) => vocabulary.has(feature));
      const rankings = classes.map(({ type, counts, total }) => {
        const denominator = total + vocabulary.size;
        const logLikelihood = features.reduce((sum, feature) => {
          const count = counts.get(feature) ?? 0;
          return sum + Math.log((count + 1) / denominator);
        }, 0);
        return { type, score: logLikelihood / features.length };
      });

      rankings.sort((left, right) => right.score - left.score);
      const [best, next] = rankings;
      // Weak evidence leaves the model without a preference. Scores are not probabilities.
      return best && next && best.score - next.score > 0.15 ? best.type : null;
    },
  };
}
