// The topic: the model decides, but four small rules help with short messages. They fix what the model did not learn or learned wrong
import { NO_TOPIC, classify } from "./classifier.js";
import { BUILDING } from "./places.js";

// In a longer message, the model has enough words to decide alone
const SHORT_MESSAGE = 15;

const word = (pattern) => `(?<![\\p{L}\\p{N}])(?:${pattern})(?![\\p{L}\\p{N}])`;

// 1. Problems inside a building. Nobody reports them to the city, so the model takes the drain of a shower for a street drain
const ROOM = "(?:im|in (?:der|dem|einer|einem|meiner|meinem|unserer|unserem)|auf (?:der|dem)) (?:keller|treppenhaus|hausflur|flur|küche|bad|badezimmer|wohnung|\\p{L}*zimmer|büro|dusche|badewanne|toilette|klo|wc|hörsaal|seminarraum|aufzug|fahrstuhl|waschküche|\\p{L}*schule|kita|mensa|cafete|cafeteria|kantine|bib|\\p{L}*bibliothek|krankenhaus|hotel|restaurant|kino|club|disco|turnhalle)";
const THING = "heizung|heizkörper|warmwasser|wasserhahn|steckdose|lichtschalter|\\p{L}*tischlampe|deckenlampe|waschbecken|dusche|badewanne|\\p{L}*maschine|backofen|herd|kühlschrank|drucker|kopierer|beamer|" +
  "\\p{L}*(?:kaffee|snack|getränke)automat|wlan|w-lan|internet|router|handy|laptop|computer|pc|fernseher|klingel|haustür|wohnungstür|zimmertür|toilette|klo|spüle|schrank|stuhl|tisch|bett";
// "Waschmaschine kaputt" is a problem at home. "Kaputte Waschmaschine" in a report is waste on the street
const BROKEN = "kaputt|defekt|geht|gehen|funktioniert|läuft|tropft|verstopft|klemmt|ausgefallen|undicht|spinnt|kalt";
const INSIDE = new RegExp(`${word(ROOM)}|${word(THING)}[^.!?\\n]{0,40}${word(BROKEN)}`, "iu");
// With one of these words, the problem can be outside: "Der Gully ist verstopft, das Wasser steht im Keller"
const OUTSIDE = /stra(?:ß|ss)e|str\.|weg(?!en)|steig|gull[yi]|kanal|laterne|ampel|baustelle|park|platz|baum|bäume|container|haltestelle|brücke|kreuzung|auto(?!mat)|fahrrad|draußen/iu;

// 2. The city repairs a loose or missing drain cover as a damaged street: 382 of 426 reports from January 2024 to March 2026
const COVER = /(?:kanal|gull[yi]|schacht)\p{L}*deckel\p{L}*/giu;
const BLOCKED = /verstopf|zugesetzt|läuft|überlauf|überfl|wasser|laub|matsch|schlamm|dreck|voll/iu;

// 3. Nothing is broken: "Die Ampel ist nicht kaputt", "Das Loch wurde repariert". The message must end there,
// because most reports go on: "wurde repariert und ist wieder kaputt". With "aber", there is another problem
const SOLVED = "nicht (?:mehr )?(?:kaputt|defekt|beschädigt)|(?:geht|gehen|läuft|leuchtet|brennt|funktioniert) (?:jetzt |endlich )?wieder|" +
  "(?:wurden?|ist|sind) (?:(?:jetzt|schon|inzwischen|endlich|heute|gestern) )?(?:repariert|behoben)";
const NOT_BROKEN = new RegExp(`${word(SOLVED)}[\\s,.!]*(?:(?:vielen |schönen )?dank|danke)?[\\s.!]*$`, "iu");
const BUT = /(?<!\p{L})(?:aber|sondern|nur|trotzdem|obwohl)(?!\p{L})/iu;

// 4. "vor unserer Firma", "am Bahnhof" or "bei uns" says where, not what. "Hallo" and "danke" say nothing about it either
const NOT_THE_PROBLEM = new RegExp(word("(?:direkt )?(?:(?:vor|hinter|neben|an|in|bei|gegenüber)(?: von)? (?:meine[rmn]?|unsere[rmn]?|dem|der)|am|im|beim|vorm) (?:haustür|haus|tür|firma|büro|wohnung|laden|geschäft|arbeit|fenster|balkon|" + BUILDING + ")|bei (?:uns|mir)|um die ecke|hallo|moin|servus|guten (?:tag|morgen|abend)|(?:vielen |schönen )?dank|danke|bitte|toll|super|schon wieder|mal wieder|wieder"), "giu");

// On a keyboard without umlauts, people write "loecher" and "strasse". The model knows "löcher" and "straße"
// Not after a, e or q, so "neue", "Mauer" and "Quelle" stay as they are
const withUmlauts = (word) => word.replaceAll("strasse", "straße").replace(/(?<![aeq])ue/g, "ü").replace(/oe/g, "ö").replace(/ae/g, "ä");

// Put this category first. The scores stay as the model calculated them, so the app still asks a person to look
function choose(answer, category, importantWords) {
  const chosen = answer.results.find((result) => result.category === category);
  if (!chosen) return answer;
  return { ...answer, results: [chosen, ...answer.results.filter((result) => result !== chosen)], sure: true, importantWords };
}

export function findTopic(model, text) {
  const answer = classify(model, text);
  if (text.trim().split(/\s+/).length > SHORT_MESSAGE) return answer;
  if (INSIDE.test(text) && !OUTSIDE.test(text) || NOT_BROKEN.test(text) && !BUT.test(text)) return choose(answer, NO_TOPIC, []);
  const covers = [...text.matchAll(COVER)].map(({ 0: found, index }) => ({ text: found, start: index, end: index + found.length }));
  if (covers.length && !BLOCKED.test(text)) return choose(answer, "Defekte Oberfläche", covers);
  // A second look, if the first answer is unsure or "no fitting topic"
  const noTopic = answer.results[0].category === NO_TOPIC;
  if (answer.sure && !noTopic) return answer;
  const rest = noTopic ? text.replace(NOT_THE_PROBLEM, (found) => " ".repeat(found.length)) : text;
  const second = classify(model, rest, /[äöüß]/i.test(text) ? undefined : withUmlauts);
  // "Hallo" alone leaves nothing to read
  return second.knownPieces && (noTopic || second.sure) ? second : answer;
}
