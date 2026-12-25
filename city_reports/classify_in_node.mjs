// Run the browser code of the demo outside the browser, to compare it with Python
// Start: node classify_in_node.mjs model.json, with a JSON list of texts as input
import { readFileSync } from "node:fs";
import { classify, prepareModel } from "../demo/classifier.js";
import { findDangerWord, findPlace } from "../demo/rules.js";

const model = prepareModel(JSON.parse(readFileSync(process.argv[2], "utf-8")));
const texts = JSON.parse(readFileSync(0, "utf-8"));
console.log(JSON.stringify(texts.map((text) => ({
  ...classify(model, text),
  place: findPlace(text),
  danger: findDangerWord(text) ? "yes" : "no",
}))));
