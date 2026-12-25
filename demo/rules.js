// Find the place and the danger with simple rules, the same as in city_reports/simple_rules.py
// JavaScript does not count ä, ö, ü and ß as letters in \b and \w, so the borders are written out
const LETTER = "[\\p{L}\\p{N}_]";
const START = `(?<!${LETTER})`;
const END = `(?!${LETTER})`;
// "weg" also finds "Weg" and "WEG"
const anyCase = (words) => words.map((word) =>
  Array.from(word).map((letter) => letter === "ß" ? "ß" : `[${letter}${letter.toUpperCase()}]`).join("")).join("|");

const ENDING = `(?:${anyCase(["straße", "strasse"])}|${anyCase(["str"])}${END}\\.?|${anyCase(
  ["weg", "platz", "allee", "ring", "gasse", "ufer", "damm", "markt", "gürtel", "wall", "brücke", "park"])})`;
const HOUSE_NUMBER = `(?:\\s?\\d{1,3}(?:\\s?[a-z]${END})?(?!\\d))?`;
const SMALL_WORD = "(?:D(?:er|ie|as|en|em|iese[rsnm]?)|I[mn]|A[mn]|Auf|Vom|Zum|Zur|Eine?[rnm]?|Unsere?[rnm]?|Jede[rn]?|Ganze|Bitte)";
// "Kalker" in "Kalker Hauptstraße" or "Bergisch" in "Bergisch Gladbacher Straße"
const CITY_WORD = `(?:(?!(?:${SMALL_WORD}|Hier|Leider|Hinter|Unter|Über|Aber|Immer|Wieder|Seiner|Ihrer)${END})` +
  "[A-ZÄÖÜ][\\p{L}\\p{N}_\\-]*(?:er|isch) )";
const STREET = new RegExp(
  // "Musterstraße 5" or "Anna-Muster-Str. 5"
  `${START}${CITY_WORD}?[A-ZÄÖÜ][\\p{L}\\p{N}_\\-]*${ENDING}${END}${HOUSE_NUMBER}` +
  // "Beispieler Straße 5", but not "Die Straße" or "Im Park"
  `|${START}${CITY_WORD}?(?!${SMALL_WORD}${END})[A-ZÄÖÜ][\\p{L}\\p{N}_\\-]+ ${ENDING}${END}${HOUSE_NUMBER}`, "gu");
// These words look like street names, but they do not say where the place is
const NOT_A_NAME = new RegExp(
  "^(?!hauptstra(?:ß|ss)e\\s?\\d)(?:(?:geh|rad|fu(?:ß|ss)|fahrrad|schul|bürger|fu(?:ß|ss)gänger|wald|feld)?(?:über)?weg" +
  "|(?:park|spiel|bolz|sport|stell|kinderspiel|markt)?platz|(?:einbahn|haupt|neben|spiel|fahrrad)?stra(?:ß|ss)e" +
  `|sackgasse|(?:fu(?:ß|ss)gänger|autobahn|eisenbahn)?brücke|(?:super)?markt|park|ufer)${END}`, "iu");
const DANGER = new RegExp(
  `(?<!keine )gefahr|(?<!un)gefähr|stolper|sturz|stürz|verletz|unfall|scherben|${START}loch|löcher|schlagl` +
  `|stromkabel|offene[nmrs]? kabel|kabel häng|${START}baum${END}[^.!?]{0,40}gefallen`, "iu");

// The first street name with a house number, or else the first street name
export function findPlace(text) {
  const places = [...text.matchAll(STREET)].map(([found]) => found.trim()).filter((found) => !NOT_A_NAME.test(found));
  return places.find((place) => /\d/.test(place)) ?? places[0] ?? null;
}

// The first danger word in the text, or null
export function findDangerWord(text) {
  return text.match(DANGER)?.[0] ?? null;
}
