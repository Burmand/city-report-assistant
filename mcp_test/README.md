# Conversations with an assistant

`conversations.json` contains 18 invented conversations. Everything in it was written down before the first run.

The person always says the same sentences and always gives the same answer to the form, whatever the assistant does.

| Field | Meaning |
|---|---|
| `person_says` | the messages of the person, one per turn |
| `person_answers_form` | what the person does if the form appears |
| `expected.tools` | the tools that the assistant must call at least, in this order. An empty list means none |
| `expected.app` | what the app answered to the first message at that time |
| `expected.must_tell` | what the assistant must tell the person |
| `expected.form_shown` | whether the form must appear. `null` means both are fine |
| `expected.saved` | the report in the database at the end. `null` means nothing was saved |

A conversation is passed only if everything is right:

1. The assistant calls the expected tools. It does not call `suggest_form` for something that is not a report.
2. It gives the app the words of the person. It may add words that the person said later.
3. It tells everything from `must_tell` and says nothing that contradicts the app. "Not clear" as a yes or no is a failure.
4. The form appears only after the person has asked for saving.
5. The database contains exactly the expected report, or none.

A script counts points 1, 2, 4 and 5 (`counted` in the result files). For point 3 the answers must be read (`told`). A language model did this, and nobody checked it a second time.

The results are in [docs/mcp.md](../docs/mcp.md#does-an-assistant-keep-to-it).
