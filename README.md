# City report assistant

A citizen writes to the city what is broken. This project turns the German message into a filled form with a category, a place and a danger level. A person checks the form before it is saved.

The main question: **how well does a small local language model sort real German reports, compared with simple methods?**

## Result

A simple classifier is better and much faster at choosing the category. For place and danger, the language model finds more than simple rules, but it also makes many more false claims. A person must check both fields.

Category, measured on 204 real reports, 12 from each of 17 categories:

| Method | Accuracy | Macro F1 | Time per report |
|---|---|---|---|
| Always the most frequent category | 0.06 | 0.01 | none |
| TF-IDF with logistic regression | **0.73** | **0.72** | under 0.001 s |
| qwen2.5:3b in Ollama, closed category list | 0.58 | 0.57 | 5.6 s (median) |

On all 1,589 test reports, with the natural mix of categories, TF-IDF reaches an accuracy of 0.82 and a macro F1 of 0.71. The language model was not measured there, because it is too slow on the laptop.

The [browser demo](#demo-in-the-browser) uses an improved version of this simple method. On 3,375 test reports it reaches an accuracy of 0.83 and a macro F1 of 0.78.

Macro F1 is the average of the scores of all categories, so a rare category counts as much as a common one. This matters because "Wilder Müll" alone is 28 % of the test reports.

TF-IDF learned from 5,052 reports. The language model only got instructions and six invented examples. So this compares two practical solutions, not two models under the same conditions. Giving the language model similar training reports did not help (see below).

### Place and danger

I labelled both fields by hand for the same 204 reports ([rules](docs/labelling_rules.md)). The simple rules are a pattern for street names and a list of danger words such as "Loch" or "Unfall".

| Place | Language model | Simple rules |
|---|---|---|
| **The text names a place (111 reports)** | | |
| exactly the same as my label | 34 | 21 |
| partly the same, for example without the postcode | 41 | 41 |
| wrong place | 8 | 11 |
| no answer | 28 | 38 |
| **The text names no place (93 reports)** | | |
| correctly left empty | 63 | 86 |
| something else given as a place | 30 | 7 |

| Danger | Language model | Simple rules |
|---|---|---|
| Dangerous reports that were found (recall) | **35 of 46 (76 %)** | 20 of 46 (43 %) |
| "Yes" answers that were right (precision) | 35 of 83 (42 %) | **20 of 29 (69 %)** |
| Accuracy over yes, no and not clear | 0.61 | 0.77 |

A method that always says "no" would reach an accuracy of 0.71 for danger and find nothing. So accuracy alone says little here.

The app uses the language model for these fields because a missed danger is worse than a false alarm, and a person checks the form anyway. The danger field is not reliable enough to decide anything alone.

<details>
<summary>F1 for each category</summary>

| Category | TF-IDF | Language model |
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
| Straßenbaustellen | 0.54 | 0.46 |
| Umlaufsperren | 0.35 | 0.56 |
| Straßenmarkierung | 0.25 | 0.70 |

Each category has only 12 reports here, so single values are uncertain.
</details>

## Typical mistakes

The examples are invented, but each one shows a pattern from the test reports.

1. **It sees rubbish everywhere.** "Neben dem Altkleidercontainer liegt Müll" becomes "Wilder Müll" and not the container category. The city itself is not consistent here and uses both categories.
2. **It mixes up similar categories.** An old car becomes "Schrottfahrräder" (old bikes), and a broken traffic light becomes "Ampelschaltung" (signal timing).
3. **It says "danger" too often.** Blocked drains, old cars and dirty containers are annoying, but nobody gets hurt soon.
4. **It copies places without a name.** For "Auf dem Spielplatz liegt Müll" it answers "Spielplatz". That does not help to find the right playground.
5. **It changes the place a little.** "Musterstraße 5 50999 Köln" becomes "Musterstraße 5, Köln". Sometimes it writes "nicht spezifiziert" (not specified) and not an empty field. A check removes every place that is not in the text word for word. This stops invented places, but it also caused 22 of the 28 missing places.

TF-IDF has a different weak point: rare categories. It reaches only 0.25 for road markings and 0.35 for barriers. The language model is better in both.

## What the app does with this

- TF-IDF suggests the category. The language model fills in place and danger.
- If both methods choose the same category, TF-IDF is right in 84 % of the test reports. If not, only in 57 %. So the form says "category not sure" when they disagree.
- If the language model is not running, the form still works and the person fills in the empty fields.
- On the page, nothing is saved before a person confirms it.

### n8n workflow

The workflow in [`n8n/city_report_workflow.json`](n8n/city_report_workflow.json) connects a form with the API. It contains no logic of its own except one decision:

1. Someone pastes a message into the n8n form.
2. n8n asks the API to fill in the form.
3. If the API found something to check, a person sees the filled form, corrects it and confirms it. If not, the report is saved directly.

![The checking step in n8n](docs/n8n_check.jpg)

**Saving directly is not reliable enough for real use yet.** On the test reports, 46 of 204 had nothing to check. The category was right for 35 of these 46, the place was wrong or missing for 10, and one report was dangerous. So the database marks every report that no person has checked. For real use, a person should see every report.

## Demo in the browser

The folder [`demo`](demo) contains a German web page for people without a technical background. Someone writes a message, and a form with topic, place and danger fills itself in while they type. The words behind the answers are marked, and every field can be changed. A map shows where the reports come from. There is no language model, no n8n and no database.

- **Nothing is sent or saved.** Everything runs in the browser of the visitor, so there is no server that could store a message. A browser rule (Content Security Policy) also blocks requests to other servers.
- **The topic** comes from a second TF-IDF model. It learned from 58,389 reports instead of 5,052, because more reports helped most in the tests on the tuning months. Names of places are removed first, so a street such as "Schlossallee" cannot change the topic.
- **The place** is copied from the text. JavaScript rules look for 6,186 names of streets, stops, parks and districts in Köln, for 9,388 names of towns and well known places in other German cities, and for patterns such as "Musterweg 5" or "Haltestelle X".
- **The danger** comes from rules and a small model. The rules look for typical words, for example for holes, broken traffic lights or falling branches. Parts such as "keine Gefahr" are removed first. If no rule fits, a TF-IDF model decides. It finds dangers in other words, such as "Da tritt noch ein Kind rein".
- **It says when it is unsure.** If the best topic has a score below 0.5, the field stays empty and the page shows two guesses. On the test reports, sure answers were right in 89 % of the cases, unsure ones only in 48 %.
- **It knows an 18th answer, "Kein passendes Thema"**, for messages about noise, parked cars or a lost cat. A linear model without this answer must always choose one of the 17 topics.

### Is it better than the first version?

"First version" means the TF-IDF model from the comparison above and the first simple rules. "New reports" are from October to December 2026. Nothing was trained or chosen with them.

| Topic | First version | Demo |
|---|---|---|
| All 3,375 test reports, accuracy | 0.80 | **0.83** |
| All 3,375 test reports, macro F1 | 0.73 | **0.78** |
| Only the 1,786 new reports, macro F1 | 0.74 | **0.77** |
| 204 reports, 12 from each category, macro F1 | 0.72 | **0.77** |

| Place and danger in the 204 labelled reports | First version | Demo |
|---|---|---|
| Place: exactly the same as my label (of 111) | 21 | 36 |
| Place: partly the same | 41 | 38 |
| Place: wrong | 11 | 12 |
| Place: no answer | 38 | 25 |
| Place: given, but the text names none (of 93) | 7 | 9 |
| Danger: found (of 46) | 20 | 32 |
| Danger: "yes" answers that were right | 20 of 29 | 32 of 45 |

For comparison, the language model found 35 of the 46 dangers, but only 42 % of its "yes" answers were right.

The new rules were written with training reports. The danger model learned from 2,016 training reports and 1,984 invented messages. **A language model wrote these danger labels**, with my [labelling rules](docs/labelling_rules.md). My own 204 labels were only used for the test.

I measured the danger twice. After the first time, the rules alone found 27 of the 46 dangers in the reports and 37 of 62 in the messages of visitors below. They missed too many dangers in new words, so I added the danger model. I trained it without these texts and measured again. Topic and place did not change.

The weakest categories of the demo are "Umlaufsperren" (F1 0.39), "Straßenmarkierung" (F1 0.52), "Spiel- und Bolzplätze" (F1 0.70).

### Messages of visitors

A visitor of a web page writes shorter than a citizen who reports a real problem: "Laterne kaputt" or "Hallo". So the model also learned from 3,401 invented messages, 2,000 with a topic and 1,401 without. Each one is used a second time with a neutral addition such as "Hallo, ... Danke!" or "Bei uns um die Ecke", so that polite words say nothing about the topic. They are in [`demo_messages`](demo_messages). **A language model wrote them, not real visitors.** The same is true for the test messages, which were closed until the end. So the next table only shows that short messages work much better than before. Real visitors can write differently.

| 253 invented test messages | First version | Demo |
|---|---|---|
| Topic right (205 messages with a topic) | 78 % | **92 %** |
| Sure, but wrong | 3 % | 3 % |
| Place exactly right (150 messages with a place) | 40 % | **75 %** |
| Danger found (of 62) | 13 | **53** |
| Danger: "yes" answers that were right | 13 of 24 | 53 of 76 |
| "Kein passendes Thema" recognised (48 messages without a topic) | not possible | 85 % |

### What did not help

I tested these ideas on the tuning months and left them out: single sentences as additional texts, longer or shorter parts of words, whole words in addition to parts of words, leaving out training reports with a probably wrong category, and giving the invented messages much more weight. A larger neural network in the browser would need a download of more than 25 MB, so I did not try it.

### What is public

- **The model files contain no reports.** The topic model has 40,000 parts of words with at most 5 characters, each from at least eight texts, and one weight for each category. The danger model has 28,169 parts, each from at least three texts. Parts with digits are left out, because they could belong to phone or house numbers.
- **The map does not show exact places.** It has one dot for each of 7,823 reports from the first download. Each dot is moved to a random point in its square of 100 metres. Texts, addresses, dates and IDs are not in the public file. The district borders come from the city of Köln (licence Zero 2.0). The shape of the Rhine and the names of streets, stops, parks and towns come from OpenStreetMap (© OpenStreetMap contributors, ODbL).
- **The numbers on the page come from the result files.** A test checks that they are the same.

Try it on your own computer, then open http://127.0.0.1:8020:

```powershell
python -m http.server 8020 --bind 127.0.0.1 --directory demo
```

These commands make the public files again. Node.js is needed, because training and measuring use the real JavaScript code of the page. The danger labels for the training reports are not published, because the texts can contain personal data. The training needs about 2 minutes and the additional download about 20 minutes.

```powershell
python -m city_reports.download_reports --more
python -m city_reports.prepare_dataset
python -m city_reports.download_reports --positions
python -m city_reports.demo_map
python -m city_reports.demo_names
python -m city_reports.demo_model
python -m city_reports.danger_model
python -m city_reports.measure_demo tune
python -m city_reports.measure_demo final
python -m city_reports.demo_facts
```

## How the comparison stays fair

- **Split by time.** The methods learn from 2024 and 2025. Settings and prompts were chosen on January to March 2026. The test reports are from April to September 2026.
- **The test reports were used once per method**, after the settings and the prompt were fixed. The script refuses to run other prompts on them.
- **The simple rules for place and danger came last**, after I had seen the mistakes of the language model on the test reports. Their word lists come only from the training reports, and I tried them on the practice reports first. Later I fixed mistakes that I found with invented texts in the demo and measured again: "ungefähr" and "keine Gefahr" counted as danger, "Hauptstraße 5" and house numbers after another street name were missed, "Kalker Hauptstraße" was cut to "Hauptstraße", open cables and fallen trees did not count. The results changed only a little, for example 21 instead of 19 places were exactly right, and 20 of 29 instead of 20 of 30 "yes" answers.
- **The demo was measured when it was finished**, only the danger a second time (see above). Its model and rules were chosen with reports up to March 2026 and with invented messages. The 1,589 test reports were already known from the first comparison, so 1,786 reports from October to December 2026 were added, which nothing had used before.
- **Copies do not explain the result.** Only 4 of the 1,589 test texts are nearly the same as a training text. Without them, the macro F1 of TF-IDF stays at 0.71.
- **Five versions of the language model were compared** on 85 tuning reports, 5 from each category. Only the best one was measured on the test reports.

| Version on the tuning reports | Accuracy | Macro F1 |
|---|---|---|
| Category names only | 0.51 | 0.48 |
| With rules | 0.54 | 0.52 |
| **With rules and six invented examples** | **0.57** | **0.54** |
| The same with more rules | 0.52 | 0.49 |
| The same with five similar training reports in each question | 0.55 | 0.52 |
| For comparison: TF-IDF | 0.67 | 0.65 |

With 85 reports, small differences can be chance. TF-IDF has a small advantage in this table, because its settings were chosen on reports from the same months.

## Limits

- One person labelled place and danger, and nobody checked the labels a second time.
- The city's categories are not always consistent. No method can get all of them right.
- 204 reports are a small test set, and they are balanced. In real life some categories are much more common.
- The test reports have at least five words. Photos were not used.
- The demo learned the topics only from reports of one city. In other cities it knows towns and well known places, and streets by their ending, such as "-straße" or "-weg".
- The demo still misses about one in three dangers in real reports. It must not be used as a safety check.
- The rules for personal data find common patterns, but not every name.
- The app saves the original message, with names and phone numbers if someone writes them, because the city may need them. Only the two methods get the cleaned text.
- Only one language model was tested, on a laptop without a graphics card.
- The full app has no login. It is made for one computer, not for the internet. Only the demo is made for the internet.

## Data

Source: city of Köln, "Sag's uns", through the [open data interface](https://sags-uns.stadt-koeln.de/georeport/v2/requests.json).

9,802 reports from January 2024 to September 2026 were downloaded, and 7,829 were usable. For the demo, the other days of 2024, 2025 and the first quarter of 2026 and every third day from October to 20 December 2026 were added. That makes 78,374 reports in total, and the demo learned from 58,389 of them. On nine days the city's server only answered with an error, so these days are missing. Names, phone numbers, email addresses, bank numbers and number plates are removed with rules before the texts are used. The reports are not in this repository, because some can still contain personal data.

## Start the app

You need Docker, Python 3.14 or newer and about 3 GB of free memory for the language model.

```powershell
Copy-Item .env.example .env
```

Open `.env` and set your own local password in **both** lines, with letters and digits only. Also choose a data folder outside the repository. Then:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
docker compose up -d db ollama
docker compose exec ollama ollama pull qwen2.5:3b
python -m alembic upgrade head
```

Prepare the category model. The download is slow on purpose, so that it does not load the city's server.

```powershell
python -m city_reports.download_reports
python -m city_reports.prepare_dataset
python -m city_reports.train_category_model
python -m uvicorn main:app
```

Open http://127.0.0.1:8000. The API description is at http://127.0.0.1:8000/docs.

The n8n workflow is optional. Import it while n8n is stopped, and keep the app running on port 8000:

```powershell
docker compose --profile n8n run --rm n8n import:workflow --input=/workflow/city_report_workflow.json
docker compose --profile n8n run --rm n8n publish:workflow --id=cityreports0001
docker compose --profile n8n up -d n8n
```

The form is at http://127.0.0.1:5678/form/city-report.

## Repeat the measurements

Category, first with the tuning reports and then with the test reports:

```powershell
python -m city_reports.select_reports
python -m city_reports.tfidf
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

All scores are in [`results`](results). The tests run with `python -m pytest` and need PostgreSQL.
