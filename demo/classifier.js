// The TF-IDF category model, calculated in the browser
// It does the same steps as scikit-learn in city_reports/tfidf.py

// Below this score the first category was right in only about half of the tuning reports
export const SURE_FROM = 0.5;

// Turn the downloaded file into quick lookups
export function prepareModel(file) {
  return {
    categories: file.categories,
    startValues: file.start_values,
    step: file.weight_step,
    importance: file.importance,
    // One byte per weight: first all categories of piece 0, then of piece 1, and so on
    weights: Int8Array.from(atob(file.weights), (letter) => letter.charCodeAt(0)),
    position: new Map(file.pieces.map((piece, index) => [piece, index])),
  };
}

// "Loch" becomes " l", "lo", "oc", ... with 2 to 5 letters. A space marks the start and the end
export function cutIntoPieces(word) {
  const letters = Array.from(` ${word} `);
  const pieces = [];
  for (let size = 2; size <= 5; size++) {
    if (letters.length <= size) {
      pieces.push(letters.join(""));
      break;
    }
    for (let start = 0; start + size <= letters.length; start++) {
      pieces.push(letters.slice(start, start + size).join(""));
    }
  }
  return pieces;
}

// Return all categories, the best one first, and the words that spoke most for it
export function classify(model, text) {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  const piecesOfWords = words.map((word) => cutIntoPieces(word).filter((piece) => model.position.has(piece)));

  // 1. Count each known piece
  const counts = new Map();
  for (const piece of piecesOfWords.flat()) counts.set(piece, (counts.get(piece) ?? 0) + 1);

  // 2. TF-IDF: a piece counts more if it is frequent here and rare in all other reports
  const values = new Map();
  for (const [piece, count] of counts) {
    values.set(piece, (1 + Math.log(count)) * model.importance[model.position.get(piece)]);
  }
  // Long and short messages must be comparable
  const length = Math.sqrt([...values.values()].reduce((sum, value) => sum + value * value, 0)) || 1;

  // 3. Add up the learned weights for each category
  const size = model.categories.length;
  const weight = (piece, category) => model.weights[model.position.get(piece) * size + category] * model.step;
  const sums = model.categories.map((_, category) => {
    let sum = model.startValues[category];
    for (const [piece, value] of values) sum += (value / length) * weight(piece, category);
    return sum;
  });

  // 4. Turn the sums into scores that add up to 1
  const highest = Math.max(...sums);
  const powers = sums.map((sum) => Math.exp(sum - highest));
  const total = powers.reduce((sum, power) => sum + power, 0);
  const results = model.categories
    .map((category, index) => ({ category, index, score: powers[index] / total }))
    .sort((a, b) => b.score - a.score);

  // Which words spoke for the best category? Share the part of each piece between its words
  const best = results[0].index;
  const parts = new Map();
  words.forEach((word, index) => {
    const part = piecesOfWords[index].reduce(
      (sum, piece) => sum + (values.get(piece) / length / counts.get(piece)) * weight(piece, best), 0);
    parts.set(word, (parts.get(word) ?? 0) + part);
  });
  const importantWords = [...parts]
    .map(([word, part]) => [word.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, ""), part])
    .filter(([word, part]) => word.length > 2 && part > 0)
    .sort((a, b) => b[1] - a[1])
    // Only words that are nearly as important as the first one
    .filter(([, part], index, all) => index < 3 && part > all[0][1] * 0.4)
    .map(([word]) => word);

  return { results: results.map(({ category, score }) => ({ category, score })), importantWords, knownPieces: counts.size };
}
