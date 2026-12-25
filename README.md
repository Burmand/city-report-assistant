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

The folder [`demo`](demo) contains a German web page for people without a technical background. Someone writes a message, and a form with topic, place and danger fills itself in while they type. The words behind the answers are marked, and every field can be changed. A map shows where the reports come from. The topic comes from TF-IDF. Place and danger come from the simple rules, not from the language model. On the 204 test reports these rules found fewer dangers (20 of 46, the language model 35 of 46), but raised fewer false alarms (7 instead of 43). There is no n8n and no database.

- **Nothing is sent or saved.** The model runs in the browser of the visitor, so there is no server that could store a message. A browser rule (Content Security Policy) also blocks requests to other servers.
- **The public model file contains no reports.** It has 47,110 parts of words with at most 5 characters, each from at least two reports, and one weight for each category. Parts with digits are left out, because they could belong to phone or house numbers.
- **The map does not show exact places.** It has one dot for each of 7,823 reports. Each dot is moved to a random point in its square of 100 metres. Texts, addresses, dates and IDs are not in the public file. The district borders come from the city of Köln (licence Zero 2.0), the shape of the Rhine from OpenStreetMap (© OpenStreetMap contributors, ODbL).
- **The numbers on the page come from the result files.** A test checks that they are the same.
- **The smaller model is almost the same.** On the 1,188 tuning reports it gives the same answer as the full model in 99 % of the cases (macro F1 0.68 for both). The place and danger rules are written again in JavaScript and gave the same answer as Python in all 1,188 reports.
- **It says when it is unsure.** If the best category has a score of at least 0.5, it was right in 93 % of the tuning reports. Below that, only in 47 %. Then the topic stays empty and a person must choose it. With only two to four words, it was right in 92 % of 135 sure answers.

Try it on your own computer, then open http://127.0.0.1:8020:

```powershell
python -m http.server 8020 --bind 127.0.0.1 --directory demo
```

These commands make the public files again. The second one needs Node.js, because it runs the real JavaScript code of the page to compare both models:

```powershell
python -m city_reports.download_reports --positions
python -m city_reports.demo_model
python -m city_reports.demo_facts
python -m city_reports.demo_map
```

## How the comparison stays fair

- **Split by time.** The methods learn from 2024 and 2025. Settings and prompts were chosen on January to March 2026. The test reports are from April to September 2026.
- **The test reports were used once per method**, after the settings and the prompt were fixed. The script refuses to run other prompts on them.
- **The simple rules for place and danger came last**, after I had seen the mistakes of the language model on the test reports. Their word lists come only from the training reports, and I tried them on the practice reports first. Later I fixed mistakes that I found with invented texts in the demo and measured again: "ungefähr" and "keine Gefahr" counted as danger, "Hauptstraße 5" and house numbers after another street name were missed, "Kalker Hauptstraße" was cut to "Hauptstraße", open cables and fallen trees did not count. The results changed only a little, for example 21 instead of 19 places were exactly right, and 20 of 29 instead of 20 of 30 "yes" answers.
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
- Only reports with at least five words were used. Photos were not used.
- The rules for personal data find common patterns, but not every name.
- The app saves the original message, with names and phone numbers if someone writes them, because the city may need them. Only the two methods get the cleaned text.
- Only one language model was tested, on a laptop without a graphics card.
- The full app has no login. It is made for one computer, not for the internet. Only the demo is made for the internet.

## Data

Source: city of Köln, "Sag's uns", through the [open data interface](https://sags-uns.stadt-koeln.de/georeport/v2/requests.json).

9,802 reports from January 2024 to September 2026 were downloaded, and 7,829 were usable. Names, phone numbers, email addresses, bank numbers and number plates are removed with rules before the texts are used. The reports are not in this repository, because some can still contain personal data.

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
