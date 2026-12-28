# How I measured it

The short version is in the [README](../README.md). This page compares a language model with simpler methods and shows what the app does with the result. How the current models work is in [The browser demo](demo.md), because the app uses the same ones.

A simple classifier is better and much faster at choosing the category. For place and danger, my first simple rules found less than the language model. The current rules and the small danger model find almost as much, with far fewer false claims. A person must still check the form.

## Category

Measured on 204 real reports, 12 from each of 17 categories:

| Method | Accuracy | Macro F1 | Time per report |
|---|---|---|---|
| Always the most frequent category | 0.06 | 0.01 | none |
| First version: TF-IDF with logistic regression | 0.73 | 0.72 | under 0.001 s |
| Current version of the same method | **0.75** | **0.75** | about 0.5 s for a whole form in the app |
| qwen2.5:3b in Ollama, closed category list | 0.58 | 0.57 | 5.6 s (median) |

On all 1,589 test reports, with the natural mix of categories, the first version of TF-IDF reaches an accuracy of 0.81 and a macro F1 of 0.71. The language model was not measured there, because it is too slow on the laptop.

The [current version](demo.md) learned from many more reports. On 17,260 test reports it reaches an accuracy of 0.84 and a macro F1 of 0.78. The first version reaches 0.80 and 0.73 there.

Macro F1 is the average of the scores of all categories, so a rare category counts as much as a common one. This matters because "Wilder Müll" alone is 28 % of the test reports.

The first version learned from 5,052 reports and the current one from 64,550. The language model only got instructions and six invented examples. So this compares two practical solutions, not two models under the same conditions. Giving the language model similar training reports did not help (see below).

## Place and danger

I labelled both fields by hand for the same 204 reports ([rules](labelling_rules.md)). The first rules are a pattern for street names and a list of danger words such as "Loch" or "Unfall". The current version has many more rules and a [small danger model](demo.md).

| Place | Language model | First rules | Current version |
|---|---|---|---|
| **The text names a place (111 reports)** | | | |
| exactly the same as my label | 34 | 21 | 37 |
| partly the same, for example without the postcode | 41 | 41 | 38 |
| wrong place | 8 | 11 | 11 |
| no answer | 28 | 38 | 25 |
| **The text names no place (93 reports)** | | | |
| correctly left empty | 63 | 86 | 83 |
| something else given as a place | 30 | 7 | 10 |

A place without a name, such as "Mensa", does not count here, as in my labelling rules. The language model got the same rule, but it did not always follow it. The browser demo shows such places too, with a note that a street or town would help. That happens in 5 of the 204 reports.

| Danger | Language model | First rules | Current version |
|---|---|---|---|
| Dangerous reports with the answer "yes" (of 46) | **35** | 20 | 34 |
| Dangerous reports with the answer "not clear" | 9 | not possible | 10 |
| Dangerous reports with the answer "no" | 2 | 26 | 2 |
| "Yes" answers that were right | 35 of 83 (42 %) | 20 of 29 (69 %) | 34 of 48 (71 %) |
| Accuracy over yes, no and not clear | 0.61 | 0.77 | 0.73 |

A method that always says "no" would reach an accuracy of 0.71 for danger and find nothing. So accuracy alone says little here.

"Not clear" means that a person has to look. It counts as wrong in the accuracy if my label is "yes" or "no". The current version gives this answer for 36 of the 204 reports, and only in the app. The browser demo says just "yes" or "no".

<details>
<summary>F1 for each category</summary>

| Category | TF-IDF (first version) | Language model |
|---|---|---|
| Gully verstopft | 0.96 | 0.96 |
| Straßenbeleuchtung | 0.96 | 0.85 |
| Schrottfahrräder | 0.92 | 0.65 |
| Schrott-Kfz | 0.88 | 0.60 |
| Altkleider- und Glascontainer | 0.86 | 0.56 |
| Ampel defekt | 0.83 | 0.53 |
| Ampelschaltung | 0.82 | 0.77 |
| Kölner Grün | 0.78 | 0.32 |
| Graffiti | 0.76 | 0.53 |
| Defekte Verkehrszeichen | 0.74 | 0.58 |
| Wilder Müll | 0.69 | 0.55 |
| Spiel- und Bolzplätze | 0.67 | 0.29 |
| Sonstiges | 0.67 | 0.26 |
| Defekte Oberfläche | 0.62 | 0.53 |
| Straßenbaustellen | 0.54 | 0.45 |
| Umlaufsperren | 0.35 | 0.56 |
| Straßenmarkierung | 0.25 | 0.70 |

Each category has only 12 reports here, so single values are uncertain.
</details>

## Typical mistakes of the language model

The examples are invented, but each one shows a pattern from the test reports.

1. **It sees rubbish everywhere.** "Neben dem Altkleidercontainer liegt Müll" becomes "Wilder Müll" and not the container category. The city itself is not consistent here and uses both categories.
2. **It mixes up similar categories.** An old car becomes "Schrottfahrräder" (old bikes), and a broken traffic light becomes "Ampelschaltung" (signal timing).
3. **It says "danger" too often.** Blocked drains, old cars and dirty containers are annoying, but nobody gets hurt soon.
4. **It copies places without a name.** For "Auf dem Spielplatz liegt Müll" it answers "Spielplatz". That does not help to find the right playground.
5. **It changes the place a little.** "Musterstraße 5 50999 Köln" becomes "Musterstraße 5, Köln". Sometimes it writes "nicht spezifiziert" (not specified) and not an empty field. A check removes every place that is not in the text word for word. This stops invented places, but it also caused 22 of the 28 missing places.

TF-IDF has a different weak point: rare categories. The first version reaches only 0.25 for road markings and 0.35 for barriers. The language model is better in both.

## What the app does with this

- The first app took the category from TF-IDF, and place and danger from the language model. Now all three come from the [models and rules of the demo](demo.md). On the 85 tuning reports, they found 12 of 14 dangers with 6 false alarms, already before the last changes. The language model found 11 with 19 false alarms, and both together were not better. (A language model wrote the labels for this check.)
- The form says "category not sure" if the score is below 0.8. From this score on, the category was right in 96 % of the tuning reports.
- It says "danger not clear" if the danger model gives a score from 0.15 to 0.45. I chose both limits in a test with 2,730 training reports.
- It also says when no place was found, or when no category seems to fit.
- The app needs no language model any more. That saves about 3 GB of memory, and an answer takes about half a second instead of 5.6 seconds. It only needs Node.js, because the app runs the same JavaScript code as the web page.
- On the page, nothing is saved before a person confirms it. The n8n workflow can save a report without this check ([why this is not ready for real use](setup.md#n8n-workflow-optional)).

## How the comparison stays fair

- **Split by time.** In the first comparison, the methods learned from 2024 and 2025. Settings and prompts were chosen on January to March 2026, and the test reports are from April to September 2026. The current version also learned from January to March 2026, and its test goes to 20 December 2026.
- **The language model was measured once on the test reports**, after the prompt was fixed. The script refuses to run other prompts on them. The simple methods were measured more than once, as the next points explain.
- **The first rules for place and danger came after that**, after I had seen the mistakes of the language model on the test reports. Their word lists come only from the training reports, and I tried them on the practice reports first. Later I fixed mistakes that I found with invented texts in the demo and measured again: "ungefähr" and "keine Gefahr" counted as danger, "Hauptstraße 5" and house numbers after another street name were missed, "Kalker Hauptstraße" was cut to "Hauptstraße", open cables and fallen trees did not count. The results changed only a little, for example 21 instead of 19 places were exactly right, and 20 of 29 instead of 20 of 30 "yes" answers.
- **The current version was measured when it was finished.** Its models and rules were chosen with reports up to March 2026 and with invented messages. For the last measurement, I added 13,885 reports from April to December 2026 that nothing had used before. Later I improved only the danger part, again with training reports, and measured it once more on the same test reports. The 204 labelled reports were already known, so I trust the new ones more ([details](demo.md#is-it-better-than-the-first-version)).
- **Copies do not explain the result.** Only 4 of the 1,589 test texts are nearly the same as a training text. Without them, the macro F1 of TF-IDF stays at 0.71. I checked this only for the first version.
- **Five versions of the language model were compared** on 85 tuning reports, 5 from each category. Only the best one was measured on the test reports.

| Version on the tuning reports | Accuracy | Macro F1 |
|---|---|---|
| Category names only | 0.51 | 0.48 |
| With rules | 0.54 | 0.52 |
| **With rules and six invented examples** | **0.56** | **0.54** |
| The same with more rules | 0.52 | 0.49 |
| The same with five similar training reports in each question | 0.55 | 0.52 |
| For comparison: TF-IDF | 0.67 | 0.65 |

With 85 reports, small differences can be chance. TF-IDF has a small advantage in this table, because its settings were chosen on reports from the same months.

## Limits

- One person labelled place and danger, and nobody checked the labels a second time.
- The city's categories are not always consistent. No method can get all of them right.
- 204 reports are a small test set, and they are balanced. In real life some categories are much more common.
- The test reports have at least five words. Photos were not used.
- The current version learned the topics only from reports of one city. In other cities it knows towns and well known places, and streets by their ending, such as "-straße" or "-weg".
- The demo still misses about one in four dangers in my labelled reports, and the app 2 of 46. Neither may be used as a safety check.
- The rules for personal data find common patterns, but not every name.
- The app saves the original message, with names and phone numbers if someone writes them, because the city may need them. The models and rules only get the cleaned text.
- Only one small language model was tested, on a laptop without a graphics card. A larger one could be better.
- The full app has no login. It is made for one computer, not for the internet. Only the demo is made for the internet.

## Data

Source: city of Köln, "Sag's uns", through the [open data interface](https://sags-uns.stadt-koeln.de/georeport/v2/requests.json).

9,802 reports from January 2024 to September 2026 were downloaded, and 7,829 were usable. For the current version, all other days until 20 December 2026 were added. That makes 96,201 reports in total. It learned from 64,550 of them (January 2024 to March 2026) and was tested with 17,260. On nine days the city's server only answered with an error, so these days are missing. Names, phone numbers, email addresses, bank numbers and number plates are removed with rules before the texts are used. The reports are not in this repository, because some can still contain personal data.

## Repeat the measurements

You need the steps of the [setup guide](setup.md) and about 3 GB of free memory for the language model. The web app itself does not have to run.

Load the reports first. The download is slow on purpose, so that it does not load the city's server. If some days fail, start it again and it loads only these. If they fail again, continue without them.

```powershell
python -m city_reports.download_reports
python -m city_reports.prepare_dataset
docker compose --profile llm up -d ollama
docker compose --profile llm exec ollama ollama pull qwen2.5:3b
```

Category, first with the tuning reports and then with the test reports:

```powershell
python -m city_reports.select_reports
python -m city_reports.tfidf
python -m city_reports.train_category_model
python -m city_reports.measure_simple_methods
python -m city_reports.run_llm tune examples
python -m city_reports.score_llm tune examples
python -m city_reports.compare_methods tune
```

The labels for place and danger are not published, because they contain parts of the reports. You need your own labels for the next steps. The labelling page opens at http://127.0.0.1:8010.

```powershell
python -m city_reports.label_app
python -m city_reports.run_llm test examples
python -m city_reports.score_llm test examples
python -m city_reports.simple_rules test
python -m city_reports.compare_methods test
```

All scores are in [`results`](../results). The tests run with `python -m pytest` and need PostgreSQL.
