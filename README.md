# City report assistant

Someone writes to the city: "Auf dem Radweg ist ein tiefes Loch." This project reads the message and fills in a form with topic, place and danger.

**[Try the demo online](https://burmand.github.io/city-report-assistant/)** (in German)

<a href="https://burmand.github.io/city-report-assistant/"><img src="docs/demo.jpg" width="640" alt="A German message on the left and the filled form on the right"></a>

**The demo is the simple version.** For topic and place it is as good as the full app, but it missed 12 of 46 dangers in my test. The full app missed 2, because it says when it is unsure and a person has to look.

*The [browser demo](docs/demo.md) uses rules and two small trained models. Your text never leaves the browser.*

## How it works

The full app is a web page with a FastAPI service behind it. It uses the same models and rules as the demo. A person corrects the form on the page before it is saved in PostgreSQL. There is also an [n8n workflow](docs/setup.md#n8n-workflow-optional) with its own form that uses the same service.

An AI assistant can use the app too, through a small [MCP server](docs/mcp.md). It only leads the conversation. The models still fill in the form, and a person must confirm it before it is saved.

## Simple models replaced the language model

I started with a small language model and compared it with simpler methods on 204 real reports from the city of Köln. The city had already sorted them into 17 topics, and I marked the 46 dangerous ones myself.

| | Topic: accuracy | Topic: macro F1 | Dangers found | False alarms |
|---|---|---|---|---|
| Language model (qwen2.5:3b) | 0.58 | 0.57 | **35 of 46** | 48 |
| First classifier and danger rules | 0.73 | 0.72 | 20 of 46 | **9** |
| Current version | **0.74** | **0.74** | 34 of 46 | 14 |

The current version uses TF-IDF with logistic regression for the topic, rules for the place, and rules plus a second small model for the danger. The topic model learned from 64,550 older reports, and the language model only got instructions and six examples. On 17,260 newer reports, it reaches an accuracy of 0.84 and a macro F1 of 0.78.

The language model found one more danger, but with more than three times as many false alarms. So the app no longer uses it. If the danger model is unsure, the app answers "not clear". This happened for 36 of the 204 reports, and 10 of them were dangerous. (The language model did the same for 9 dangers.) An answer now takes about half a second, not 5.6 seconds.

More numbers, including the place, are in [How I measured it](docs/evaluation.md).

## Run it yourself

This starts the demo on your computer at http://127.0.0.1:8020:

```powershell
python -m http.server 8020 --bind 127.0.0.1 --directory demo
```

The full app needs Python 3.14, Node.js and Docker. See the [setup guide](docs/setup.md).

## Limits

- No version finds every danger, so do not rely on it for safety.
- Nobody else checked my danger labels.
- I [added a small model](docs/demo.md#is-it-better-than-the-first-version) after the demo found only 27 of the 46 dangers, so 34 may be too optimistic.
- A language model wrote some of the training data (example messages and danger labels). The 204 test reports are real.

The reports are open data from the city of Köln ("Sag's uns"). They are not in this repository, because some contain personal data.
