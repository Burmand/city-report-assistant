// Find the place in a message. The place is always copied from the text, never added
// 1. Known names: streets, stops, parks and districts of Köln, well-known places of other cities. 2. Patterns, for example "Musterweg 5" or "A57"

// One spelling for all: "Äußere Kanalstr." and "aeussere kanalstrasse" become "ausserekanalstrasse"
export const plain = (word) => word.toLowerCase().replaceAll("ß", "ss")
  .replace(/ä|ae/g, "a").replace(/ö|oe/g, "o").replace(/ü|ue/g, "u").replace(/str$/, "strasse");

const STREET_ENDING = /(strasse|weg|platz|allee|gasse|ufer|damm|markt|gurtel|wall|brucke|pfad|ring|park)$/;
// "Gehweg" or "Parkplatz" say what it is, not where it is
const NO_NAME = new RegExp("^(" + [
  "(ab|arbeits|aus|bau|baustellen|burger|damm|deich|erlebnis|ersatz|fahr|fahrad|fahrrad|fahrt|feld|flucht|flur|friedhofs|fuss|fussganger|garagen|garten|geh|graben|haupt|haus|heim|hin|hof|holz|jakobs|kies|kinder|kinderwagen|kreuz|kurz|neben|not|panorama|park|parkplatz|pilger|privat|promenaden|rad|reit|rettungs|rhein|rollstuhl|ruck|rund|schleich|schotter|schul|seiten|spazier|stich|stufen|trampel|transport|treppen|uber|ufer|uferrad|um|umleitungs|und|verbindungs|wald|wander|wasser|weg|wiesen|wirtschaft|wirtschafts|wohn|zebrastreifen|zu|zubringer)*weg|geheweg|asphaltweg",
  "(ablade|mullablage|abstell|ankunfts|arbeits|aussichts|auto|bahnhofs|basketball|bau|beach|behinderten|behindertenpark|behindertenstell|besucher|bolz|bus|camping|container|dreh|e|ersatz|fahrrad|fahrradabstell|fahrradstell|fest|flug|frauen|frei|friedhof|friedhofs|fussball|golf|grill|haupt|holz|hunde|innen|kfz|kinder|kinderspiel|kirch|kunden|lade|lager|liege|lkw|markt|motorrad|mull|neben|park|parkplatz|pkw|quartiers|rad|rast|roller|sammel|schau|schlaf|schrott|schul|sitz|skate|spiel|sport|stand|stell|streetball|studien|tanz|taxi|tennis|tischtennis|tummel|umschlag|unfall|volleyball|vor|wald|wander|wasser|wende)*platz",
  "(anlieger|auto|bundes|durchgangs|einbahn|einkaufs|fahrrad|fern|gemeinde|geschafts|hauptverkehrs|kreis|land|neben|orts|parallel|quer|sack|schnell|schul|seiten|spiel|stadt|stich|umgehungs|umleitungs|verkehrs|vorfahrt|vorfahrts|wohn|zubringer|zufahrts)*strasse",
  "(durchgangs|gosse|sack)*gasse", "(auto|autobahn|bahn|eisenbahn|fahrrad|fluss|fuss|fussganger|holz|kanal|rad|rhein|strassen|zug)*brucke",
  "(arbeits|bau|bio|discount|drogerie|einkaufs|elektro|end|fach|floh|frisch|garten|getranke|gross|lebensmittel|media|mobel|stadt|super|trodel|troedel|verbraucher|weihnachts|wochen)*markt",
  "(abenteuer|bike|erholungs|frei|frei zeit|freizeit|fuhr|gewerbe|hunde|industrie|jugend|kletter|kur|landschafts|natur|schloss|skate|solar|spiel|sport|stadt|technologie|tier|trimm dich|wasser|wild|wind|wohn)*park", "(bach|fluss|kanal|rhein|see)*ufer",
  "(bahn|deich|erd|haupt|schutz|stadt|staub|strassen)*damm", "(erd|kra|larmschutz|schutz|stadt|uber|ur)*wall", "(autobahn|grun|sicherheits)*gurtel", "(allee)",
  "(barfuss|fuss|garten|lehr|natur|trampel|wald|waldlehr)*pfad",
  ".*(her|sper|ger|dichtungs|gummi|metall|schlussel|baumschutz|spur|er|kleber|ohr|finger|reifen|stahl|beton|baum)ring|ring|gering|e?hering|sparring|(b|sp)ring|boxring|dichtring|absperring",
  "durchweg|unterweg|weg|platz", "traurhalle",
].join("|") + ")$");
// Before "Straße" or "Platz" these words are no name: "diese Straße", "kein Platz"
const SMALL = new Set((
  "aber als alte alter am ampel an andere anderen anderer anderes auf befahrene befahrenen befahrener bei beim bis bitte breite breiter da das dass " +
  "deckel dem den der des die diese diesem diesen dieser dieses dort dreckigen dreckiger drei dunkle dunklen dunkler durch ecke ein eine einem einen " +
  "einer eines enge engen enger entlang er es fur ganze ganzen ganzer ganzes gefahrliche gefahrlicher gegen gegenuber genug gerader gesamte gesamten " +
  "gesamter gesperrte gesperrten gesperrter gleiche gleichen gleicher grosse grossen grosser gullideckel guter halber hier hinter hoher holpriger ich ihr " +
  "ihre ihrer im immer in ist jede jeden jeder jedes jene jener kann kaputte kaputten kaputter kein keine keinem keinen keiner kinder kinderfreundlicher " +
  "kleine kleinen kleiner komplette kompletter kreuzung kurzen kurzer lange langen langer laterne leider letzte letzten linke linken linker man mehr " +
  "mehrere mehrerer mein meine meinem meinen meiner mit mull muss nach nachste nachsten nachster nahen naher nasse neben neue neuer nicht noch nur oberer " +
  "oder offentliche offentlichem offentlichen offentlicher ohne poller rechte rechten rechter richtung ruhige ruhigen ruhiger sauberer schild schlechten " +
  "schlechter schmale schmaler schon schwerer sehr seiner seit selbe selben sie sind so stadtischer stark steile steiler uber um und unser unsere unserem " +
  "unseren unserer unter unterer verkehrsreichen viel vielbefahrene vielbefahrenen viele vieler vom von vor war weil welche welcher wenig wenn werden wie " +
  "wieder wir wird wo zebrastreifen zu zum zur zwei"
).split(" "));

// "am alten Markt", "auf der inneren Kanalstraße"
const withoutEnding = (key) => key.replace(/^(innere|aussere|alte|neue|hohe|lange|grosse|kleine|breite|obere|untere)[nrs]/, "$1");

// "Im Englischen Garten" must find "Englischer Garten", so the first of several words loses its ending
const makeKey = (words) => [words.length > 1 ? words[0].replace(/(?:e|er|en|em|es)$/, "") : words[0], ...words.slice(1)].join("-");
// In Köln, "Altermarkt" and "Alter Markt" are the same place
const makeShortKey = (words) => withoutEnding(words.join(""));

const WORD = /\p{L}+|\p{N}+/gu;
// A town or a place outside Köln only counts after one of these words, or if it has several words
const BEFORE_TOWN = ["koln", "in", "aus", "bei", "nach", "vor", "richtung"];
const BEFORE_DISTRICT = ["in", "aus", "bei", "bahnhof", "haltestelle", "station"];
const BEFORE_STOP = ["am", "beim", "vom", "haltestelle", "station"];
const BEFORE_PLACE = ["am", "an", "im", "in", "der", "dem", "den", "beim", "vom", "zum", "zur", "nach", "ab", "richtung", "haltestelle", "station", "bahnhof", "spielplatz", "parkplatz", "park"];
// "5", "5a", "12-14", "12 bis 14", "Nr. 5"
const NUMBER = "(?:,?\\s*(?:nr\\.?|hausnummer|hausnr\\.?|höhe|höhe hausnummer|höhe nr\\.?|gegenüber|vor|haus)?\\s*\\d{1,3}(?!\\d|[.:]\\d|\\s?(?:uhr|cm|m|meter|km|kmh|wochen?|tagen?|monate?n?|jahre?n?|mal|x|stück|min|minuten|stunden?|sekunden|%|€|euro|autos?|fahrräder|räder|roller|laternen?|lampen?|löcher|schlaglöcher|säcke|leute|personen|kinder|bäume|große|kleine|alte|kaputte|tiefe)(?!\\p{L}))(?:\\s?[a-hA-H](?!\\p{L}))?" +
  "(?:\\s?(?:-|–|\\/|\\+|bis|und|u\\.)\\s?\\d{1,3}(?!\\d|[.:]\\d|\\s?(?:uhr|cm|meter|km|wochen?|tagen?|monate?n?|jahre?n?)(?!\\p{L}))(?:\\s?[a-hA-H](?!\\p{L}))?)?)";
const AFTER_STREET = new RegExp(`^${NUMBER}`, "iu");
const POSTCODE = /^,?\s*(?:in\s+)?\d{5}(?!\d)(?:\s+(?:Köln|[A-ZÄÖÜ][\p{L}-]+))?/u;
// Names without a street: shops, motorways, stations
const SHOP = "rewe|aldi|lidl|edeka|penny|netto|norma|kaufland|rossmann|dm|obi|hornbach|bauhaus|ikea|mcdonalds|mcdonald's|burger king|starbucks|saturn|mediamarkt|media markt|karstadt|galeria|douglas|hit|globus|real|toom|hagebau|decathlon|h&m|c&a|deichmann|kfc|subway|aral|sparkasse|trinkgut|dennree|alnatura|denns|kik|tedi|action|woolworth|müller|dhl";
const PATTERNS = [
  ["area", /(?<![\p{L}\p{N}])(?:autobahn\s+|bundesstraße\s+|BAB\s+)?[ABab]\s?\d{1,3}(?![\p{L}\p{N}])/gu],
  ["stop", /(?<![\p{L}-])(?:(?:[Bb]us|[Bb]ahn|[Ss]traßenbahn|[UuSs]-?[Bb]ahn-?)?-?[Hh]altestelle|[Hh]st\.?|(?:[UuSs]-?[Bb]ahn[- ]?)?[Ss]tation|(?:[SsUu]-)?[Bb]ahnhof)\s+(?:der\s+|am\s+|an der\s+|im\s+)?["„]?(?!(?:Linie|KVB|AST|Scheibe|Müll|Dach|Glas|Fahrplan|Sitz|Bank|Licht|Lampe|Ist|Dort|Hier|Seit|Der|Die|Das|Es|Bitte|Köln\s|Voller|Total)(?!\p{L}))[A-ZÄÖÜ][\p{L}-]+(?:\s(?:Süd|Nord|West|Ost|Str\.|Straße|Platz|Markt|Tor|Ring|Kirche|Post|Friedhof))?/gu],
  ["area", new RegExp(`(?<!\\p{L})(?:beim|bei|am|vor dem|vorm|hinter dem|hinterm|neben dem|gegenüber(?: vom| dem| von)?|vom|zum|im|an der|bei der|vor der|hinter der|neben der)\\s+((?:${SHOP})(?!\\p{L}))`, "giu")],
  ["area", /(?<!\p{L})(?:Kölner\s+|kölner\s+)?(?:Hauptbahnhof|hauptbahnhof|Hbf|hbf|HBF|(?:Ost|West|Nord|Süd)bahnhof)(?!\p{L})/gu],
  ["area", /(?<=(?<!\p{L})(?:am|auf dem|beim|vorm|vor dem|hinterm|hinter dem|um den|neben dem|Am|Auf dem|Beim|Vorm|Vor dem|Hinter dem|Neben dem)\s+)(?:Kölner\s+|kölner\s+)?(?:Dom|dom|Zoo|zoo|Rathaus|rathaus|Rhein|Flughafen|flughafen|Stadion|stadion|Schloss|Messegelände|Stadtpark|stadtpark|Stadtgarten|Stadtwald|stadtwald|stadtgarten|Marktplatz|marktplatz|Dorfplatz|dorfplatz|Kirchplatz|kirchplatz|Rathausplatz|Hafen|Volksgarten|Wasserturm|Kurpark|Schlosspark)(?!\p{L})/gu],
  ["area", /(?<=(?<!\p{L})(?:[Ii]m|[Aa]us dem|[Dd]urch den|[Ii]n den|[Zz]um|[Vv]om)\s+)(?:(?:[Ää]ußeren|[Ii]nneren)\s+)?(?:Stadtpark|stadtpark|Stadtwald|stadtwald|Stadtgarten|stadtgarten|Volksgarten|volksgarten|Grüngürtel|grüngürtel|Kurpark|Schlosspark|Zoo|Hauptbahnhof)(?!\p{L})/gu],
  ["area", /(?<!\p{L})(?!(?:Unser|Dies|Jed|Kein|Ein|Groß|Klein|Neu|Alt|Ander|Schön|Ober|Unter|Vorder|Hinter|Nächst|Letzt|Öffentlich|Viel|Mehrer|Kaputt|Gesamt|Ganz|Welch|Jen|Hinter|Dreckig|Voll)er)[A-ZÄÖÜ][\p{L}-]+er\s(?:Weiher|See|Wald|Wäldchen|Viertel|Verteiler|Tor|Friedhof|Bad|Freibad|Heide|Kirche|Hof|Hafen|Bahnhof|Kreisel|Kreuz|Dreieck|Anger|Berg|Schloss|Rathaus|Museum|Dom|Ei|Groov|Zubringer|Siedlung|Schule|Kaserne|Rheinufer|Mainufer|Innenstadt|Altstadt|Hauptbahnhof)(?!\p{L})/gu],
  ["area", /(?<!\p{L})(?:Museum|Theater|Schloss|Klinikum|Bürgeramt|Rathaus|Stadtteilbibliothek|Grundschule|Gesamtschule|Gymnasium|Realschule|KiTa|Kita|GGS|KGS|Friedhof|Freibad|Hallenbad|Jugendzentrum|Seniorenheim|Fort|Stadion|Kirche|Einkaufszentrum|Bastei)\s(?:der\s|am\s|an der\s|im\s|in\s(?!Nähe|Richtung|Höhe)(?=\p{Lu}))?(?!Der|Die|Das|Ist|Dort|Hier|Seit|Es|Bitte|Und|Da|Müll|Hallo|Guten|Sehr)[A-ZÄÖÜ][\p{L}-]+(?:\s?str\.|\sStraße)?/gu],
  ["area", /(?<!\p{L})(?:Stadtbibliothek|Philharmonie|Opernhaus|Schauspielhaus|Stadthalle|Hofgarten|Festspielhaus|Kaiserburg|Marienplatz|Elbphilharmonie|Reeperbahn|Unter den Linden|unter den linden|Alexanderplatz|Kudamm|Domplatte|Rheinpark|Rheinauhafen|Lanxess[- ]Arena|Kranhäuser|Unicenter|Mediapark)(?!\p{L})/gu],
];
PATTERNS.push(
  // Rivers. "Main" and "Lech" are only names after a word such as "am"
  ["river", /(?<=(?<!\p{L})(?:am|an den|an der|im|in den|in der|in die|aus dem|aus der|über den|über die|neben der|neben dem|entlang der|entlang des)\s)(?:(?:roten|weißen|Roten|Weißen)\s)?(?:rhein|main|donau|elbe|isar|pegnitz|regnitz|rednitz|spree|havel|neckar|mosel|weser|ruhr|wupper|erft|saale|alster|altmühl|fulda|lahn|lech|strunde)(?!\p{L})/giu],
  // "St. Johannis"
  ["area", /(?<!\p{L})(?:St\.|Sankt)[\s-]?[A-ZÄÖÜ][\p{L}-]+/gu],
);

export function prepareNames(file) {
  const names = new Map();
  const koeln = new Map();
  for (const [kind, list] of Object.entries(file)) for (const name of list) {
    const words = (name.match(WORD) ?? []).map(plain);
    // The first kind wins, so a street of Köln is never replaced by a place somewhere else
    if (!names.has(makeKey(words))) names.set(makeKey(words), kind);
    // "Rotmain-Center" is often written "Rotmaincenter"
    if (kind === "other" && /^[^ ]+-[^ ]+$/.test(name)) names.set(words.join(""), kind);
    if (kind !== "town" && kind !== "other") koeln.set(makeShortKey(words), koeln.get(makeShortKey(words)) ?? kind);
  }
  // "in der Venloer" means the "Venloer Straße"
  const short = new Set((file.street ?? []).map((name) => name.match(/^(\p{L}+er) Straße$/u)?.[1]).filter(Boolean).map(plain));
  ["kolner", "oberer", "unterer", "neuer", "alter", "oder"].forEach((word) => short.delete(word));
  return { names, koeln, short };
}

const STRENGTH = { street: 3, stop: 2, area: 2, other: 2, district: 1, river: 1, town: 0 };

function findAll(text, { names, koeln, short }) {
  const words = [...text.matchAll(WORD)].map((found) => ({ text: found[0], key: plain(found[0]), start: found.index, end: found.index + found[0].length }));
  const places = [];
  const capital = (word) => /^\p{Lu}/u.test(word.text);
  const allSmall = !/\p{Lu}/u.test(text);
  // Between the words of one name there is only a space, a hyphen, a dot or a slash
  const joined = (from, to) => {
    for (let i = from; i < to; i++) if (!/^(?:\.?[ \t]?|\.?\s?[-–/]\s?|\.)$/.test(text.slice(words[i].end, words[i + 1].start))) return false;
    return true;
  };
  for (let i = 0; i < words.length; i++) {
    let found = null;
    // 1. The longest known name that starts here
    for (let size = Math.min(6, words.length - i); size > 0 && !found; size--) {
      const last = i + size - 1;
      if (!joined(i, last)) continue;
      const part = words.slice(i, last + 1);
      const keys = part.map((word) => word.key);
      const kind = names.get(makeKey(keys)) ?? (STREET_ENDING.test(keys.at(-1)) ? koeln.get(makeShortKey(keys)) : undefined);
      // "Ubierring" is a street, although NO_NAME stops words such as "Dichtungsring"
      if (!kind || (size === 1 && NO_NAME.test(part[0].key) && !(kind === "street" && /..ring$/.test(part[0].key)))) continue;
      if (size === 1 && text[words[i].start - 1] === "-" && !["koln", "porz"].includes(words[i - 1]?.key)) continue;
      const before = words[i - 1]?.key;
      const isStreet = STREET_ENDING.test(part.at(-1).key);
      // Without a capital letter, a single word such as "flora" needs the right word before it: "in nippes", "am eigelstein"
      const wordsBefore = ["district", "town"].includes(kind) ? BEFORE_DISTRICT : kind === "other" ? [] : BEFORE_STOP;
      // On a phone, many people write everything in small letters. Then small letters say nothing
      const smallOk = allSmall && (kind === "district" || ["am", "im", "in", "beim"].includes(before));
      if (!isStreet && !part.some(capital) && size === 1 && !wordsBefore.includes(before) && !smallOk) continue;
      // "in weiß markieren" is a colour, "in Weiß" is a district
      if (keys[0] === "weiss" && size === 1 && !capital(part[0])) continue;
      // "ein Loch im Feld" does not mean the street "Im Feld"
      if (/^(?:im feld|am damm)$/.test(keys.join(" ")) && !capital(part[0]) && !/^ \d/.test(text.slice(part[1].end))) continue;
      const isShort = words.length <= 6;
      if (kind === "town" && !BEFORE_TOWN.includes(before) && !(size === 1 && isShort)) continue;
      if (kind === "other" && size === 1 && !BEFORE_PLACE.includes(before) && !isShort && last < words.length - 1) continue;
      found = { last, kind };
    }
    // 2. A word with a street ending: "Musterstraße", "muster str"
    if (!found) {
      for (let last = i; last < Math.min(i + 5, words.length) && !found; last++) {
        if (!joined(i, last)) break;
        const key = words[last].key;
        if (!STREET_ENDING.test(key)) continue;
        if (last === i) {
          const lowerOk = /(strasse|platz|allee|gasse|weg)$/.test(key) || /^\s?\d{1,3}(?!\d)/.test(text.slice(words[i].end));
          const address = /^(?:dorf|schul|markt|wald|feld|garten|park|kirch)?(?:strasse|weg|platz)$/.test(key) && key.length > 9 && /^\s?\d{1,3}(?!\d|\s?(?:cm|m\b|Uhr))/.test(text.slice(words[i].end));
          if ((!NO_NAME.test(key) || address) && key.length > 5 && (capital(words[i]) || lowerOk)) found = { last, kind: "street" };
        } else if (last === i + 1 && /^(strasse|weg|platz|allee|ring|gasse|ufer|damm|markt|gurtel|wall|brucke|park|hauptstrasse|landstrasse|kanalstrasse)$/.test(key)) {
          const first = words[i];
          // "Berliner Straße", "berliner str", "Klaus Straße"
          if (!SMALL.has(first.key) && first.text.length > 2 && !NO_NAME.test(first.key) && /^\p{L}+$/u.test(first.text) &&
              (/(er|isch|ische)$/.test(first.key) && (capital(first) || /strasse$/.test(key)) || capital(first) && capital(words[last]) && /^(strasse|allee)$/.test(key) && !/(te|ten|ter)$/.test(first.key) && !/^(ampel|laterne|mull|licht|schild|auto|loch|gully)/.test(first.key))) found = { last, kind: "street" };
        } else if (last > i + 1 && /-/.test(text.slice(words[i].end, words[last].start)) && /^(strasse|weg|platz|allee|ring|gasse|ufer|damm|markt|brucke|park)$/.test(key) &&
                   !/\s/.test(text.slice(words[i].start, words[last].end))) found = { last, kind: "street" };
      }
    }
    // 3. "Am Anger 5": small word, capital letter, house number
    if (!found && /^(am|an|auf|im|in|zum|zur|unter|alter|alte|neuer|hinter)$/.test(words[i].key) && capital(words[i])) {
      const found3 = text.slice(words[i].start).match(/^(?:Am|Im|Zum|Zur|An der|An den|Auf dem|Auf der|In der|In den|Unter den|Hinter der|Alter|Alte|Neuer) [A-ZÄÖÜ][\p{L}-]+ (?=\d{1,3}[a-h]?(?![\p{L}\d]|\s?(?:cm|m|Uhr)))/u);
      if (found3 && !STREET_ENDING.test(plain(found3[0].trim()))) { const end = words[i].start + found3[0].trimEnd().length; found = { last: words.findIndex((word) => word.end >= end), kind: "street" }; }
    }
    // 4. "in der Venloer"
    if (!found && short.has(words[i].key) && (capital(words[i]) || ["der", "die", "ecke"].includes(words[i - 1]?.key)) &&
        !(words[i + 1] && /^\s$/.test(text.slice(words[i].end, words[i + 1].start)) && capital(words[i + 1]) && !/^(ecke|hohe|richtung|kreuzung|hausnummer|nr)$/.test(words[i + 1].key))) {
      found = { last: i, kind: "street" };
    }
    if (found) {
      // "Äußere Bayreuther Straße": the word in front belongs to the name
      const front = i > 0 && joined(i - 1, i) && /^(?:[Ää]u(?:ß|ss)ere|[Ii]nnere|[Oo]bere|[Uu]ntere|Alte|Neue)[nr]?$/.test(words[i - 1].text);
      places.push({ start: words[front ? i - 1 : i].start, end: words[found.last].end, kind: found.kind, street: found.kind === "street" || STREET_ENDING.test(words[found.last].key) });
      i = found.last;
    }
  }
  // "am Kölnberg": the small word in front is not a part of the name
  for (const place of places) {
    const small = text.slice(place.start, place.end).match(/^(?:am|im|an der|an den|auf dem|auf der|in der|zum|zur|vor dem|hinter der)\s+/);
    if (small) place.start += small[0].length;
    const city = ["district", "town"].includes(place.kind) && text.slice(0, place.start).match(/(?<!\p{L})(?:Köln|köln|Koeln|koeln|K)(?:-|\s-\s|\s)$/u);
    if (city) place.start -= city[0].length;
  }
  for (const [kind, pattern] of PATTERNS) for (const found of text.matchAll(pattern)) {
    const start = found[1] ? found.index + found[0].length - found[1].length : found.index;
    const end = found.index + found[0].length;
    const inside = places.findIndex((place) => place.start < end && place.end > start);
    if (inside < 0) places.push({ start, end, kind });
    else if (kind === "stop" && places[inside].start > start) places[inside] = { ...places[inside], start, kind };
  }
  return places.sort((a, b) => a.start - b.start);
}

const LINK = /^\s*(?:,?\s*(?:an der\s+)?(?:ecke|kreuzung|zwischen|\/|\/\s?(?:ecke|höhe)|-|–|und|bis(?: zur| zum)?|richtung|fahrtrichtung|in richtung|(?:auf |in )?höhe(?: der| des| von)?|nähe|in|gegenüber)|,)\s*(?:der\s+|dem\s+|zur\s+|zum\s+)?$/iu;
const FRONT = /(?:(?:^|(?<=[\s(]))(?:(?:ecke|kreuzung|zwischen|hinter|hinterm|unter|unterm|neben|gegenüber|haltestelle|bushaltestelle|hst|\p{L}*(?:spiel|bolz|ball|park|skate)platz|parkhaus|park|friedhof|(?:s-)?bahnhof|(?:bahn|fußgänger)?unterführung|brücke|tunnel|kita|schule|grundschule|ggs|kirche|treppe|eingang|einfahrt|ausfahrt|zugang|denkmal|wiese|grünstreifen|grünanlage|bahndamm|wartehäuschen|kreisverkehr|zebrastreifen|radweg|gehweg|fußweg|fahrradweg|bürgersteig|parkplatz|weg|ortsausgang|ortseingang)(?:\s+(?:nach|richtung|an der|am|an den|der|dem|den|in der|von der|vom|von|auf der|auf dem|zur|zum|im|vor der|vor dem|hinter der|hinter dem|neben der|neben dem|zwischen))?|in der nähe(?: der| des| vom| von)?)\s+)$/iu;

export function findPlace(text, known) {
  const places = findAll(text, known);
  // House number and postcode belong to the street
  for (const place of places) {
    if (!place.street) continue;
    const dot = text[place.end] === "." && /str$/i.test(text.slice(place.start, place.end)) ? 1 : 0;
    const number = text.slice(place.end + dot).match(AFTER_STREET);
    if (number) { place.end += dot + number[0].length; place.number = true; } else place.end += dot;
    const code = text.slice(place.end).match(POSTCODE);
    if (code) place.end += code[0].length;
  }
  // "Ringstraße / Ecke Hauptstr.", "zwischen A und B", "Venloer Str. 5 in Ehrenfeld"
  const joined = [];
  for (const place of places) {
    const before = joined.at(-1);
    const between = before && text.slice(before.end, place.start);
    if (before && place.start >= before.end && LINK.test(between) && !(/und|,|-/.test(between) && !/ecke/i.test(between) && before.number && place.number) && !(/^\s*,?\s*$|^[\s,]*in\s/i.test(between) && !["district", "town"].includes(place.kind) && !(["district", "town"].includes(before.kind) && place.street))) {
      before.end = place.end; before.street ||= place.street; before.number ||= place.number; before.parts += 1;
      before.strength = Math.max(before.strength, STRENGTH[place.kind]);
    } else joined.push({ ...place, parts: 1, strength: STRENGTH[place.kind] });
  }
  for (const place of joined) for (let i = 0; i < 2; i++) {
    const front = text.slice(0, place.start).match(FRONT);
    if (front) place.start -= front[0].length;
  }
  const points = (place) => place.strength * 2 + (place.number ? 3 : 0);
  const best = joined.reduce((winner, place) => (!winner || points(place) > points(winner) ? place : winner), null);
  return best && { text: text.slice(best.start, best.end).trim(), start: best.start, end: best.end };
}

// "Schlossallee" says nothing about the topic. Spaces instead of the names keep all other words at their position
export function removePlaces(text, known) {
  for (const { start, end } of findAll(text, known)) text = text.slice(0, start) + " ".repeat(end - start) + text.slice(end);
  return text;
}

