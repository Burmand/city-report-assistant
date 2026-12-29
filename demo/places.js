// Find the place in a message. The place is always copied from the text, never added
// 1. Known names: streets, stops, parks and districts of Köln, well-known places of other cities. 2. Patterns, for example "Musterweg 5" or "A57"
// 3. Only if there is no name: an unknown town ("in Musterdorf") or a building without a name ("vor der Mensa")

// One spelling for all: "Äußere Kanalstr." and "aeussere kanalstrasse" become "ausserekanalstrasse"
export const plain = (word) => word.toLowerCase().replaceAll("ß", "ss")
  .replace(/ä|ae/g, "a").replace(/ö|oe/g, "o").replace(/ü|ue/g, "u")
  // Also with a typing mistake: "Musterstrase", "Musterstarsse"
  .replace(/str$|(?<=..)(?:strase|stase|stasse|starsse|strsse|strasee)$/, "strasse");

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
  // "Kletterspielplatz", "Kopfsteinpflasterstraße"
  "(?!beispiel).*(spiel|rasen|skater|boule|container)platz", ".*(pflaster|asphalt|schotter|platten)(weg|strasse)", ".*sharing|monitoring|rettungsring",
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

// "Dreckige Straße" is no name either. A list, because "Leipziger" and "Jülicher" end like "schmutziger" and "gefährlicher"
const DESCRIBES = /^(?:dreckig|schmutzig|holprig|lochrig|staubig|matschig|rutschig|eklig|ruhig|einzig|wichtig|gefahrlich|hasslich|schrecklich|furchtbar|marod|uneben|sauber|unsauber|schon|voll|leer|eigen|glatt|nass|kurvig|steinig|laut|bekannt|schlimm)e[nr]?$/;

// "Mülleimer Straße" is a bin in the street
const THINGS = /(?:eimer|container|rader|gitter|poller|locher|lichter|schilder|sticker|aufkleber|koffer|keller|scooter|roller|laster|anhanger|wasser|wetter|hunger|arger|fehler|splitter|trummer|bretter|blatter|raser|sprayer|camper|fernseher|teller|pflaster|ungeziefer|polster|bagger|immer|leider|wieder|hier|unser|dieser|jeder|welcher|bitter|sicher|super)$/;

// "am alten Markt", "auf der inneren Kanalstraße"
const withoutEnding = (key) => key.replace(/^(innere|aussere|alte|neue|hohe|lange|grosse|kleine|breite|obere|untere)[nrs]/, "$1");

// "Im Englischen Garten" must find "Englischer Garten", so the first of several words loses its ending
const makeKey = (words) => [words.length > 1 ? words[0].replace(/(?:e|er|en|em|es)$/, "") : words[0], ...words.slice(1)].join("-");
// In Köln, "Altermarkt" and "Alter Markt" are the same place
const makeShortKey = (words) => withoutEnding(words.join(""));

// A building or an open space that people of the town can find, also without a name. A town behind it belongs to it: "Uni Bayreuth"
export const BUILDING = "(?:" + [
  // Words that also stand at the end of a longer word: "Grundschule", "Hauptbahnhof", "Stadtbibliothek"
  "\\p{L}*(?:schule|universität|universitaet|bibliothek|bücherei|buecherei|bahnhof|haltestelle|kirche|kapelle|museum|theater|klinik|klinikum|krankenhaus|friedhof|supermarkt|apotheke|unterführung|unterfuehrung|brücke|bruecke|wohnheim|kindergarten|tankstelle|innenstadt|altstadt|gymnasium|rathaus)",
  "\\p{L}+(?:halle|gebäude|gebaeude|markt|center|zentrum)", "(?:alten|alters|senioren|pflege|tier|jugend|studenten)(?:heim|zentrum)", "(?:frei|hallen|schwimm)bad", "(?:finanz|arbeits|bürger|buerger|landrats|ordnungs)amt",
  "(?:spiel|sport|bolz|markt|dorf|camping|\\p{L}*ball)platz", "(?:park|kranken|gast|wirts|kauf|festspiel)haus",
  "uni|campus|mensa|audimax|bib|kita|post|sparkasse|volksbank|polizei|feuerwehr|bäcker(?:ei)?|baecker(?:ei)?|metzger(?:ei)?|friseur|kiosk|hotel|restaurant|café|cafe|kneipe|disco|club|kino|imbiss|dönerladen|stadion|zoo|schloss|burg|denkmal|hbf|zob|tunnel|fußgängerzone|fussgängerzone|stadtmitte|skatepark|stadtpark|park|flughafen|\\p{L}*weiher|see|teich|cafete|cafeteria|kantine|schulhof|mcdonalds|mcces|mäcces",
  // Parts of a town: "Im Zentrum ist es dunkel"
  "zentrum|city|(?:stadt|orts|dorf)(?:kern|mitte|rand)|orts(?:eingang|ausgang)|(?:industrie|gewerbe|wohn|neubau)gebiet",
  // "Schuleingang" and "Bahnhofsvorplatz" belong to the building
].join("|") + ")(?:s?(?:eingang|ausgang|parkplatz|vorplatz|gelände))?";
// These are only places after "im", "am" or "auf dem". "Ich finde keinen Parkplatz" names none
const OPEN_PLACE = "(?:\\p{L}*parkplatz|tiefgarage|\\p{L}*wald|fluss|bach|ufer|strand|markt|dorf|ort|\\p{L}*siedlung|nachbarschaft|stadtteil|stadtviertel|viertel|(?:innen|hinter)?hof|autobahn|kreisverkehr|bahnübergang|bahnsteig|brunnen|naturschutzgebiet|(?:bus|warte)häuschen)";
// Short names of universities. "Müll an der LMU" needs no town
const SHORT_NAME = "(?:TU|TH|FH|LMU|TUM|RWTH|FAU|KIT|BTU|HTW|HAW)";
const SHOP = "rewe|aldi|lidl|edeka|penny|netto|norma|kaufland|rossmann|dm|obi|hornbach|bauhaus|ikea|mcdonalds|mcdonald's|burger king|starbucks|saturn|mediamarkt|media markt|karstadt|galeria|douglas|hit|globus|real|toom|hagebau|decathlon|h&m|c&a|deichmann|kfc|subway|aral|sparkasse|trinkgut|dennree|alnatura|denns|kik|tedi|action|woolworth|müller|dhl";
const TOWN_FOLLOWS = new RegExp(`^(?:${BUILDING}|${SHORT_NAME}|${SHOP}|\\d{5})$`, "iu");
// What may stand between two parts of one place: "Musterstraße 5, Bayreuth", "zwischen Bayreuth und Kulmbach"
const SAME_PLACE = /^[\s,]*(?:\d{1,3}\s?[a-h]?)?[\s,]*$|^ und $/i;

const WORD = /\p{L}+|\p{N}+/gu;
// A town or a place outside Köln only counts after one of these words, or if it has several words
const BEFORE_TOWN = ["koln", "in", "aus", "bei", "nach", "vor", "richtung", "zwischen"];
const BEFORE_DISTRICT = ["in", "aus", "bei", "bahnhof", "haltestelle", "station"];
const BEFORE_STOP = ["am", "beim", "vom", "haltestelle", "station"];
const BEFORE_PLACE = ["am", "an", "im", "in", "der", "dem", "den", "beim", "vom", "zum", "zur", "nach", "ab", "richtung", "haltestelle", "station", "bahnhof", "spielplatz", "parkplatz", "park"];
// "5", "5a", "12-14", "12 bis 14", "Nr. 5"
const NUMBER = "(?:,?\\s*(?:nr\\.?|hausnummer|hausnr\\.?|höhe|höhe hausnummer|höhe nr\\.?|gegenüber|vor|haus)?\\s*\\d{1,3}(?!\\d|[.:]\\d|\\s?(?:uhr|cm|m|meter|km|kmh|wochen?|tagen?|monate?n?|jahre?n?|mal|x|stück|min|minuten|stunden?|sekunden|%|€|euro|autos?|fahrräder|räder|roller|laternen?|lampen?|löcher|schlaglöcher|säcke|leute|personen|kinder|bäume|große|kleine|alte|kaputte|tiefe)(?!\\p{L}))(?:\\s?[a-hA-H](?!\\p{L}))?" +
  "(?:\\s?(?:-|–|\\/|\\+|bis|und|u\\.)\\s?\\d{1,3}(?!\\d|[.:]\\d|\\s?(?:uhr|cm|meter|km|wochen?|tagen?|monate?n?|jahre?n?)(?!\\p{L}))(?:\\s?[a-hA-H](?!\\p{L}))?)?)";
const AFTER_STREET = new RegExp(`^${NUMBER}`, "iu");
const POSTCODE = /^,?\s*(?:in\s+)?\d{5}(?!\d)(?:\s+(?:Köln|[A-ZÄÖÜ][\p{L}-]+))?/u;
// Names without a street: shops, motorways, stations
const PATTERNS = [
  ["area", /(?<![\p{L}\p{N}])(?:autobahn\s+|bundesstraße\s+|BAB\s+)?[ABab]\s?\d{1,3}(?![\p{L}\p{N}])/gu],
  ["stop", /(?<![\p{L}-])(?:(?:[Bb]us|[Bb]ahn|[Ss]traßenbahn|[UuSs]-?[Bb]ahn-?)?-?[Hh]altestelle|[Hh]st\.?|(?:[UuSs]-?[Bb]ahn[- ]?)?[Ss]tation|(?:[SsUu]-)?[Bb]ahnhof)\s+(?:der\s+|am\s+|an der\s+|im\s+)?["„]?(?!(?:Linie|KVB|AST|Scheibe|Müll|Dach|Glas|Fahrplan|Sitz|Bank|Licht|Lampe|Ist|Dort|Hier|Seit|Der|Die|Das|Es|Bitte|Köln\s|Voller|Total)(?!\p{L}))[A-ZÄÖÜ][\p{L}-]+(?:\s(?:Süd|Nord|West|Ost|Str\.|Straße|Platz|Markt|Tor|Ring|Kirche|Post|Friedhof))?/gu],
  ["area", new RegExp(`(?<!\\p{L})(?:beim|bei|am|vor|vor dem|vorm|hinter|hinter dem|hinterm|neben|neben dem|höhe|gegenüber(?: vom| dem| von)?|vom|zum|im|an der|bei der|vor der|hinter der|neben der)\\s+((?:${SHOP})(?!\\p{L}))`, "giu")],
  ["area", /(?<!\p{L})(?:Kölner\s+|kölner\s+)?(?:Hauptbahnhof|hauptbahnhof|Hbf|hbf|HBF|(?:Ost|West|Nord|Süd)bahnhof)(?!\p{L})/gu],
  ["area", /(?<=(?<!\p{L})(?:am|auf dem|beim|vorm|vor dem|hinterm|hinter dem|um den|neben dem|Am|Auf dem|Beim|Vorm|Vor dem|Hinter dem|Neben dem)\s+)(?:Kölner\s+|kölner\s+)?(?:Dom|dom|Zoo|zoo|Rathaus|rathaus|Rhein|Flughafen|flughafen|Stadion|stadion|Schloss|Messegelände|Stadtpark|stadtpark|Stadtgarten|Stadtwald|stadtwald|stadtgarten|Marktplatz|marktplatz|Dorfplatz|dorfplatz|Kirchplatz|kirchplatz|Rathausplatz|Hafen|Volksgarten|Wasserturm|Kurpark|Schlosspark)(?!\p{L})/gu],
  ["area", /(?<=(?<!\p{L})(?:[Ii]m|[Aa]us dem|[Dd]urch den|[Ii]n den|[Zz]um|[Vv]om)\s+)(?:(?:[Ää]ußeren|[Ii]nneren)\s+)?(?:Stadtpark|stadtpark|Stadtwald|stadtwald|Stadtgarten|stadtgarten|Volksgarten|volksgarten|Grüngürtel|grüngürtel|Kurpark|Schlosspark|Zoo|Hauptbahnhof)(?!\p{L})/gu],
  ["area", /(?<!\p{L})(?!(?:Unser|Dies|Jed|Kein|Ein|Groß|Klein|Neu|Alt|Ander|Schön|Ober|Unter|Vorder|Hinter|Nächst|Letzt|Öffentlich|Viel|Mehrer|Kaputt|Gesamt|Ganz|Welch|Jen|Hinter|Dreckig|Voll)er)[A-ZÄÖÜ][\p{L}-]+er\s(?:Weiher|See|Wald|Wäldchen|Viertel|Verteiler|Tor|Friedhof|Bad|Freibad|Heide|Kirche|Hof|Hafen|Bahnhof|Kreisel|Kreuz|Dreieck|Anger|Berg|Schloss|Rathaus|Museum|Dom|Ei|Groov|Zubringer|Siedlung|Schule|Kaserne|Rheinufer|Mainufer|Innenstadt|Altstadt|Hauptbahnhof)(?!\p{L})/gu],
  ["area", /(?<!\p{L})(?:Museum|Theater|Schloss|Klinikum|Bürgeramt|Rathaus|Stadtteilbibliothek|Grundschule|Gesamtschule|Gymnasium|Realschule|KiTa|Kita|GGS|KGS|Friedhof|Freibad|Hallenbad|Jugendzentrum|Seniorenheim|Fort|Stadion|Kirche|Einkaufszentrum|Bastei)\s(?:der\s|am\s|an der\s|im\s|in\s(?!Nähe|Richtung|Höhe)(?=\p{Lu}))?(?!Der|Die|Das|Ist|Dort|Hier|Seit|Es|Bitte|Und|Da|Müll|Hallo|Guten|Sehr|Alle|Kein|Kaputt|Defekt|Licht|Laterne|Lampe|Graffiti|Loch|Schlagl|Ampel|Schild|Zaun|Tür|Fenster|Dach|Bank|Baum|Gehweg|Straße|Treppe|Aufzug|Fahrrad|Fahrräder|Glas|Scherben|Sperrmüll|Mülleimer|Abfall|Dreck|Wasser|Heizung|Beleuchtung|Gully|Toilette|Spielplatz|Parkplatz|In|Am|An|Vor)(?:St\.\s?)?[A-ZÄÖÜ][\p{L}-]+(?:\s?str\.|\sStraße)?/gu],
  ["area", /(?<!\p{L})(?:Stadtbibliothek|Philharmonie|Opernhaus|Schauspielhaus|Stadthalle|Hofgarten|Festspielhaus|Kaiserburg|Marienplatz|Elbphilharmonie|Reeperbahn|Unter den Linden|unter den linden|Alexanderplatz|Kudamm|Domplatte|Rheinpark|Rheinauhafen|Lanxess[- ]Arena|Kranhäuser|Unicenter|Mediapark)(?!\p{L})/gu],
];
PATTERNS.push(
  // "Köln" alone says nothing in a form of the city, but "Uni Köln" does. "Hof" and "Halle" are only towns after a building
  ["town", new RegExp(`(?<=(?<!\\p{L})(?:${BUILDING}|${SHORT_NAME})\\s)(?:Köln|Koeln|Hof|Halle)(?![\\p{L}-])`, "giu")],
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
    // Nobody writes "Frankfurt am Main" in a short message. Shorter names can be normal words: "Weil am Rhein"
    const shortName = kind === "town" && name.match(/^(\p{L}{7,}) (?:am|an|im|in|bei|ob|vor)(?= )/u);
    if (shortName && !names.has(plain(shortName[1]))) names.set(plain(shortName[1]), kind);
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
      // "In der Nähe von Rotmaincenter"
      const isNear = before === "von" && words[i - 2]?.key === "nahe";
      // On a phone, many people write everything in small letters. Then small letters say nothing
      const smallOk = allSmall && (kind === "district" || ["am", "im", "in", "beim"].includes(before) || isNear);
      // "Uni Bayreuth", "95444 Bayreuth", "Musterstraße 5, Bayreuth"
      const inFront = words[i - (before === "von" ? 2 : 1)]?.text ?? "";
      const belongsToPlace = kind === "town" && (TOWN_FOLLOWS.test(inFront) || places.length > 0 && SAME_PLACE.test(text.slice(places.at(-1).end, words[i].start)));
      if (!isStreet && !part.some(capital) && size === 1 && !wordsBefore.includes(before) && !smallOk && !belongsToPlace) continue;
      // "in weiß markieren" is a colour, "in Weiß" is a district
      if (keys[0] === "weiss" && size === 1 && !capital(part[0])) continue;
      // "ein Loch im Feld" does not mean the street "Im Feld"
      if (/^(?:im feld|am damm)$/.test(keys.join(" ")) && !capital(part[0]) && !/^ \d/.test(text.slice(part[1].end))) continue;
      const isShort = words.length <= 6;
      if (kind === "town" && !BEFORE_TOWN.includes(before) && !isNear && !belongsToPlace && !(size === 1 && isShort)) continue;
      if (kind === "other" && size === 1 && !BEFORE_PLACE.includes(before) && !isNear && !isShort && last < words.length - 1) continue;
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
          // Without a sign that it is a name, "Sperrmüll Straße" or "Verdreckter Weg" would lose the problem itself
          const fromTown = /er$/.test(first.key) && ["", "e", "en"].some((end) => names.has(first.key.replace(/er$/, end)));
          // "Verdreckter Straße" is wrong German, so "Wetzlarer Straße" must be a name, also with a spelling mistake
          const feminine = /(?:strasse|allee|gasse)$/.test(key) && /er$/.test(first.key) && capital(first) && !THINGS.test(first.key);
          const isName = fromTown || feminine || /^\.?\s?\d{1,3}(?!\d)|^\.?\s?(?:ecke|\/)/i.test(text.slice(words[last].end)) || /^(der|die|zur|ecke|zwischen)$/.test(words[i - 1]?.key ?? "");
          if (isName && !SMALL.has(first.key) && !DESCRIBES.test(first.key) && first.text.length > 2 && !NO_NAME.test(first.key) && /^\p{L}+$/u.test(first.text) &&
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

const LINK = /^\s*(?:,?\s*(?:an der\s+)?(?:ecke|kreuzung|zwischen|\/|\/\s?(?:ecke|höhe)|-|–|und|bis(?: zur| zum)?|richtung|fahrtrichtung|in richtung|(?:auf |in )?höhe(?: der| des| von)?|nähe|in|bei|gegenüber)|,)\s*(?:der\s+|dem\s+|zur\s+|zum\s+)?$/iu;
const FRONT = /(?:(?:^|(?<=[\s(]))(?:(?:ecke|kreuzung|zwischen|hinter|hinterm|unter|unterm|neben|gegenüber|haltestelle|bushaltestelle|hst|\p{L}*(?:spiel|bolz|ball|park|skate)platz|parkhaus|park|friedhof|(?:s-)?bahnhof|(?:bahn|fußgänger)?unterführung|brücke|tunnel|kita|schule|grundschule|ggs|kirche|treppe|eingang|einfahrt|ausfahrt|zugang|denkmal|wiese|grünstreifen|grünanlage|bahndamm|wartehäuschen|kreisverkehr|zebrastreifen|radweg|gehweg|fußweg|fahrradweg|bürgersteig|parkplatz|weg|ortsausgang|ortseingang)(?:\s+(?:nach|richtung|an der|am|an den|der|dem|den|in der|von der|vom|von|auf der|auf dem|zur|zum|im|vor der|vor dem|hinter der|hinter dem|neben der|neben dem|zwischen))?|in der nähe(?: der| des| vom| von)?)\s+)$/iu;

// Small words between a problem and a building: "vor der Mensa", "gegenüber vom Bahnhof"
const NEAR = "(?:in der nähe (?:der|des|vom|von der|von)|gegenüber(?: der| dem| des| vom| von der)?|(?:an|in|auf|vor|hinter|neben|bei|unter|nahe) (?:der|dem|den)|am|im|beim|vom|vorm|hinterm|unterm|überm|in|an|nähe|höhe)";
const BUILDING_IN_FRONT = new RegExp(`(?:^|(?<=[\\s(,]))(?:${BUILDING}|${SHORT_NAME}|${SHOP}|\\d{5}) (?:(?:${NEAR}|der|des|von|vom) )?$`, "iu");
const BUILDING_BEHIND = new RegExp(`^,?\\s+(?:${NEAR}\\s+)?${BUILDING}(?![\\p{L}-])`, "iu");
// 1. "vor der Mensa", "am Spielplatz neben der Kirche". 2. "Eingang der Mensa", "Weg zur Uni". 3. "zwischen Bahnhof und Rathaus"
const WITHOUT_NAME = new RegExp(`(?<!\\p{L})(?:${NEAR}|\\p{L}*(?:weg|eingang|einfahrt|parkplatz|treppe|kreuzung|straße|strasse) (?:zur|zum|der|des|vom|von der)|zwischen(?= (?:de[rm] )?${BUILDING} und ))\\s+(?:(?:unser|mein|ein)(?:er|em)\\s+|de[rm]\\s+)?` +
  `((?:${BUILDING}|${OPEN_PLACE}|(?:LMU|RWTH|FAU|TUM|KIT))(?:\\s+(?:${NEAR}|der|des|vom|und(?: de[rm])?)\\s+${BUILDING})*)(?![\\p{L}-])`, "iu");
const ENGLISH = /(?<!\p{L})(?:in front of|at|near|behind|next to|in|on) the ((?:train |bus |gas |city |town )?(?:cent(?:er|re)|parking lot|forest|library|university|school|station|stop|supermarket|church|park|playground|bridge|cafeteria|kindergarten|hospital))(?!\p{L})/iu;
// "licht kaputt schule", "Tankstelle alles voll Müll", but not "Wo bleibt meine Post"
const FIRST_OR_LAST = new RegExp(`^(?:${BUILDING}|köln|koeln)(?=[.!?\\s]*$|\\s)|(?<!(?:^|\\s)(?:der|die|das|den|dem|ein|eine|kein|keine|mein|meine|unser|unsere|zur|zum|von|vom|nach)\\s+)(?<=\\s)(?:${BUILDING}|köln|koeln)(?=[.!?\\s]*$)`, "iu");
// "in Musterdorf" can be a town that is not in the list. After "in" without "der" or "dem", these words are no towns
const NO_TOWN = new RegExp("^(?:" + [
  "\\p{L}*(?:ung|heit|keit|richtung|nähe|höhe|lage|mitte|teile?n?|säcke?n?|tüten|taschen|kisten|anlagen?|decke|stand|form|sachen|stücke?n?|flächen?|bucht|streifen|gebüsch|schicht|zonen?|wagen|tonnen?|tüte|fällen|einfahrt|straßen?|ampel|hammer|deckel|kanal|tour|funktion)",
  "Ordnung|Betrieb|Gefahr|Verzug|Anbetracht|Anspruch|Folge|Zukunft|Mitleidenschaft|Kauf|Sicht|Fahrbahn|Straßenmitte|Bezug|Betracht|Angriff|Kurven?|Konflikt|Gebrauch|Gänze|Kontakt|Ihre[rnm]?|Augenschein|Beschlag|Wirklichkeit|Kürze|Massen|Silber|Gold|Voraus|Zeiten|Auftrag|Eile|Not|Panik",
  "Flammen|Brand|Rauch|Scherben|Trümmern|Fetzen|Bewegung|Ruhe|Frieden|Rente|Urlaub|Ferien|Schuss|Gang|Takt|Reihe|Gruppen|Größe|Farbe|Rot|Gelb|Grün|Blau|Schwarz|Weiß|Bunt|Planung|Bau|Arbeit|Reparatur|Wartung|Behandlung|Garantie|Wahrheit|Haft|Mode|Google|Internet|Echt|Deutsch|Englisch|Zufahrt|Einfahrten?|Parks|Wohngebieten|Büschen|Pfützen|Dreck|Müll|Kreuzung|Gehweg|Radweg|Garage|Wohnungen|Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember",
].join("|") + ")$", "iu");
const UNKNOWN_TOWN = /(?<!\p{L})[Ii]n ([A-ZÄÖÜ][a-zäöüß]{2,}(?:-[A-ZÄÖÜ][a-zäöüß]+)*)(?![\p{L}-])/gu;
// In a long report, "in" stands before too many other words
const SHORT_MESSAGE = 12;

// "vor meinem Haus", "in unserer Straße", "bei uns im Hof": the visitor said where, but nobody can find it
export const LITTLE_PLACE = "(?<!\\p{L})(?:(?:vor|hinter|neben|in|an|bei|gegenüber(?: von)?|auf) (?:mein|unser)(?:e[rm]|m) (?:haus|wohnhaus|haustür|tür|wohnung|stra(?:ß|ss)e|garten|garage|einfahrt|grundstück|hof|innenhof|firma|büro|laden|geschäft|arbeit|viertel|dorf|ort|stadt|siedlung|gegend|nachbarschaft|balkon|fenster|eingang)|" +
  "(?:vor|an) der haustür|(?:vor|hinter|neben) dem haus(?: (?:nr\\.?|nummer) ?\\d+)?|vorm haus|(?:bei|neben) (?:uns|mir) (?:um die ecke|vor der (?:haus)?tür|vorm haus|im (?:hof|innenhof|garten|viertel|ort|dorf)|in der (?:straße|strasse|nähe|nachbarschaft|siedlung)))(?!\\p{L})";
const LITTLE = new RegExp(LITTLE_PLACE, "iu");

// The last chance if the message has no known name. The page and the app ask for more if the place has no name
function findPlaceWithoutName(text) {
  const words = text.match(/\p{L}+/gu)?.length ?? 0;
  if (words <= SHORT_MESSAGE) {
    const town = [...text.matchAll(UNKNOWN_TOWN)].find(([, name]) => !NO_TOWN.test(name));
    // The city of Köln knows that a report is about Köln, so this is no real place
    if (town) return { start: town.index + 3, end: town.index + town[0].length, hasName: !/^k(?:ö|oe)ln$/i.test(town[1]) };
  }
  const found = text.match(WITHOUT_NAME) ?? text.match(ENGLISH);
  const little = text.match(LITTLE);
  const end = found && found.index + found[0].length;
  // "Bei uns im Ort" is one part, not only "Ort"
  if (found && !(little && little.index < end && little.index + little[0].length >= end)) return { start: end - found[1].length, end, hasName: false };
  const word = little ?? (words <= SHORT_MESSAGE / 2 && text.match(FIRST_OR_LAST));
  return word ? { start: word.index, end: word.index + word[0].length, hasName: false } : null;
}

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
    // "Hauptbahnhof München": only a space, but a town or a district behind a place belongs to it
    const isLinked = LINK.test(between) || between === " " && ["district", "town"].includes(place.kind);
    if (before && place.start >= before.end && isLinked && !(/und|,|-/.test(between) && !/ecke/i.test(between) && before.number && place.number) && !(/^\s*,?\s*$|^[\s,]*in\s/i.test(between) && !["district", "town"].includes(place.kind) && !(["district", "town"].includes(before.kind) && place.street))) {
      before.end = place.end; before.street ||= place.street; before.number ||= place.number; before.parts += 1;
      before.strength = Math.max(before.strength, STRENGTH[place.kind]);
    } else joined.push({ ...place, parts: 1, strength: STRENGTH[place.kind] });
  }
  const points = (place) => place.strength * 2 + (place.number ? 3 : 0);
  let best = joined.reduce((winner, place) => (!winner || points(place) > points(winner) ? place : winner), null);
  if (best) best.hasName = true;
  best ??= findPlaceWithoutName(text);
  if (!best) return null;
  // "Spielplatz in der Musterstraße", "Eingang der Mensa der Uni Bayreuth"
  for (let i = 0; i < 3; i++) {
    const front = text.slice(0, best.start).match(FRONT) ?? text.slice(0, best.start).match(BUILDING_IN_FRONT);
    if (front) best.start -= front[0].length;
  }
  // "in Bayreuth am Bahnhof", "Berlin-Mitte"
  const behind = best.strength < 2 && (text.slice(best.end).match(BUILDING_BEHIND) ?? text.slice(best.end).match(/^-\p{Lu}\p{Ll}+(?!\p{L})/u));
  if (behind) best.end += behind[0].length;
  return { text: text.slice(best.start, best.end).trim(), start: best.start, end: best.end, hasName: best.hasName };
}

// "Schlossallee" says nothing about the topic. Spaces instead of the names keep all other words at their position
export function removePlaces(text, known) {
  for (const { start, end } of findAll(text, known)) text = text.slice(0, start) + " ".repeat(end - start) + text.slice(end);
  return text;
}

