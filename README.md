# City report assistant

Someone writes to the city: "Auf dem Radweg ist ein tiefes Loch." This project reads the message and fills in a form with topic, place and danger.

**[Try the demo online](https://burmand.github.io/city-report-assistant/)** (in German)

<a href="https://burmand.github.io/city-report-assistant/"><img src="docs/demo.jpg" width="640" alt="A German message on the left and the filled form on the right"></a>

*The [browser demo](docs/demo.md) uses rules and two small trained models. Your text never leaves the browser.*

## How it works

The full app is a web page with a FastAPI service behind it. A classifier picks the topic, and a small language model in Ollama fills in place and danger. A person corrects the form on the page before it is saved in PostgreSQL. There is also an [n8n workflow](docs/setup.md#n8n-workflow-optional) with its own form that uses the same service.

## A simple classifier beat the language model on topics

I compared a small language model with simpler methods on 204 real reports from the city of Köln. The city had already sorted them into 17 topics, and I marked the 46 dangerous ones myself.

| | Topic: accuracy | Topic: macro F1 | Dangers found | False alarms |
|---|---|---|---|---|
| Language model (qwen2.5:3b) | 0.58 | 0.57 | **35 of 46** | 48 |
| Classifier and danger rules | 0.73 | 0.72 | 20 of 46 | **9** |
| Browser demo | **0.77** | **0.77** | 32 of 46 | 13 |

The classifier is TF-IDF with logistic regression. It needs less than a millisecond, and the language model takes 5.6 seconds for a whole form on my laptop. But the classifier learned from 5,052 older reports (58,389 in the demo), and the language model only got instructions and six examples.

The app takes the topic from the classifier and the danger from the language model, because a missed danger is worse than a false alarm. The demo is newer. It finds almost as many dangers with far fewer false alarms, but its models are not in the app yet.

More numbers, including the place, are in [How I measured it](docs/evaluation.md).

## Run it yourself

This starts the demo on your computer at http://127.0.0.1:8020:

```powershell
python -m http.server 8020 --bind 127.0.0.1 --directory demo
```

The full app needs Python 3.14, Docker and about 3 GB of free memory. See the [setup guide](docs/setup.md).

## Limits

- No version finds every danger, so do not rely on it for safety.
- Nobody else checked my danger labels.
- I [added a small model](docs/demo.md#is-it-better-than-the-first-version) after the demo found only 27 of the 46 dangers, so 32 may be too optimistic.
- A language model wrote some of the training data for the demo (example messages and danger labels). The 204 test reports are real.

The reports are open data from the city of Köln ("Sag's uns"). They are not in this repository, because some contain personal data.
