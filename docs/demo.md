# The browser demo

The demo is online at https://burmand.github.io/city-report-assistant/

The folder [`demo`](../demo) contains a German web page for people without a technical background. Someone writes a message, and a form with topic, place and danger fills itself in while they type. The words behind the answers are marked, and every field can be changed. A map shows where the reports come from. There is no language model, no n8n and no database.

- **Nothing is sent or saved.** Everything runs in the browser of the visitor, so there is no server that could store a message. A browser rule (Content Security Policy) also blocks requests to other servers.
- **The topic** comes from a second TF-IDF model. It learned from 58,389 reports instead of 5,052, because more reports helped most in the tests on the tuning months. Names of places are removed first, so a street such as "Schlossallee" cannot change the topic.
- **The place** is copied from the text. JavaScript rules look for 6,186 names of streets, stops, parks and districts in Köln, for 9,388 names of towns and well known places in other German cities, and for patterns such as "Musterweg 5" or "Haltestelle X".
- **The danger** comes from rules and a small model. The rules look for typical words, for example for holes, broken traffic lights or falling branches. Parts such as "keine Gefahr" are removed first. If no rule fits, a TF-IDF model decides. It finds dangers in other words, such as "Da tritt noch ein Kind rein".
- **It says when it is unsure.** If the best topic has a score below 0.5, the field stays empty and the page shows two guesses. Below 0.25 it shows no guesses. Then it asks for more details, or after a long message it asks the visitor to choose the topic. On the test reports, sure answers were right in 89 % of the cases, unsure ones only in 48 %.
- **It knows an 18th answer, "Kein passendes Thema"**, for messages about noise, parked cars or a lost cat. A linear model without this answer must always choose one of the 17 topics.

## Is it better than the first version?

"First version" means the TF-IDF model and the simple rules from [How I measured it](evaluation.md). "New reports" are from October to December 2026. Nothing was trained or chosen with them. The scores for the topic count the best guess for every report, also for the unsure ones where the page leaves the field empty.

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

The new rules were written with training reports. The danger model learned from 2,016 training reports and 1,984 invented messages. **A language model wrote these danger labels**, with my [labelling rules](labelling_rules.md). My own 204 labels were only used for the test.

I measured the danger twice. After the first time, the rules alone found 27 of the 46 dangers in the reports and 37 of 62 in the messages of visitors below. They missed too many dangers in new words, so I added the danger model. I trained it without these texts and measured again. But I had already seen the first result, so the second one may be a little too optimistic. Topic and place did not change.

The weakest categories of the demo are "Umlaufsperren" (F1 0.39), "Straßenmarkierung" (F1 0.52), "Spiel- und Bolzplätze" (F1 0.70).

## Messages of visitors

A visitor of a web page writes shorter than a citizen who reports a real problem: "Laterne kaputt" or "Hallo". So the model also learned from 3,401 invented messages, 2,000 with a topic and 1,401 without. Each one is used a second time with a neutral addition such as "Hallo, ... Danke!" or "Bei uns um die Ecke", so that polite words say nothing about the topic. They are in [`demo_messages`](../demo_messages). **A language model wrote them, not real visitors.** The same is true for the test messages, which were closed until the end. So the next table only shows that short messages work much better than before. Real visitors can write differently.

| 253 invented test messages | First version | Demo |
|---|---|---|
| Topic right (205 messages with a topic) | 78 % | **92 %** |
| Sure, but wrong | 3 % | 3 % |
| Place exactly right (150 messages with a place) | 40 % | **75 %** |
| Danger found (of 62) | 13 | **53** |
| Danger: "yes" answers that were right | 13 of 24 | 53 of 76 |
| "Kein passendes Thema" recognised (48 messages without a topic) | not possible | 85 % |

## What did not help

I tested these ideas on the tuning months and left them out: single sentences as additional texts, longer or shorter parts of words, whole words in addition to parts of words, leaving out training reports with a probably wrong category, and giving the invented messages much more weight. A larger neural network in the browser would need a download of more than 25 MB, so I did not try it.

## What is public

- **The model files contain no reports.** The topic model has 40,000 parts of words with at most 5 characters, each from at least eight texts, and one weight for each category. The danger model has 28,169 parts, each from at least three texts. Parts with digits are left out, because they could belong to phone or house numbers.
- **The map does not show exact places.** It has one dot for each of 7,823 reports from the first download. Each dot is moved to a random point in its square of 100 metres. Texts, addresses, dates and IDs are not in the public file. The district borders come from the city of Köln (licence Zero 2.0). The shape of the Rhine and the names of streets, stops, parks and towns come from OpenStreetMap (© OpenStreetMap contributors, ODbL).
- **The numbers on the page come from the result files.** A test checks that they are the same.

## Try it and build it again

To try it on your own computer, run this and open http://127.0.0.1:8020:

```powershell
python -m http.server 8020 --bind 127.0.0.1 --directory demo
```

These commands make the public files again. They need the steps of the [setup guide](setup.md) and Node.js, because training and measuring use the real JavaScript code of the page. The danger labels and my own test labels are not published, because the texts can contain personal data. So without your own labels, `danger_model` and `measure_demo final` do not run. The training needs about 2 minutes and the additional download about 20 minutes.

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
