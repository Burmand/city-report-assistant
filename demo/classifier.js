// The TF-IDF category model, calculated in the browser
// It does the same steps as scikit-learn in city_reports/tfidf.py

// Below this score the first category was right in only about half of the tuning reports
const SURE_FROM = 0.5;
// The model also learned messages that belong to no topic, for example about noise or parked cars
export const NO_TOPIC = "Kein passendes Thema";
// "Loch" alone brings about 4 points for a topic, "Hallo" about 0
const CLEAR_POINTS = 3;
// From this score on, "no fitting topic" is clear, although "Radweg" in "Falschparker auf dem Radweg" speaks for a topic
const NO_TOPIC_FROM = 0.8;

// The model counts parts of words, so it cannot understand "kein". Without waste or holes there is no such problem
const NEGATED = /(?<!\p{L})(?:(?:hier|da|dort) )?(?:liegt |liegen )?kein(?:e|en|erlei)? (?:müll|abfall|dreck|unrat|sperrmüll|schlagl(?:och|öcher)|loch|löcher|graffiti|schmierereien|scherben)(?!\p{L})/giu;

// These words are never marked on the page, because they say nothing about the topic
const SMALL_WORDS = new Set((
  "aber alle alles als auch auf aus bei beim bin bis bitte da damit dann das dass dem den der des die dies diese dieser doch dort durch ein eine einem " +
  "einen einer es etwa für ganz gestern gibt haben hat heute hier ich ihr ihre immer ist jahr jahren jede jeden jemand jetzt kann kein keine lange liegen " +
  "liegt mal man mehr mehrere mein meine mich mir mit monat monate monaten nach nicht noch nur ob oder ohne schon sehr seit sich sie sind stehen steht " +
  "tag tage tagen um und uns unser unsere unter viel vom von vor war wegen weil wenn wer wieder wir wird wo woche wochen wurde zu zum zur zwei zwischen " +
  "über"
).split(" "));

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

// Only a sure answer is filled in. If not, the page shows guesses
export function isSure([best, second]) {
  if (best.score < SURE_FROM) return false;
  // The page never says "no fitting topic" if the words speak clearly for a topic
  return best.category !== NO_TOPIC || second.points < CLEAR_POINTS || best.score >= NO_TOPIC_FROM;
}

// Return all categories, the best one first, and the words that spoke most for it
// "spell" can change the spelling of a word before the model reads it
export function classify(model, message, spell = (word) => word) {
  const text = message.replace(NEGATED, (words) => " ".repeat(words.length));
  // Everything between two spaces is one word. Its position is needed to mark it on the page
  const words = [...text.matchAll(/\S+/g)].map(({ 0: word, index }) => ({ word, index }));
  const piecesOfWords = words.map(({ word }) => cutIntoPieces(spell(word.toLowerCase())).filter((piece) => model.position.has(piece)));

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
    .map((category, index) => ({ category, index, score: powers[index] / total, points: sums[index] - model.startValues[index] }))
    .sort((a, b) => b.score - a.score);

  // Which words spoke for the best category? Share the part of each piece between its words
  const best = results[0].index;
  const importantWords = words
    .map(({ word, index }, position) => {
      const part = piecesOfWords[position].reduce(
        (sum, piece) => sum + (values.get(piece) / length / counts.get(piece)) * weight(piece, best), 0);
      // Without the comma or the dot
      const [inner] = word.match(/[\p{L}\p{N}].*[\p{L}\p{N}]/u) ?? [""];
      const start = index + word.indexOf(inner);
      return { text: inner, part, start, end: start + inner.length };
    })
    .filter(({ text: word, part }) => word.length > 2 && part > 0 && !SMALL_WORDS.has(word.toLowerCase()))
    .sort((a, b) => b.part - a.part)
    // Only words that are nearly as important as the first one
    .filter(({ part }, position, all) => position < 3 && part > all[0].part * 0.4);

  // "Hier liegt" has no word that speaks for a topic
  const sure = isSure(results) && (results[0].category === NO_TOPIC || importantWords.length > 0);
  return { results: results.map(({ category, score, points }) => ({ category, score, points })), sure, importantWords, knownPieces: counts.size };
}
