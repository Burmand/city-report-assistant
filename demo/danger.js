// Is a person likely to get hurt? The rules follow docs/labelling_rules.md
import { classify } from "./classifier.js";

// The rules know typical words. A small model also finds dangers that are described in other words
// It decides from this score on. A missed danger is worse than a false alarm, so the limit is not higher
const DANGER_FROM = 0.45;

// Each rule describes one kind of dangerous situation. The word that was found is marked on the page
const rule = (pattern) => new RegExp(pattern
  // ‹ stands for "a word starts here", › for "a word ends here", and … for "a few words in the same sentence"
  // A dot in "Str." or "14.11." does not end the sentence
  .replaceAll("‹", "(?<![\\p{L}\\p{N}])").replaceAll("›", "(?![\\p{L}\\p{N}])").replaceAll("…", "(?:[^.!?\\n]|(?<=str|\\d)\\.|\\.(?=\\d)){0,60}?"), "iu");

// These parts are removed before the search
const DENIED = rule([
  // "Keine Gefahr", "nicht gefährlich", "zum Glück niemand verletzt"
  "‹(?:kein(?:e|en|er|erlei)?|nicht|niemand(?:en|em)?|nie|ohne)›(?: (?:wurde|ist|hat|sich|wirklich|so|besonders|mehr|akute|große|direkte|unmittelbare|dabei|jemand)){0,3} (?:gefahr|gefähr|gefaehr|unfall|verletz|gestürzt|gestuerzt|stolper|scherben|schlagl|loch)\\p{L}*",
  // A hole in a net or a hedge, and a hole that is already repaired
  "‹loch…(?:budget|kasse|haushalt|konto|geldbeutel|socken?|hose|jacke|magen|bauch)›",
  "‹(?:im|in der|in dem) \\p{L}*(?:netz|hecke|zaun|schlauch|reifen)\\p{L}*…‹(?:loch|löcher)›|(?:netz|hecke|zaun|schlauch|reifen)\\p{L}* ha(?:t|ben)…‹(?:loch|löcher)›|‹(?:loch|löcher)› (?:im|in der|in dem|am) (?:\\p{L}*netz|hecke|\\p{L}*zaun|\\p{L}*reifen|dach|wand)|‹herz›…gebrochen",
  "loch\\p{L}*…(?:wurden?|ist|sind) (?!nicht|nie|noch)(?:\\p{L}+ )?(?:repariert|behoben|beseitigt|geschlossen|gefüllt)›",
  // The traffic light works, only the timing is bad
  "ampel ist nicht (?:defekt|kaputt)",
].join("|"));

// The model compares parts of words, and "gefahren" or "ungefähr" have the same parts as "Gefahr" and "gefährlich"
// "Das Licht brennt" is no fire, and "Kippen" are cigarette ends
const LOOKS_LIKE_DANGER = rule("‹(?:licht|lampe|laterne|beleuchtung)\\p{L}*…brenn(?:t|en)›|(?<!zu )‹kippen›(?! um)|(?:teich|weiher|see)› (?:ist )?umgekippt|‹(?:vorbei|weg|los|mit|hin|zurück|durch|vor)?gefahren›|‹ungef(?:ä|ae)hr\\p{L}*");

const GROUND = "(?:gehweg|geh- und radweg|radweg|fahrradweg|fußweg|fussweg|bürgersteig|buergersteig|fahrbahn|straße|strasse|weg|spur|boden|radspur|radstreifen|treppe)";
// Up to five seconds, but not "alle 5 Sekunden"
const FEW_SECONDS = "(?<!alle )‹(?:[1-5]|zwei|drei|vier|fünf|wenigen|paar) ?(?:sekunden?|sek|seconds?)›";
const ACROSS = "(?:‹(?:ü|ue)berquer|‹(?:r|hin)(?:ü|ue)ber›|‹(?:ü|ue)ber (?:die|eine|diese|den|einen) (?:\\p{L}+ )?(?:\\p{L}*stra(?:ß|ss)e|fahrbahn|kreuzung|ampel|überweg)›|‹cross)";
const RULES = [
  // Somebody got hurt, or nearly
  "(?:kann|können|könnte|könnten|kommt|kommen|droht|drohen)…(?:reinfallen|hineinfallen|runterfallen|hinunterfallen|durchfallen|rausfallen|hinfallen|reinstürzen|abstürzen|‹stürzen|‹fallen›|ausrutschen|umknicken|gegenlaufen|dagegenlaufen|verletzen|‹schneiden|hängen ?bleiben)|bleib" + "\\p{L}*…(?:fuß|fuss|rad|reifen|man|kinder)…hängen›|‹man bleibt…hängen›|" +
  "(?<!um|ein|ab)gest(?:ü|ue)rzt|(?:jemand|noch einer|kinder?|leute|man|radfahrer) (?:stürzt|stuerzt|reinfällt|hinfällt)|gestolpert|hingefallen|hingelegt|hingeflogen|(?:runter|drüber|hinein|rein|um|drueber|darüber)gefallen|verletz|(?:arm|bein|hand|fuß|fuss|gelenk|knöchel|nase|rippe)\\p{L}*…gebrochen|‹(?:mich|sich|mir|finger|hand|fuß|fuss|bein|arm|kind|sohn|tochter)›…(?:geschnitten|verbrannt)›|gebissen|‹bissige|‹bei(?:ß|ss)t›|angegriffen|ins krankenhaus|im krankenhaus gelandet|hängen ?geblieben|haengen ?geblieben|fast (?:überfahren|angefahren|gekracht|umgefahren|erwischt|gefallen|gestürzt|drüber)|beinahe…(?:unfall|sturz|gefallen|angefahren|überfahren)|(?:kind|frau|mann|radfahrer\\p{L}*|fußgänger\\p{L}*|jemand|mutter|tochter|sohn|oma|nachbarin?)…‹(?:gefallen|gestürzt|angefahren)›|ausgerutscht|ausgeglitten|auf den kopf|den kopf…(?:stößt|stoßen|gestoßen)|‹(?:schwere[rn]? |schlimme[rn]? )?(?:stürze›|kollision|zusammenst(?:oß|öße))|‹kollidiert|‹überfahren (?:wird|werden)|(?:den hals|die knochen) (?:brechen|zu brechen)|brechen sich|(?:fast|beinahe|knapp)…(?:vom (?:sattel|rad|fahrrad)|vorbei›)|(?:kind|frau|mann|radfahrer\\p{L}*|fußgänger\\p{L}*|oma)…(?:(?:dagegen|hinein|rein) ?|gegen \\p{L}+ \\p{L}+ )(?:gefahren|gelaufen)",
  // The text names the danger
  "‹(?:\\p{L}*gefahr(?!en|gut|stoff)\\p{L}*|\\p{L}*gefahren(?:stelle|quelle|situation|potenzial|potential|bereich)\\p{L}*)|(?<!un)gefähr(?:lich|det|dung)|gefaehr(?:lich|det|dung)|lebensmüde|stolper|sturz(?!regen|bach)|absturz|‹unfall(?!wagen|auto|fahrzeug|flucht|stelle|wrack|schaden)|verkehrsunfall|unfälle|unfallgefahr|unfallschwerpunkt",
  // Sharp and harmful things
  "scherben|(?:glas)?splitter›|glasbruch|glas\\p{L}*…(?:zerschlagen|zersplittert)|(?:kaputte|zerschlagene|zerbrochene) (?:glas)?flasche|zersprungen|glasscheibe…(?:kaputt|zerbroch|liegt)|zerbrochene (?:flasche|scheibe)|(?:benutzte|gebrauchte|alte|liegen|liegt|lag|mit|voller|sind)…‹spritzen?›|‹spritzen?› (?:auf|im|in|am|vor|neben|liegen|und|gefunden|entdeckt)|scheibe\\p{L}*…(?:eingeschlagen|zerschlagen|zersplittert)|kanüle|scharf(?:e|en|er|es|kantig\\p{L}*)› ?(?:kante|metall|ecke|spitze|schiene|gegenst)?|‹nägel|rostige? nagel|spitze(?:s|r)? (?:metall|stange|eisen|draht)|(?:schraube|draht|eisen|stange|metall\\p{L}*|nagel|bolzen)…(?:raus|ragt|ragen|steht heraus|hervor|herausst|absteh)|rattengift|giftköder|asbest|prozessionsspinner|riesenbärenklau|herkulesstaude|jakobskreuzkraut|chemikalien|wespen|benzin",
  // Traffic lights
  "(?<!(?:knopf|taster|taste|drücker|ton|signal\\p{L}*)[^.!?\\n]{0,30})ampel(?:anlage)?› (?:(?:ist|hier|ganz|total|komplett|schon|wieder) ){0,2}(?:kaputt|defekt)›|ampel[^.!?\\n]{0,120}gar nichts|ampel(?!schaltung)…(?:(?<!man |wer |nie )‹aus›(?! (?:der|dem|den|richtung|fahrtrichtung|\\p{L}+ (?:\\p{L}+ )?kommend))|ausgefallen|ausfall|dunkel|‹tot›|schwarz|außer betrieb|ausser betrieb|ohne funktion|(?:geht|gehen|funktioniert|leuchtet|zeigt|schaltet) gar nicht|blinkt|verdreht|vertauscht|abgeknickt|umgeknickt|verbogen|hängt|dauerrot|leuchtet nicht)|ampel…(?:bleibt|immer|dauerhaft|permanent|ständig|dauernd|stets|nur|ewig)(?! (?:sehr |so |zu |viel zu )?lang)(?! noch)…‹(?:rot|gelb)›|ampel…(?:wird|werden|schaltet|zeigt|springt|geht|kommt|hat)…(?:nicht mehr|nie|nicht|kein)…grün|(?<!(?:knopf|taster|taste|drücker|ton|signal\\p{L}*)[^.!?\\n]{0,30})ampel(?!schaltung|phase)\\p{L}*(?:[ /-]+(?:\\p{L}*str\\.|[\\p{L}\\d]+)){0,10} (?:funktionier(?:t|en)|geht|gehen)(?: \\p{L}+){0,3} nicht›|(?:geht|funktioniert)(?: \\p{L}+){0,4} \\p{L}*ampel(?: \\p{L}+){0,2} nicht›|roten ampel…(?:lampe|licht)…(?:kaputt|defekt|aus›)|(?:ausgefallen|ausfall|defekt\\p{L}*)…ampel(?:anlage|n)›|‹(?:rot(?:es|e)?(?: |-)?(?:licht|lampe|leuchtmittel|birne|phase)?)›…(?:defekt|kaputt|ausgefallen|leuchtet nicht|fehlt|geht nicht)|ampel…rot…(?:defekt|kaputt|ausgefallen|leuchtet nicht)|‹(?:gleichzeitig|beide|alle)›…‹grün›|dauerrot|‹(?:lza|lichtsignalanlage|lichtzeichenanlage)›…(?:verdreht|blinkt|ausgefallen|‹aus›|außer betrieb|defekt)|ampel\\p{L}*…(?:am blinken|außer betrieb|abgerissen|nicht funktioniert)",
  // Holes, missing covers, loose plates
  "schlagl?(?:o|ö|oe)|‹(?:tiefes? |großes? |riesiges? |grosses? )?loch›|‹l(?:ö|oe)cher›|krater|‹grube|baugrube|(?:gull(?:y|i)|kanal(?!str)|schacht|deckel)\\p{L}*…(?:fehlt|fehlen|‹offen|‹weg›|klappert|lose|locker|gebrochen|eingebrochen|abgesackt|abgesenkt)|(?:fehlt|fehlen)…(?:gull(?:y|i)|kanal|schacht)\\p{L}*deckel|‹(?:fehlende[rnms]?|offene[rnms]?|lose[rnms]?|lockere[rnms]?|defekte[rnms]?|kaputte[rnms]?) (?:gull|kanal|schacht)|(?:offene[rnms]?) ‹(?:deckel|graben)|(?:platte|pflaster|stein|bordstein|asphalt|boden|gehweg|bürgersteig|kante|wurzel)\\p{L}*…(?:hoch(?:steh|st|gedrückt|gekomm|gehoben)|stehen hoch|steht hoch|wackel|kippel|locker|‹lose|abgesackt|abgesenkt|eingebrochen|unterspült)|(?:wackel\\p{L}*|lose|lockere|hochstehende|abgesackte|kippelnde|gelockerte)…(?:platte|pflaster|stein|geländer|stufe)|(?:fehlt|fehlen)…‹stufen?›|(?:geländer|handlauf|brüstung|klettergerüst|klettergerät|spielgerät|schaukel|rutsche|wippe|karussell|kletterturm)\\p{L}*…(?:wackel|locker|‹lose|abgebrochen|gebrochen|herausgerissen|durchgerostet|verfault|morsch)|stufe…(?:fehlt|gebrochen|herausgebrochen|lose|locker|kaputt)|geländer…(?:fehlt|lose|locker|abgebrochen|gebrochen|kaputt)",
  // Too dark to see the way
  "stock ?dunkel|‹(?:komplett|völlig|gänzlich)(?:e|er)? (?:unbeleuchtet|dunkelheit)|‹(?:keine|keinerlei|ohne)›(?: \\p{L}+)? ?beleuchtung›|beleuchtung›…(?:ausgefallen|komplett aus)|(?:komplette|gesamte|ganze)n? \\p{L}*beleuchtung|(?:unterführung|tunnel|treppe)…beleuchtung…(?:funktioniert|geht|brennt|leuchtet)…nicht|stockfinster|zappenduster|finster|‹(?:sehr|völlig|komplett|total|ganz|absolut|richtig|so|extrem|ziemlich) dunkel|(?:dunkel|kein licht|unbeleuchtet|licht\\p{L}*…(?:aus|defekt|kaputt)|lampe\\p{L}*…(?:aus|defekt|kaputt)|laterne\\p{L}*…(?:aus|defekt|kaputt))…(?:treppe|unterführung|zebrastreifen|überweg|tunnel|kreuzung|schulweg)|stufen…(?:nicht|kaum|schlecht)…(?:sehen|sieht|sichtbar)|sieht…stufen (?:nicht|kaum)|(?:treppe|unterführung|tunnel)…(?:laterne|licht|lampe|beleuchtung)\\p{L}*…(?:‹aus›|geht nicht|funktioniert nicht|brennt nicht)|(?:licht|lampe|laterne|beleuchtung)\\p{L}*…(?:treppe|unterführung|tunnel)…(?:‹aus›|kaputt|defekt|geht nicht|funktioniert nicht|brennt nicht)|(?:treppe|unterführung|zebrastreifen|fußgängerüberweg|überweg|tunnel|schulweg)…(?:dunkel|kein licht|ohne licht|unbeleuchtet|nicht beleuchtet|lampe\\p{L}* (?:sind )?(?:aus|defekt|kaputt)|licht\\p{L}*…(?:aus|defekt|kaputt))|(?:fehlt|fehlen|fehlende)…(?:treppe|unterführung|zebrastreifen|überweg|tunnel|schulweg)…(?:beleuchtung|licht|laterne)|‹sieht…‹(?:kinder|fußgänger|fussgänger|radfahrer|schüler)›…(?:nicht|kaum|schlecht|zu spät)›|‹(?:kinder|fußgänger|fussgänger|radfahrer|schüler)›…(?:nicht|kaum|schlecht|zu spät) (?:zu )?(?:sehen|gesehen|erkenn\\p{L}*|sichtbar)›|(?:alle|sämtliche|mehrere|keine)(?: \\p{L}+)? (?:laterne|lampe|straßenlaterne|straßenlampe|lichter|leuchte)\\p{L}*…(?:aus›|ausgefallen|defekt|kaputt|brennt|brennen|dunkel|leuchtet|funktion)|(?:ganze|gesamte|komplette)[nr]? (?:straße|strasse|weg|park|siedlung)…(?:dunkel|ohne licht|kein licht|unbeleuchtet)",
  // Something falls down or lies in the way
  "(?:fassade|putz|beton|mauer|balkon|brücke)…bröckel|laterne\\p{L}*…umgefahren|(?:dachziegel|ziegel|beton|putz|steine?|brocken|fassade|eiszapfen|dachlawine|teile|platten)\\p{L}*…(?:fällt|fallen|gefallen|stürzen)…(?:runter|herunter|herab|auf)|(?:fällt|fallen)…(?:dachziegel|ziegel|beton|putz|‹steine?|brocken|eiszapfen|schnee vom dach)|‹droht(?! (?:zu |ständig zu )?(?:verstopf|verschwinden|überlauf))|nur noch an (?:einer|einem)|umzustürzen|umzukippen|umzufallen|abzubrechen|herabfall|herunterfall|runterfall|runterkomm|runterzufallen|herabstürz|(?:‹ast›|äste|baum|zweig)…(?:abgebrochen|gebrochen|hängt lose|hängen lose|lose im|gekracht|umgestürzt|umgefallen|umgeknickt|gestürzt)|(?:abgebrochen|abgeknickt|angebrochen|umgestürzt|umgefallen|umgeknickt)\\p{L}* (?:ast›|äste|baum|bäume|laterne|mast|ampel)|toter baum|bäume?…schief|‹kippt (?:\\p{L}+ )?um›|umkipp|(?:kann|könnte|wird|gleich|bald)…(?:umfallen|umstürzen|herunterfallen|abbrechen|einstürzen)|fällt (?:gleich|bald)|(?:kette|seil|schaukel|halterung)\\p{L}*…gerissen|" +
  `(?:schild|gitter|bake|absperr|poller|pfosten|stange|mast|ast›|äste|(?<!schlag)baum|laterne|bauzaun|bauzäune|zaun|zäune|bäume|balken|stein|brocken|metall|halterung|kabel)\\p{L}*…(?:lieg|ragt|ragen|umgekippt|umgefallen|gefallen|gestürzt)…(?:auf|in|über|quer)…‹${GROUND}›|(?:liegt|liegen|lag)…(?:baum|bäume|‹ast›|äste|mast|laterne|stange|bauzaun|bauzäune|zaun|absperrgitter)…(?:auf|über|quer)…‹${GROUND}›|(?:schild|laterne|mast|ampel)\\p{L}*…(?:wackelt|locker|‹lose)…(?:fällt|fallen|umfallen|kippt|kippen)|hindernis…${GROUND}|kopfhöhe|` +
  // On a motorway, everything on the road is dangerous. Oil is slippery on every road
  "‹(?:liegt|liegen|lag|läuft|laufen|reifen|holz|balken|bretter?|leiter|teile|reh)›…auf der (?:autobahn|a ?\\d+)›|auf der (?:autobahn|a ?\\d+)›…‹(?:liegt|liegen|lag|läuft|laufen)›|‹ölspur|‹öl(?:fleck|lache)?›…‹(?:auf|über) (?:der|dem|die|den) (?:\\p{L}*(?:straße|strasse|weg)|fahrbahn|kreuzung|brücke)›",
  // Electricity, gas, fire
  "stromkabel|stromschlag|(?:kabel|drähte|leitung)\\p{L}*…(?:‹offen|‹hängt|‹hängen|raus|heraus|frei|blank|lose|guck|schau)|(?:offene[nmrs]?|freiliegende[nmrs]?|lose[nmrs]?|blanke[nmrs]?|hängende[nmrs]?) (?:strom)?(?:kabel|leitung|drähte)|(?:klappe|stromkasten|verteilerkasten|schaltkasten|sicherungskasten|mast)…‹offen|(?:riecht|geruch|stinkt)…‹gas›|gasgeruch|‹es brennt›|(?:mülleimer|mülltonne|papierkorb|tonne|container|gebüsch) (?:\\p{L}+ )?brennt|‹funkt›|‹funken|‹brennt (?:ein|es|lichterloh)|‹feuer›|‹glüh(?!birne|lampe|wein|licht)|flammen",
  // Bad view, slippery ground, wrong way
  "(?:versperr|verdeck|nimmt|behinder)\\p{L}*…‹sicht›|sichtachse|sicht(?!bar|lich|schutz)…(?:behinder|versperr|eingeschränkt|verdeckt|genommen|blockier|schlecht|nimmt|‹null)|(?:kaum|fast nichts|nichts|nicht)…(?:einseh|einzusehen)|schlecht einsehbar|glatteis|spiegelglatt|rutschig|‹glätte|straßenglätte|(?:sehr|extrem|total) glatt|(?:straße|strasse|weg|steig|treppe|brücke|platz) (?:ist|sind) (?:\\p{L}+ )?glatt›|(?:hecke|busch|büsche|gebüsch|sträucher)\\p{L}*…(?:nichts|nicht|kaum)…(?:sieht|sehen)›|falsche(?:n|r)? (?:richtung|seite)|geisterfahrer|(?:kind|leute|menschen|personen|jugendliche|schüler)\\p{L}*…(?:(?:auf|über) (?:die|den) gleisen?|ins gleis)›|(?:schul|kita|kindergarten|kinder|spielplatz|zebrastreifen)\\p{L}*…(?:‹rasen (?:\\p{L}+ ){0,3}(?:autos?|leute|fahrer|motorräder|lkws?|roller)|(?:autos|fahrer|leute|motorräder|lkws?) (?:\\p{L}+ ){0,4}rasen›|‹rast›|gerast)|(?:‹rasen (?:\\p{L}+ ){0,3}(?:autos?|leute|fahrer|motorräder|lkws?)|(?:autos|fahrer|leute|motorräder|lkws?) (?:\\p{L}+ ){0,4}rasen›|‹rast›)…(?:schul|kita|kindergarten|kinder|spielplatz|zebrastreifen)|(?:einfahrt verboten|verbot der einfahrt)…(?:fehlt|umgefahren|entfernt|abgerissen|nicht)|(?:fahren|biegen)…(?:falsch rein|in den gegenverkehr)|(?:stopp?|vorfahrts?)(?:-| )?(?:schild|zeichen)\\p{L}*…(?:fehlt|umgefahren|verdreht|‹weg›|umgefallen|umgeknickt|abgerissen|zugewachsen|nicht (?:mehr )?(?:zu )?(?:sehen|sichtbar|erkenn))|(?:fehlt|sieht)…(?:stopp?|vorfahrts?)(?:-| )?schild|(?:nicht|schlecht|kaum|ungenügend|unzureichend)(?: (?:richtig|gut|mehr|ausreichend|ordentlich))? (?:abgesperrt|abgesichert|gesichert)›|‹(?:ausweichen|laufen|gehen|fahren|müssen|muss)›…auf (?:die )?(?:\\p{L}+ ){0,2}(?:fahrbahn|straße)›(?! (?:zu )?(?:achten|warten))|auf der (?:fahrbahn|straße) (?:laufen|gehen|fahren) (?:müssen|muss)|auf (?:die|der) (?:fahrbahn|straße)…(?:ausweichen|auszuweichen|ausgewichen)|gefriert|gefroren|vereist|nicht gestreut|(?:unterführung|tunnel)…(?:unter wasser|überflutet)",
  // Nobody gets across a road in three seconds. "Grünphase zu kurz" alone is no danger
  `${FEW_SECONDS}…${ACROSS}|${ACROSS}…${FEW_SECONDS}|fu(?:ß|ss)gänger\\p{L}*…${FEW_SECONDS}…grün|${FEW_SECONDS}…grün…fu(?:ß|ss)gänger`,
  // The most important English words
  "pothole|(?:get|gets|got|been) (?:hurt|injured)|‹injured|dangerous(?!ly good)|broken glass|(?:almost|nearly) (?:fell|crashed|hit)|‹fell (?:down|over|off)|traffic lights?…(?:not working|broken|out›|‹off›)|stop sign…(?:missing|gone|down›)",
].map(rule);

// Spaces keep the position of all other words
const remove = (pattern, text) => text.replace(new RegExp(pattern.source, "giu"), (found) => " ".repeat(found.length));
const withoutDenied = (text) => remove(DENIED, text);

// How sure is the model? 1 means danger, 0 means no danger
export function askDangerModel(model, textWithoutPlaces) {
  const { results, importantWords } = classify(model, remove(LOOKS_LIKE_DANGER, withoutDenied(textWithoutPlaces)));
  return { score: results.find(({ category }) => category === "yes").score, importantWords };
}

// The words that speak for danger, or null if nobody is likely to get hurt
export function judgeDanger(model, text, textWithoutPlaces) {
  const word = findDanger(text);
  if (word) return [word];
  // "Ampel" or "Schaukel" alone says nothing about a danger
  if (!/\S\s+\S/.test(text.trim())) return null;
  const { score, importantWords } = askDangerModel(model, textWithoutPlaces);
  return score >= DANGER_FROM ? importantWords : null;
}

// Rules: the first words that speak for danger with their position in the text, or null
export function findDanger(text) {
  const rest = withoutDenied(text);
  let first = null;
  for (const pattern of RULES) {
    const found = rest.match(pattern);
    if (found && (!first || found.index < first.index)) first = found;
  }
  if (!first) return null;
  // Mark whole words: "Schlaglö" becomes "Schlaglöcher"
  const start = first.index - text.slice(0, first.index).match(/\p{L}*$/u)[0].length;
  const end = first.index + first[0].length;
  const found = text.slice(start, end + text.slice(end).match(/^\p{L}*/u)[0].length);
  return { text: found, start, end: start + found.length };
}
