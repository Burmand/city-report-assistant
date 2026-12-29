// Is there already something to answer? A pause in the middle of a sentence is not the end of the message
import { LITTLE_PLACE } from "./places.js";

const ARTICLE = "der|die|das|den|dem|des|(?:k?ein|mein|dein|sein|ihr|unser)(?:e[rmns]?)?|unsre[rmns]?|diese[rmns]?|jede[rmns]?";
const WHERE = "auf|in|an|vor|hinter|neben|unter|über|bei|zwischen|gegenüber|richtung|am|im|beim|vom|vorm|hinterm|unterm|ins|ans";
// "altes", "kaputte", "gefährlicher", "abgestelltes": a describing word with an ending needs a noun behind it
// But "Gehwegplatten" or "Umlaufgitter" only look like one, because "gesperrten" ends the same way
const NOUN = "\\p{L}*(?:platten?|gittern?|kasten|kästen|pfosten|plaketten?|ketten?|geräten?|gerüsten?|fahrten|behältern?|anzeigen?|breiten?|seiten?|zweigen?|spendern?|resten?|wochenenden?|steigen?|geschäften?|schaften|keiten|pflaster|kanister|schnitten?|obdachlosen?|jugendlichen?|fahrenden?|mieter|leute|geschichten?|gewitter)";
// "Bitte reinigen" and "besser beleuchten" are finished, although these verbs end like "schmutzigen" and "beleuchteten"
const VERB = "marode|leise|müde|böse|öde|\\p{L}*(?:reinigen|seitigen|ledigen|festigen|gradigen|zeigen|steigen|leuchten|arbeiten|achten|richten)";
const DESCRIBES = `(?!(?:${NOUN}|${VERB})(?!\\p{L}))` + "(?:(?:riesen)?gro(?:ß|ss)|größer|größt|klein|alt|älter|neu|kaputt|defekt|tief|wild|lang|länger|kurz|hoh|höher|breit|schmal|schwer|dick|rot|blau|grün|gelb|schwarz|wei(?:ß|ss)|grau|braun|weiter|ander|mehrer|viel|all|beid|ganz|halb|erst|zweit|dritt|letzt|nächst|" +
  "stark|massiv|komplett|total|extrem|link|recht|falsch|lose|locker|offen|leer|nass|glatt|platt|schief|scharf|spitz|morsch|marod|laut|tot|gut|schlecht|schlimm|schön|toll|lieb|ries|zahlreich|illegal|" +
  "\\p{L}{2,}(?:ig|lich|isch|bar|los|haft|voll|end|iert)|(?:un)?(?:ge|be|ver|zer|ent|über|unter)\\p{L}{2,}(?:t|en)|(?:ab|an|auf|aus|ein|um|zu|weg|herum|herunter|runter|zusammen)ge\\p{L}{2,}(?:t|en))e[rmns]?|\\p{L}*dunkle[rmns]?|lila|rosa";
// These words also need another word: "Auf dem Radweg ist", "Müll und"
const WAITING = `${ARTICLE}|${WHERE}|von|mit|für|durch|seit|wegen|ohne|gegen|zur|zum|nach|und|oder|aber|dass|weil|wenn|ist|sind|war|wurden?|hat|haben|habe|gibt|sehr|so|zwei|drei|vier|fünf|viel|mehr|etwa|circa|ca`;
// These words name no problem: "Hallo, bei uns gibt es seit gestern". "Der Gehweg" says only where, so the page waits for "ist dreckig"
const EMPTY = `${WAITING}|ich|wir|er|sie|es|man|mir|uns|mich|sich|jemand|hier|da|dort|leider|bitte|schon|noch|wieder|mal|immer|auch|nur|gerade|eben|also|dann|ja|heute|gestern|morgens?|abends?|nachts?|täglich|ständig|` +
  "tag(?:en?)?|wochen?|monat(?:en?)?|jahr(?:en?)?|stunden?|zeit|\\d+|hallo|hi|hey|moin|servus|guten|liebe[rs]?|sehr|geehrte[rs]?|damen|herren|danke|möchten?|will|wollte|würden?|kann|können|könnten?|wohnen?|schreiben?|melden|there|the|is|a|meldung|problem|" +
  "liegt|liegen|steht|stehen|befindet|befinden|straßen?|strassen?|(?:geh|rad|fahrrad|fuß|fuss)?wege?s?|bürgersteige?|fahrbahn|platz|parkplatz|kreuzung|einfahrt|ecke";

const word = (pattern) => `(?<![\\p{L}\\p{N}-])(?:${pattern})(?![\\p{L}\\p{N}-])`;
// "Es nervt, dass die Straße dreckig ist" ends with "ist"
const LAST_VERB = /(?<!\p{L})(?:dass|weil|wenn|wie|wo|ob|obwohl)\s+\S+\s+.*\s(?:ist|sind|war|wird|wurden?|hat|haben|habe|gibt)[\s,]*$/isu;
// But "komme nicht durch" and "geht nicht an" are finished
const LAST_WAITS = new RegExp(`(?<!nicht )${word(`${WAITING}|${DESCRIBES}`)}[\\s,]*$`, "iu");
// "Auf dem kleinen Radweg", "Vor meinem Haus": this says where, but not what
const WHERE_PART = new RegExp(`${LITTLE_PLACE}|${word(`(?:${WHERE}) (?:(?:${ARTICLE}) )?(?:(?:${DESCRIBES}) )*(?!zustand|wasser|eimer|arsch)\\p{L}[\\p{L}-]*`)}`, "giu");
// "Dreckige Straße" already says what is wrong, "Lange Straße" does not
const NEUTRAL = "(?:lang|kurz|klein|groß|gross|neu|alt|ganz|ander|beid|breit|schmal|eng|nächst|letzt|ober|unter|vorder|hinter|recht|link|erst|zweit)e[rmns]?";
const NO_CONTENT = new RegExp(`${word(`${EMPTY}|${NEUTRAL}`)}|[^\\p{L}]`, "giu");
const NOTHING = /^[\s\p{P}]*$/u;

// "Kaputt" alone does not say what is broken
const ONLY_BROKEN = /^\P{L}*(?:(?:ist|alles|total|hier) )*(?:kaputt|defekt|beschädigt)\P{L}*$/iu;
const namesNothing = (text) => ONLY_BROKEN.test(text) || NOTHING.test(text.replace(WHERE_PART, " ").replace(NO_CONTENT, " "));

// In the middle of a sentence, a word with a capital letter is a noun. "Die Breite" must not look like "die breite"
const DESCRIBING = new RegExp(`^(?:${DESCRIBES})$`, "iu");
const hideNouns = (text) => text.replace(/(?<=[\p{Ll}\d,] )\p{Lu}[\p{L}-]*/gu, (noun) => DESCRIBING.test(noun) ? "X".repeat(noun.length) : noun);

// Return the part of the text that can be read now, and if the page should wait for more
export function readSentence(text, place) {
  // Hidden nouns have the same length, so all positions stay the same
  let rest = hideNouns(text);
  // "Ein altes." with a full stop is the end
  while (LAST_WAITS.test(rest) && !LAST_VERB.test(rest)) rest = rest.replace(LAST_WAITS, "");
  if (namesNothing(rest)) return { finished: "", waits: true };
  // "Uni Bayreuth" alone also says only where. But "Spielplatz" can be the topic too, so the page still shows a sure answer
  const onlyPlace = place && namesNothing(rest.slice(0, place.start) + rest.slice(place.end));
  return { finished: text.slice(0, rest.length), waits: rest.length !== text.length || Boolean(onlyPlace) };
}
