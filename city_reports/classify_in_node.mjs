// Run the browser code of the demo outside the browser, to measure it with Python
// Start: node classify_in_node.mjs model.json danger_model.json, with a JSON list of texts as input
import { readFileSync } from "node:fs";
import { prepareModel } from "../demo/classifier.js";
import { askDangerModel, judgeDanger } from "../demo/danger.js";
import { findPlace, prepareNames, removePlaces } from "../demo/places.js";
import { findTopic } from "../demo/topic.js";

const read = (file) => JSON.parse(readFileSync(file, "utf-8"));
const model = prepareModel(read(process.argv[2]));
const dangerModel = prepareModel(read(process.argv[3]));
const names = prepareNames(read(new URL("../demo/names.json", import.meta.url)));
const texts = read(0);
console.log(JSON.stringify(texts.map((text) => {
  const textWithoutPlaces = removePlaces(text, names);
  const place = findPlace(text, names);
  return {
    ...findTopic(model, textWithoutPlaces),
    place: place?.text ?? null,
    placeHasName: place?.hasName ?? false,
    danger: judgeDanger(dangerModel, text, textWithoutPlaces) ? "yes" : "no",
    dangerScore: askDangerModel(dangerModel, textWithoutPlaces).score,
  };
})));
