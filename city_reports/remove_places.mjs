// Remove the names of places from texts with the same code as the page. The model learns and answers without them
// Start: node remove_places.mjs, with a JSON list of texts as input
import { readFileSync } from "node:fs";
import { prepareNames, removePlaces } from "../demo/places.js";

const names = prepareNames(JSON.parse(readFileSync(new URL("../demo/names.json", import.meta.url), "utf-8")));
const texts = JSON.parse(readFileSync(0, "utf-8"));
console.log(JSON.stringify(texts.map((text) => removePlaces(text, names))));
