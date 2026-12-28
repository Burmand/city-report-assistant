# The browser demo

The demo is online at https://burmand.github.io/city-report-assistant/

The folder [`demo`](../demo) contains a German web page for people without a technical background. Someone writes a message, and a form with topic, place and danger fills itself in while they type. The words behind the answers are marked, and every field can be changed. A map shows where the reports come from. There is no language model, no n8n and no database.

**The demo is the simple version.** The full app uses the same code and models, so topic and place are equally good. But the app has a third answer for the danger, "not clear", and then a person has to look. On my 204 test reports, the demo missed 12 of 46 dangers and the app 2. For that, a person has to look at 36 of the 204 reports because of an unclear danger.

- **Nothing is sent or saved.** Everything runs in the browser of the visitor, so there is no server that could store a message. A browser rule (Content Security Policy) also blocks requests to other servers.
- **The topic** comes from a second TF-IDF model. It learned from 64,550 reports instead of 5,052, because more reports helped most in the tests on the tuning months. Names of places are removed first, so a street such as "Schlossallee" cannot change the topic. For messages with at most 15 words, [four small rules](#what-visitors-type-first) help the model.
- **The place** is copied from the text. JavaScript rules look for 6,186 names of streets, stops, parks and districts in Köln, for 9,388 names of towns and well known places in other German cities, and for patterns such as "Musterweg 5" or "Haltestelle X". If there is only a place without a name, such as "Mensa", the page shows it and adds "Straße oder Stadt hilft beim Finden." The full app leaves the field empty, so a person has to look.
- **The danger** comes from rules and a small model. The rules look for typical words, for example for holes, broken traffic lights or falling branches. Parts such as "keine Gefahr" are removed first. If no rule fits, a TF-IDF model decides. It finds dangers in other words, such as "Da tritt noch ein Kind rein".
- **It says when it is unsure.** If the best topic has a score below 0.5, the field stays empty and the page shows two guesses. Below 0.25 it shows no guesses. Then it asks for more details, or after a long message it asks the visitor to choose the topic. On the test reports, sure answers were right in 90 % of the cases, unsure ones only in 45 %.
- **It knows an 18th answer, "Kein passendes Thema"**, for messages about noise, parked cars or a lost cat. A linear model without this answer must always choose one of the 17 topics.

## Is it better than the first version?

"First version" means the TF-IDF model and the simple rules from [How I measured it](evaluation.md). All test reports are newer than the reports the demo learned from. The scores for the topic count the best guess for every report, also for the unsure ones where the page leaves the field empty.

| Topic | First version | Demo |
|---|---|---|
| All 17,260 test reports, accuracy | 0.80 | **0.84** |
| All 17,260 test reports, macro F1 | 0.73 | **0.78** |
| Only the 13,885 reports of the last test, macro F1 | 0.73 | **0.78** |
| 204 reports, 12 from each category, macro F1 | 0.72 | **0.75** |

| Place and danger in the 204 reports that I labelled | First version | Demo |
|---|---|---|
| Place: exactly the same as my label (of 111) | 21 | 37 |
| Place: partly the same | 41 | 38 |
| Place: wrong | 11 | 11 |
| Place: no answer | 38 | 25 |
| Place: given, but the text names none (of 93) | 7 | 10 |
| Danger: found (of 46) | 20 | 34 |
| Danger: "yes" answers that were right | 20 of 29 | 34 of 48 |

For comparison, the language model found 35 of the 46 dangers, but only 42 % of its "yes" answers were right.

I also tested place and danger with 400 random reports from the last test. **A language model labelled them**, with the same [rules](labelling_rules.md) as mine. The demo learned from labels of the same kind, so this test is easier than my own labels.

| Place and danger in 400 newer reports | First version | Demo |
|---|---|---|
| Place: exactly or partly the same (of 169) | 129 | 152 |
| Danger: found (of 76) | 51 | 73 |
| Danger: "yes" answers that were right | 51 of 66 | 73 of 110 |

The rules were written with training and tuning reports. The danger model learned from 5,316 training reports and 2,016 invented messages. **A language model wrote these danger labels**, with my [labelling rules](labelling_rules.md). Another 2,062 invented messages from the topic model count as harmless, with half the weight. Nobody checked each one. My own 204 labels were only used for the test.

I measured the 204 reports four times. After the first time, the rules alone found 27 of the 46 dangers. They missed too many dangers in new words, so I added the danger model. I trained it without these texts, but I had already seen the first result. So 34 may be a little too optimistic.

## How much did the last changes bring?

The demo that was online first had learned from 58,389 reports, and its danger model from 2,016. For the current one I added 6,161 reports to the topic model, 3,300 labels to the danger model and some rules for places and dangers. Then I compared both on the last test:

| | First online demo | Now |
|---|---|---|
| 13,885 new reports, accuracy | 0.835 | 0.840 |
| 13,885 new reports, macro F1 | 0.778 | 0.785 |
| 400 new reports, dangers found (of 76) | 68 | 73 |
| 400 new reports, false alarms | 30 | 37 |
| My 204 reports, macro F1 for the topic | 0.77 | 0.75 |

The topic became only a little better. The gain on the new reports is small but probably real: 199 answers became right and 131 became wrong. On my 204 reports, 2 became right and 6 became wrong, which can be chance.

The danger model got better in two steps. The first step brought only one more danger here. For the second step I tested both versions on 2,730 training reports that each model had not seen. The new one found 485 instead of 465 of the 539 dangers, with 176 instead of 173 false alarms. That is a little too optimistic, because I wrote some rules after reading a part of these reports. On the 714 reports that I had not read, it found 140 instead of 137 of 156 dangers, with 28 instead of 30 false alarms. I had already seen the results of the 400 reports before this step, but I did not use them to choose anything.

For the topic, the limit seems to be the data. I used a language model to read 55 mistakes of the topic model from the tuning months. In 29 of them, the text fits two topics or the city's own choice is doubtful. In 8, the text does not say what is wrong, for example "Steht schon seit mehreren Tagen dort". Only about 18 were clear mistakes of the model.

The weakest categories of the demo are "Straßenmarkierung" (F1 0.46), "Umlaufsperren" (F1 0.52) and "Kölner Grün" (F1 0.71).

## Messages of visitors

A visitor of a web page writes shorter than a citizen who reports a real problem: "Laterne kaputt" or "Hallo". So the model also learned from 3,401 invented messages, 2,000 with a topic and 1,401 without. Each one is used a second time with a neutral addition such as "Hallo, ... Danke!" or "Bei uns um die Ecke", so that polite words say nothing about the topic. They are in [`demo_messages`](../demo_messages). **A language model wrote them, not real visitors.** The same is true for the test messages. I have measured them more than once, and the first result (the rules alone found 37 of 62 dangers) was one reason to add the danger model. So the next table only shows that short messages work much better than before. Real visitors can write differently.

| 253 invented test messages | First version | Demo |
|---|---|---|
| Topic right (205 messages with a topic) | 79 % | **93 %** |
| Sure, but wrong | 3 % | 3 % |
| Place exactly right (150 messages with a place) | 40 % | **77 %** |
| Danger found (of 62) | 13 | **56** |
| Danger: "yes" answers that were right | 13 of 24 | 56 of 89 |
| "Kein passendes Thema" recognised (48 messages without a topic) | not possible | 85 % |

### What visitors type first

Someone who only tries the page writes things like "Vor der Mensa ist es dunkel" or "Heizung kaputt". Reports to the city look different. So I took 268 invented messages of this kind, compared the answers with what a person would expect, and looked for the reasons behind the mistakes:

| Why it went wrong | What I changed |
|---|---|
| "Mensa" or "Bahnhof" stayed empty, because my labelling rules only count places with a name | The page shows them and asks for a street or town |
| "Uni Bayreuth" was not found, because a town only counted after words such as "in" | A town behind a building, street or postcode belongs to it, also in small letters |
| "Abfluss in der Dusche" became "Gully verstopft", because nobody reports a shower to the city | Rule 1: rooms and things at home have no fitting topic |
| "Kanaldeckel klappert" became "Gully verstopft", because seven of my invented learning messages had the wrong topic. The city sorted 382 of 426 such reports into damaged streets | Rule 2: a drain cover belongs to the street, if nothing is blocked |
| "Die Laterne geht wieder" was still a problem | Rule 3: if the message ends like this, nothing is broken |
| "Öl auf der Straße" and "Reifen auf der A9" were no danger | Two new danger rules: oil on a road, objects on a motorway |
| "vor unserer Firma" or "bei uns" sounded like a message without a topic | Rule 4: if the model is unsure or finds no topic, it looks again without these words, and reads "loecher" as "löcher" |

After the changes were finished, I ran 120 new messages once, before and after. I did not change the code after that.

| 120 [new messages](../demo_messages/visitors.jsonl) | Before | Now |
|---|---|---|
| Topic, place and danger all right | 80 | **96** |
| Topic right | 108 | 109 |
| Sure of a wrong topic | 4 | 2 |
| Place right | 92 | **109** |
| Danger right | 116 | 116 |

**A language model wrote all these messages and the expected answers.** For the 120 new ones, it did not see the code. Real visitors can still surprise the page. Slang ("im arsch"), short names that only locals know ("am Alex") and problems in a garage often still go wrong. The results on real reports did not change: 0.84 for the topic on 17,260 reports, and 34 of 46 dangers.

## What did not help

I tested these ideas on the tuning months and left them out: single sentences as additional texts, longer or shorter parts of words, leaving out training reports with a probably wrong category, giving the invented messages much more weight, giving old reports less weight, the 41 detailed categories of the city, and a small neural network with one hidden layer.

A second model with whole words helped a little (accuracy 0.872 instead of 0.866). But whole words from real reports can be names, and the model files are public, so I did not use it. With only the words from my invented messages, the gain was even smaller (0.870) and not worth a second file.

I also tested a small pretrained language model for the full app (`multilingual-e5-small`, 118 MB). It turns each text into 384 numbers, and the classifier learned from these numbers too. The idea: it already knows that "Laterne" and "Straßenlampe" mean nearly the same.

| Not seen while learning | Now | Only the language model | Both together |
|---|---|---|---|
| Topic, 6,161 tuning reports: accuracy | 0.866 | 0.779 | 0.867 |
| Topic, 6,161 tuning reports: macro F1 | 0.775 | 0.660 | 0.772 |
| Dangers found in 2,730 training reports (of 539), with the same number of false alarms | 485 | 456 | 483 |

It did not help, so I left it out. For the topic, "only the language model" learned from 15,401 texts, the others from all 65,191. With the small set for both, the language model brought one point (0.855 instead of 0.845). With all texts, the parts of words already know enough. I did not train the language model itself on the reports. That could give another result, but it needs a better computer.

For the danger, these ideas did not help: the scores of the topic model as additional input, longer parts of words, and first learning from all reports which parts of words belong together.

## What is public

- **The model files contain no reports.** The topic model has 59,130 parts of words with at most 5 characters, each from at least eight texts, and one weight for each category. The danger model has 38,507 parts, each from at least three texts. Parts with digits are left out, because they could belong to phone or house numbers.
- **The map does not show exact places.** It has one dot for each of 7,823 reports from the first download. Each dot is moved to a random point in its square of 100 metres. Texts, addresses, dates and IDs are not in the public file. The district borders come from the city of Köln (licence Zero 2.0). The shape of the Rhine and the names of streets, stops, parks and towns come from OpenStreetMap (© OpenStreetMap contributors, ODbL).
- **The numbers on the page come from the result files.** A test checks that they are the same.

## Try it and build it again

To try it on your own computer, run this and open http://127.0.0.1:8020:

```powershell
python -m http.server 8020 --bind 127.0.0.1 --directory demo
```

These commands make the public files again. They need the [setup guide](setup.md), and from [How I measured it](evaluation.md#repeat-the-measurements) the first download, `prepare_dataset`, `select_reports` and `train_category_model`. Training and measuring use the real JavaScript code of the page. The danger labels, the 400 newer reports and my own test labels are not published, because the texts can contain personal data. The repository also has no script that makes the danger labels or chooses the 400 reports. So without your own labels, `danger_model` and `measure_demo final` do not run. The training needs about 3 minutes and the two additional downloads about 30 minutes.

```powershell
python -m city_reports.download_reports --more
python -m city_reports.download_reports --last
python -m city_reports.prepare_dataset
python -m city_reports.download_reports --positions
python -m city_reports.demo_map
python -m city_reports.demo_names
python -m city_reports.danger_model
python -m city_reports.demo_model --for-tuning
python -m city_reports.measure_demo tune
python -m city_reports.demo_model
python -m city_reports.measure_demo final
python -m city_reports.measure_visitors
python -m city_reports.demo_facts
```
