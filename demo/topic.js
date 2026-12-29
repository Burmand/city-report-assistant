// The topic: the model decides, but six small rules help with short messages. They fix what the model did not learn or learned wrong
import { NO_TOPIC, classify } from "./classifier.js";
import { BUILDING } from "./places.js";

// In a longer message, the model has enough words to decide alone
const SHORT_MESSAGE = 15;
// Below this score even two guesses are often wrong
export const ASK_BELOW = 0.25;

const word = (pattern) => `(?<![\\p{L}\\p{N}])(?:${pattern})(?![\\p{L}\\p{N}])`;

// 1. Problems inside a building. Nobody reports them to the city, so the model takes the drain of a shower for a street drain
const ROOM = "(?:im|in (?:der|dem|einer|einem|meiner|meinem|unserer|unserem)|auf (?:der|dem)) (?:keller|treppenhaus|hausflur|flur|küche|bad|badezimmer|wohnung|\\p{L}*zimmer|büro|dusche|badewanne|toilette|klo|wc|hörsaal|seminarraum|aufzug|fahrstuhl|waschküche|\\p{L}*schule|kita|mensa|cafete|cafeteria|kantine|bib|\\p{L}*bibliothek|krankenhaus|hotel|restaurant|kino|club|disco|turnhalle)";
const THING = "heizung|heizkörper|warmwasser|wasserhahn|steckdose|lichtschalter|\\p{L}*tischlampe|deckenlampe|waschbecken|dusche|badewanne|\\p{L}*maschine|backofen|herd|kühlschrank|drucker|kopierer|beamer|" +
  "\\p{L}*(?:kaffee|snack|getränke)automat|wlan|w-lan|internet|router|handy|laptop|computer|pc|fernseher|klingel|haustür|wohnungstür|zimmertür|toilette|klo|spüle|schrank|stuhl|tisch|bett";
// "Waschmaschine kaputt" is a problem at home. "Kaputte Waschmaschine" in a report is waste on the street
const BROKEN = "kaputt|defekt|geht|gehen|funktioniert|läuft|tropft|verstopft|klemmt|ausgefallen|undicht|spinnt|kalt";
const INSIDE = new RegExp(`${word(ROOM)}|${word(THING)}[^.!?\\n]{0,40}${word(BROKEN)}`, "iu");
// With one of these words, the problem can be outside: "Der Gully ist verstopft, das Wasser steht im Keller"
const OUTSIDE = /stra(?:ß|ss)e|str\.|weg(?!en)|steig|gull[yi]|kanal|laterne|ampel|baustelle|park|platz|baum|bäume|container|haltestelle|brücke|kreuzung|auto(?!mat)|fahrrad|draußen|öffentlich/iu;

// "Graffiti in der Grundschule" stays graffiti
const NOT_INSIDE = new Set(["Graffiti", "Spiel- und Bolzplätze", "Wilder Müll"]);

// 2. "Mein Fahrrad ist kaputt" is no report about the street. The rule needs the whole message: 0 of 64,550 real reports look like this
const MY_THING = /^\P{L}*(?:hallo\P{L}+)?mein(?:e|s)? (?!\p{L}*(?:straße|strasse|weg|platz|steig|laterne|gasse|viertel))\p{L}+ (?:ist|sind|geht|gehen|läuft|springt|hat|wurden?)(?: \p{L}+){0,2} (?:kaputt|defekt|nicht|an|platt|platten|leer|weg|geklaut|gestohlen|gebrochen|dreckig|schmutzig)\P{L}*$/iu;

// 3. The city repairs a loose or missing drain cover as a damaged street: 382 of 426 reports from January 2024 to March 2026
const COVER = /(?:kanal|gull[yi]|schacht)\p{L}*deckel\p{L}*/giu;
const BLOCKED = /verstopf|zugesetzt|läuft|überlauf|überfl|wasser|laub|matsch|schlamm|dreck|voll/iu;

// 4. Nothing is broken: "Die Ampel ist nicht kaputt", "Das Loch wurde repariert", "Der Müll ist weg". The message must end there,
// because most reports go on: "wurde repariert und ist wieder kaputt". With "aber", there is another problem
const SOLVED = "nicht (?:mehr )?(?:kaputt|defekt|beschädigt)|(?:geht|gehen|läuft|leuchtet|brennt|funktioniert) (?:jetzt |endlich )?(?:wieder|super|gut|prima|perfekt)|" +
  "(?:müll|dreck|loch|schlagloch|graffiti) ist (?:jetzt |endlich |wieder )?weg|(?:ist|sind) (?:jetzt |endlich |wieder ){0,2}(?:sauber|in ordnung)|" +
  "(?:wurden?|ist|sind) (?:(?:jetzt|schon|inzwischen|endlich|heute|gestern) )?(?:repariert|behoben)";
const NOT_BROKEN = new RegExp(`${word(SOLVED)}[\\s,.!]*(?:(?:vielen |schönen )?dank|danke)?[\\s.!]*$`, "iu");
const BUT = /(?<!\p{L})(?:aber|sondern|nur|trotzdem|obwohl)(?!\p{L})/iu;

// 5. "vor unserer Firma", "am Bahnhof" or "bei uns" says where, not what. "Hallo" and "danke" say nothing about it either
const NOT_THE_PROBLEM = new RegExp(word("(?:direkt )?(?:(?:vor|hinter|neben|an|in|bei|gegenüber)(?: von)? (?:meine[rmn]?|unsere[rmn]?|dem|der)|am|im|beim|vorm) (?:haustür|haus|tür|firma|büro|wohnung|laden|geschäft|arbeit|fenster|balkon|" + BUILDING + ")|bei (?:uns|mir)|um die ecke|hallo|moin|servus|guten (?:tag|morgen|abend)|(?:vielen |schönen )?dank|danke|bitte|toll|super|schon wieder|mal wieder|wieder"), "giu");

// 6. "Alles ist vermüllt" is litter. The model thinks of containers, but if a short report names none,
// 150 reports are about litter and only 29 about containers
const LITTERED = /\p{L}*(?:ver|zuge)m(?:ü|ue)llt\p{L}*/giu;
const CONTAINER = /[ck]ont|glas|kleider|papier|tonne|karton|pappe|flasche|sammel|standort|entsorg/iu;

// These words are in messages about all topics. In a long sentence, they would count more than the one word that matters
const FILLER = new RegExp(word("der|die|das|den|dem|des|ein|eine[rmns]?|ist|sind|war|es|ich|wir|man|mein(?:e[rmns]?)?|unser(?:e[rmns]?)?|hier|da|dort|so|sehr|total|ganz|voll(?= )|ziemlich|echt|immer|schon|auch|mal|und|dass|leider|(?:es )?(?:nervt|stört|ärgert)(?: mich)?|mich (?:nervt|stört|ärgert)|mir fällt auf|seit ich hier wohne|seit (?:gestern|heute|tagen|wochen|monaten|langem)|finde|warum|wieso|(?:und )?(?:niemand|keiner) (?:kümmert sich(?: darum)?|macht (?:was|etwas))|(?:bitte )?kümmern sie sich(?: darum)?"), "giu");

// The second look also corrects "kapput", and "loecher" or "strasse" from a keyboard without umlauts. The model knows "löcher" and "straße"
// Not after a, e or q, so "neue", "Mauer" and "Quelle" stay as they are
const withUmlauts = (word) => word.replaceAll("strasse", "straße").replace(/(?<![aeq])ue/g, "ü").replace(/oe/g, "ö").replace(/ae/g, "ä");
const correct = (word, hasUmlauts) => (hasUmlauts ? word : withUmlauts(word)).replace(/kap+ut+/g, "kaputt");
// The model reads small letters, so "Weg" is the same as "weg" (gone) for it. "Gehweg" is clear
const isPath = (text) => /(?<!\p{L})Weg(?!\p{L})/u.test(text) || /(?:^\s*|(?<!\p{L})(?:der|den|dem|einen?|einem|unser(?:e[nm])?) )weg(?!\p{L})/iu.test(text);

// The page marks these words
const findWords = (text, pattern) => [...text.matchAll(pattern)].map(({ 0: found, index }) => ({ text: found, start: index, end: index + found.length }));

// Put this category first. The scores stay as the model calculated them, so the app still asks a person to look
function choose(answer, category, importantWords) {
  const chosen = answer.results.find((result) => result.category === category);
  if (!chosen) return answer;
  return { ...answer, results: [chosen, ...answer.results.filter((result) => result !== chosen)], sure: true, importantWords };
}

// "Altes Auto" stays an old car, also if the model gets unsure because of the words that follow. The page shows a note then.
// But only while it is still the first guess: in real reports, the earlier topic is otherwise wrong in 3 of 4 cases
export function isStillFirstGuess({ results: [best] }, earlierTopic) {
  return best.category !== NO_TOPIC && best.category === earlierTopic && best.score >= ASK_BELOW;
}

export function findTopic(model, text) {
  const answer = classify(model, text);
  if (text.trim().split(/\s+/).length > SHORT_MESSAGE) return answer;
  const isOutside = OUTSIDE.test(text) || answer.sure && NOT_INSIDE.has(answer.results[0].category);
  if (INSIDE.test(text) && !isOutside || MY_THING.test(text) || NOT_BROKEN.test(text) && !BUT.test(text)) return choose(answer, NO_TOPIC, []);
  const covers = findWords(text, COVER);
  if (covers.length && !BLOCKED.test(text)) return choose(answer, "Defekte Oberfläche", covers);
  const littered = findWords(text, LITTERED);
  if (littered.length && answer.results[0].category === "Altkleider- und Glascontainer" && !CONTAINER.test(text)) return choose(answer, "Wilder Müll", littered);
  // A second look without these words, if the first answer is unsure or "no fitting topic"
  if (answer.sure && answer.results[0].category !== NO_TOPIC) return answer;
  const hide = (found) => " ".repeat(found.length);
  const rest = text.replace(NOT_THE_PROBLEM, hide).replace(FILLER, hide);
  const hasUmlauts = /[äöüß]/i.test(text);
  const hasPath = isPath(text);
  const second = classify(model, rest, (word) => (hasPath && word === "weg" ? "gehweg" : correct(word, hasUmlauts)));
  return second.sure ? second : answer;
}
