// The page of the demo. The message is never sent anywhere
import { NO_TOPIC, prepareModel } from "./classifier.js";
import { judgeDanger } from "./danger.js";
import { findPlace, prepareNames, removePlaces } from "./places.js";
import { readSentence } from "./sentence.js";
import { ASK_BELOW, findTopic, isStillFirstGuess } from "./topic.js";

const element = (id) => document.getElementById(id);
const number = (value) => value.toLocaleString("de-DE", { useGrouping: "always" });
// The space may not break the line, so "23" and "%" stay together
const percent = (share) => Math.round(share * 100) + "\u00a0%";

// One word such as "Müll" is enough
const MIN_LETTERS = 4;
// Some names of the city are hard to understand, so the page shows simpler ones
const SIMPLE_NAMES = {
  "Defekte Oberfläche": "Straßenschäden",
  "Kölner Grün": "Parks und Grünflächen",
  "Schrott-Kfz": "Schrottautos",
  "Umlaufsperren": "Schranken und Poller",
  "Sonstiges": "Brunnen, Automaten, Sonstiges",
};
const showName = (category) => SIMPLE_NAMES[category] ?? category;
// A long message is not "ungenau", the model just does not know the problem
const MANY_WORDS = 7;
const message = element("message");
const fields = { topic: element("topic"), place: element("place"), danger: element("danger") };
let model;
let dangerModel;
let names;
let facts;
let typing = null;
// Notes below the topic wait until nobody has typed for this time (milliseconds)
const PAUSE = 1000;
let pause = null;
// Fields that the visitor changed. The program never overwrites them
const edited = new Set();

async function load(file) {
  // The browser asks if its saved copy is still current. An old copy would not fit a new version of this page
  const response = await fetch(file, { cache: "no-cache" });
  if (!response.ok) throw new Error(response.status);
  return response.json();
}

// ---- Fill in the form ----

// Show the same text behind the text field, with a marker on the words that filled the form
function markWords(parts) {
  const text = message.value;
  const fieldNames = Array.from({ length: text.length + 1 }, () => "");
  for (const [name, places] of Object.entries(parts)) {
    for (let { start, end } of places.filter(Boolean)) {
      // Always mark the whole word, for example "gefährlich" and not only "gefähr"
      while (/[\p{L}\p{N}]/u.test(text[start - 1] ?? "")) start--;
      while (/[\p{L}\p{N}]/u.test(text[end] ?? "")) end++;
      // A mark never starts or ends with a space
      while (start < end && /\s/.test(text[start])) start++;
      while (start < end && /\s/.test(text[end - 1])) end--;
      for (let index = start; index < end; index++) fieldNames[index] += name + " ";
    }
  }
  const nodes = [];
  for (let start = 0, end = 0; start < text.length; start = end) {
    while (end < text.length && fieldNames[end] === fieldNames[start]) end++;
    // Text nodes and not HTML, so typed code is only shown and never started
    const node = document.createElement(fieldNames[start] ? "mark" : "span");
    node.className = fieldNames[start];
    node.textContent = text.slice(start, end);
    nodes.push(node);
  }
  element("marked").replaceChildren(...nodes);
  message.style.height = "auto";
  message.style.height = message.scrollHeight + "px";
}

function setField(name, value) {
  fields[name].value = value;
  fields[name].classList.toggle("empty", !value || value === "no");
}

// If the AI is unsure, the visitor can click one of two guesses. If the topic was clear before, it stays in the field with a note
function showGuesses(results, isKept) {
  if (results.length && results[0].score < ASK_BELOW) {
    const isLong = message.value.trim().split(/\s+/).length >= MANY_WORDS;
    element("guesses").replaceChildren(isLong ? "Dieses Thema erkennt die KI nicht. Bitte wählen Sie selbst." : "Das ist noch zu ungenau. Was genau ist kaputt?");
    return;
  }
  const categories = results.slice(0, 2).map(({ category }) => category);
  // "kein passendes Thema" sounds natural only as the last guess
  categories.sort((a, b) => (a === NO_TOPIC) - (b === NO_TOPIC));
  const buttons = categories.map((category) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = category === NO_TOPIC ? "kein passendes Thema" : showName(category);
    button.onclick = () => { setField("topic", category); edited.add("topic"); fillForm(); };
    return button;
  });
  const guesses = buttons.flatMap((button, index) => [index ? " oder " : "Unsicher. Vielleicht ", button]);
  // The first guess is already in the field
  element("guesses").replaceChildren(...isKept ? ["Unsicher. Oder doch ", buttons[categories.indexOf(results[1].category)], "?"] : guesses);
}

const hasEnoughWords = (text = message.value) => (text.match(/\p{L}/gu) ?? []).length >= MIN_LETTERS;

// A person can only confirm a form that has a topic
function showButton(namesNothing, waits, needsName) {
  element("confirm").disabled = !hasEnoughWords() || !fields.topic.value;
  element("confirm").textContent = "Stimmt so";
  element("status").classList.remove("done");
  element("status").textContent = namesNothing && !fields.topic.value ? "Schreiben Sie, was kaputt ist."
    : waits ? ""
    : !fields.topic.value ? "Bitte wählen Sie ein Thema."
    // "Mensa" is a place, but which one?
    : needsName ? "Straße oder Stadt hilft beim Finden." : "";
}

function fillForm(hint = "", stillTyping = false) {
  clearTimeout(pause);
  pause = null;
  if (!model) return;
  const text = message.value;
  // Half words such as "Radw" give wrong answers, so the last word waits until it is finished
  const place = findPlace(text, names);
  const { finished, waits: isUnfinished } = readSentence(stillTyping ? text.replace(/[\p{L}\p{N}]+$/u, "") : text, place);
  const waits = stillTyping || isUnfinished;
  const ready = hasEnoughWords(finished);
  const textWithoutPlaces = removePlaces(finished, names);
  const danger = judgeDanger(dangerModel, finished, textWithoutPlaces);
  const answer = findTopic(model, textWithoutPlaces);
  const { results, importantWords } = answer;
  const [best] = results;
  // "Kein passendes Thema" also waits for the end, because the problem often comes last
  const tooEarly = waits && best.category === NO_TOPIC && fields.topic.value !== NO_TOPIC;
  const sure = ready && answer.sure && !tooEarly;
  const isKept = ready && !sure && isStillFirstGuess(answer, fields.topic.value);
  const hasTopic = sure || isKept;
  // "Bayreuth" alone has no danger yet
  const dangerIsClear = ready && (hasTopic || !isUnfinished);

  const found = {
    topic: [hasTopic ? best.category : "", hasTopic && best.category !== NO_TOPIC ? importantWords : []],
    place: [place?.text ?? "", [place]],
    danger: [dangerIsClear ? (danger ? "yes" : "no") : "", dangerIsClear ? danger ?? [] : []],
  };
  for (const name of edited) delete found[name];
  for (const [name, [value]] of Object.entries(found)) setField(name, value);
  fields.topic.options[0].textContent = ready && !waits ? "Bitte wählen" : "Noch offen";
  fields.place.placeholder = ready ? "Nicht erkannt" : "Noch offen";
  // New guesses change the height of the form, so they never come between two letters
  if (!stillTyping || !hasEnoughWords() || sure) showGuesses(ready && !waits && !sure && found.topic ? results : [], isKept);
  const outside = found.topic?.[0] === NO_TOPIC;
  element("hint").textContent = hint || (outside ? "Diese Meldung liest ein Mensch und leitet sie weiter." : "");
  markWords(Object.fromEntries(Object.entries(found).map(([name, [, words]]) => [name, words])));
  // "Laterne kaputt" or "Loch vor der Mensa": a visitor should see what is missing
  showButton(!ready || isUnfinished, waits, !outside && found.place && !place?.hasName);
}

// A note outside the form with an arrow to the text. It goes away when the visitor clicks into the text
function showInvitation(visible) {
  if (visible) drawArrow();
  element("invitation").classList.toggle("visible", visible);
}

// The arrow starts at the note and ends behind the last word of the message
function drawArrow() {
  const stage = document.querySelector(".stage").getBoundingClientRect();
  const note = element("invitation").getBoundingClientRect();
  const words = element("marked").lastElementChild.getClientRects();
  const lastLine = words[words.length - 1];
  const isBelow = note.top > lastLine.bottom;
  const start = [note.right - stage.left + 10, (note.top + note.bottom) / 2 - stage.top];
  // On a phone the note is above the form, so the arrow only goes down into the field
  const end = isBelow ? [lastLine.right - stage.left + 14, lastLine.bottom - stage.top + 6]
    : [start[0] + 34, stage.height - document.querySelector(".demo").offsetHeight + 34];
  // The curve stays right of the example buttons
  const bend = isBelow ? [[start[0] + 95, start[1] + 4], [Math.max(end[0] + 85, start[0] + 75), end[1] + 95]]
    : [[start[0] + 22, start[1] - 2], [end[0] + 4, start[1] + 8]];
  // The two short lines of the arrowhead lie left and right of the direction of the curve
  const angle = Math.atan2(end[1] - bend[1][1], end[0] - bend[1][0]);
  const side = (turn) => [end[0] - 13 * Math.cos(angle + turn), end[1] - 13 * Math.sin(angle + turn)];
  const [curve, head] = element("arrow").children;
  curve.setAttribute("d", `M${start} C${bend[0]} ${bend[1]} ${end}`);
  head.setAttribute("d", `M${side(0.55)} L${end} L${side(-0.55)}`);
}

// An empty text field and the cursor in it
function startOwnText() {
  showMessage("");
  message.focus();
}

function confirmForm() {
  // A quick visitor can click before the last word was read
  if (pause !== null) fillForm();
  if (element("confirm").disabled) return;
  if (element("confirm").textContent !== "Stimmt so") {
    startOwnText();
    return;
  }
  element("confirm").textContent = "Neue Meldung";
  element("status").classList.add("done");
  element("status").textContent = "Geprüft. In der vollen Version wäre die Meldung jetzt gespeichert.";
}

function showMessage(text, hint) {
  stopExample();
  message.value = text;
  edited.clear();
  fillForm(hint);
  showInvitation(text !== "");
}

function stopExample() {
  clearInterval(typing);
  typing = null;
}

// Write the first example letter by letter, so everyone sees how the form fills itself
function typeExample(text) {
  if (document.hidden || matchMedia("(prefers-reduced-motion: reduce)").matches) return showMessage(text);
  let length = 0;
  typing = setInterval(() => {
    length++;
    message.value = text.slice(0, length);
    fillForm("", length < text.length);
    if (length === text.length) {
      stopExample();
      showInvitation(true);
    }
  }, 28);
}

// ---- Map ----

function draw(tag, attributes) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  return node;
}

const add = (numbers) => numbers.reduce((sum, value) => sum + value, 0);

function drawMap(city) {
  const districts = city.districts.map(([name, shape, counts]) => {
    const node = draw("path", { d: shape, class: "district" });
    node.onpointerenter = () => showPlace(node, name, counts);
    // A finger leaves at once, so the district stays chosen
    node.onpointerleave = (event) => event.pointerType === "mouse" && showPlace(null);
    return node;
  });
  // All dots of one topic are one line that only has round ends
  const dots = city.dots.map((places) => {
    let line = "";
    for (let index = 0; index < places.length; index += 2) line += `M${places[index]} ${places[index + 1]}h0`;
    return draw("path", { d: line, class: "dots" });
  });
  element("map").setAttribute("viewBox", `-4 -4 ${city.size[0] + 8} ${city.size[1] + 8}`);
  element("map").append(...districts, draw("path", { d: city.water, class: "water" }),
    draw("path", { d: city.islands, class: "island" }), ...dots);
  const labels = draw("g", { class: "labels" });
  for (const [name, x, y] of city.labels) {
    const label = draw("text", { x, y });
    label.textContent = name;
    labels.append(label);
  }
  element("map").append(labels);

  // The most frequent topics are enough to choose from. -1 means all topics
  const numbers = city.dots.map((places) => places.length / 2);
  const frequent = [...numbers.keys()].sort((a, b) => numbers[b] - numbers[a]).slice(0, 7);
  let chosen = -1;
  let shown = -1;
  // The district that is shown now
  let place = [null];

  function showTopic(topic) {
    shown = topic;
    showPlace(...place);
    dots.forEach((node, index) => {
      node.classList.toggle("quiet", topic !== -1 && topic !== index);
      node.classList.toggle("chosen", topic === index);
    });
    // The chosen dots lie on top of the others
    if (topic !== -1) labels.before(dots[topic]);
  }

  element("topics").append(...[-1, ...frequent].map((topic) => {
    const button = document.createElement("button");
    button.type = "button";
    const name = document.createElement("span");
    name.textContent = topic === -1 ? "Alle Themen" : showName(city.categories[topic]);
    button.append(name, number(topic === -1 ? add(numbers) : numbers[topic]));
    button.setAttribute("aria-pressed", topic === chosen);
    button.onpointerenter = () => showTopic(topic);
    button.onpointerleave = () => showTopic(chosen);
    button.onclick = () => {
      chosen = topic;
      showTopic(topic);
      for (const other of element("topics").querySelectorAll("button")) other.setAttribute("aria-pressed", other === button);
    };
    const row = document.createElement("li");
    row.append(button);
    return row;
  }));

  const rest = document.createElement("li");
  const restName = document.createElement("i");
  restName.textContent = `${numbers.length - frequent.length} weitere Themen`;
  rest.append(restName, number(add(numbers) - add(frequent.map((topic) => numbers[topic]))));
  element("topics").append(rest);
  element("dot-count").textContent = number(add(numbers));

  function showPlace(node, name, counts) {
    place = [node, name, counts];
    for (const other of districts) other.classList.toggle("active", other === node);
    if (!node) return element("place-info").replaceChildren(`${matchMedia("(hover: hover)").matches ? "Zeigen" : "Tippen"} Sie auf einen Stadtteil.`);
    const title = document.createElement("strong");
    // A long name like "Humboldt/Gremberg" may break after the slash
    title.textContent = name.replace("/", "/\u200b");
    const amount = shown === -1 ? add(counts) : counts[shown];
    const most = counts.indexOf(Math.max(...counts));
    element("place-info").replaceChildren(title, `${number(amount)} ${amount === 1 ? "Meldung" : "Meldungen"}`,
      document.createElement("br"), shown !== -1 ? showName(city.categories[shown]) : amount ? `Oft: ${showName(city.categories[most])}` : "");
  }
  showPlace(null);
}

// ---- Start ----

message.oninput = () => {
  // Copied text can contain other spaces, or "ü" as "u" and two dots
  const clean = message.value.normalize("NFC").replaceAll("\u00a0", " ");
  if (clean !== message.value) message.value = clean;
  if (!clean.trim()) edited.clear();
  stopExample();
  showInvitation(false);
  fillForm("", true);
  pause = setTimeout(fillForm, PAUSE);
};
// If the whole text is replaced, it is a new message with a new form
message.onbeforeinput = () => {
  if (!message.value || message.selectionStart !== 0 || message.selectionEnd !== message.value.length) return;
  edited.clear();
  setField("topic", "");
};
// Whoever clicks while the example is still being typed wants to write, so half of the example would be in the way
message.onfocus = () => {
  if (typing) { message.value = ""; fillForm(); }
  stopExample();
  showInvitation(false);
};
element("confirm").onclick = confirmForm;
// The whole example is selected, so typing replaces it
element("invitation").onclick = () => { message.focus(); message.select(); };
for (const [name, field] of Object.entries(fields)) {
  field.oninput = () => {
    edited.add(name);
    setField(name, field.value);
    // The words for this field are no longer marked
    fillForm(field === fields.topic ? "" : element("hint").textContent);
  };
}
for (const button of document.querySelectorAll("button[data-text]")) {
  button.onclick = () => {
    showMessage(button.dataset.text, button.dataset.hint);
    // The buttons further down are far away from the form
    if (button.closest(".tries")) document.querySelector(".demo").scrollIntoView({ block: "center" });
  };
}
// The text field needs a new height when the lines break in other places
addEventListener("resize", () => { message.style.height = "auto"; message.style.height = message.scrollHeight + "px"; if (element("invitation").classList.contains("visible")) drawArrow(); });

try {
  const [modelFile, dangerFile, namesFile, factsFile, city] = await Promise.all(
    [load("model.json"), load("danger_model.json"), load("names.json"), load("facts.json"), load("map.json")]);
  facts = factsFile;
  dangerModel = prepareModel(dangerFile);
  model = prepareModel(modelFile);
  names = prepareNames(namesFile);
  const values = { ...facts, ...facts.comparison };
  for (const node of document.querySelectorAll("[data-fact]")) node.textContent = number(values[node.dataset.fact]);
  for (const node of document.querySelectorAll("[data-bar]")) {
    const bar = document.createElement("span");
    bar.style.width = `${values[node.dataset.bar] * 100}%`;
    node.append(bar, percent(values[node.dataset.bar]));
  }
  for (const node of document.querySelectorAll("[data-missed]")) {
    const bar = document.createElement("span");
    const missed = facts.dangers.missed[node.dataset.missed];
    bar.style.width = `${missed / facts.dangers.tested * 100}%`;
    node.append(bar, `${missed} von ${facts.dangers.tested}`);
  }
  for (const node of document.querySelectorAll("[data-percent]")) node.textContent = percent(values[node.dataset.percent]);
  element("weak").textContent = percent(facts.categories.find(({ name }) => name === "Straßenmarkierung").right);
  // "Kein passendes Thema" comes last
  const topics = [...model.categories].sort((a, b) => (a === NO_TOPIC) - (b === NO_TOPIC));
  fields.topic.append(new Option("Noch offen", ""), ...topics.map((name) => new Option(showName(name), name)));
  drawMap(city);
  fillForm();
  // Maybe the visitor was faster than the download
  if (!message.value && document.activeElement !== message) typeExample(document.querySelector(".examples button").dataset.text);
} catch {
  element("status").textContent = "Das Programm konnte nicht geladen werden. Bitte laden Sie die Seite neu.";
}
