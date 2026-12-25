# Start the full app

The app has no login. It is made for one computer, not for the internet.

You need Docker, Python 3.14 or newer and Node.js 22.7 or newer. The app uses the JavaScript code and the small models of the [browser demo](demo.md), so there is nothing to train.

```powershell
git clone https://github.com/Burmand/city-report-assistant.git
cd city-report-assistant
Copy-Item .env.example .env
```

Open `.env` and set your own local password in **both** lines, with letters and digits only. The data folder is only needed to repeat the measurements. Then:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
docker compose up -d db
python -m alembic upgrade head
python -m uvicorn main:app
```

Open http://127.0.0.1:8000. The API description is at http://127.0.0.1:8000/docs.

## n8n workflow (optional)

The workflow in [`n8n/city_report_workflow.json`](../n8n/city_report_workflow.json) connects a form with the API. It contains no logic of its own except one decision:

1. Someone pastes a message into the n8n form.
2. n8n asks the API to fill in the form.
3. If the API found something to check, a person sees the filled form, corrects it and confirms it. If not, the report is saved directly.

![The checking step in n8n](n8n_check.jpg)

**Saving directly is not reliable enough for real use yet.** On the test reports, 31 of 204 had nothing to check. The category was right for 27 of these 31, the place was wrong or invented for 7, and two reports were dangerous. So the database marks every report that no person has checked. For real use, a person should see every report.

Import the workflow while n8n is stopped, and keep the app running on port 8000 in another terminal. It was tested with Docker Desktop:

```powershell
docker compose --profile n8n run --rm n8n import:workflow --input=/workflow/city_report_workflow.json
docker compose --profile n8n run --rm n8n publish:workflow --id=cityreports0001
docker compose --profile n8n up -d n8n
```

The form is at http://127.0.0.1:5678/form/city-report.
