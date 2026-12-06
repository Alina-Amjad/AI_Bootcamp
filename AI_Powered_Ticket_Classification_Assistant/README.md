# BMW Helpdesk Ticket Analyzer
# Mock Mode:

An end-to-end ticket classification assistant built for a BMW helpdesk scenario. The application accepts a customer ticket, classifies it into one of 10 predefined categories, generates a short summary of the ticket, validates the output with Pydantic, and display results through a FastAPI backend and Streamlit frontend.

## Categories (10 Labels)

1. `price` — Any query related to the price.
2. `installments` — Installments plan related queries.
3. `body-parts` — Interior or exterior replacement parts (such as bumpers, grilles, mirrors, and panels).
4. `insurance` — Gap coverage, warranty/accident claims, adjusters, and insurance proofs.
5. `mechanical issue` — Engine, brake, steering, transmission, cooling/AC, leaks, or warning lights.
6. `selling` — Customer wanting to sell or trade in their current vehicle, appraisals, or cash offers.
7. `taxes` — Sales tax, VAT, EV tax, registration tax, yearly tax, and tax invoices.
8. `features` — Horsepower, comfort options, vehicle tech, iDrive, My BMW app setup, and assistance features.
9. `used cars` — vehicle history reports, and used car details.
10. `others` — General inquiries such as showroom hours, location, careers, merchandise, or feedback.

## Project Files

* `service.py` — Prompt definitions (`v1` and `v2`), `TicketResult` and `ServiceError` schemas, `mock_reply` fixture logic, and `analyze_ticket` validation.
* `api.py` — FastAPI backend exposing `POST /analyze` with request validation and structured error responses (`200`, `422`, `502`).
* `app.py` — Streamlit user interface that sends tickets to `POST /analyze` and displays the predicted category, summary, and user-friendly status/error messages.
* `test_api.py` — `TestClient` to verify `200` valid ticket responses, `422` blank/invalid-type inputs, and `502` broken/invalid model responses.
* `llm.py` — Dataset splitting, baseline comparison with accuracy and confusion matrix, TF-idf and cosine similarity and prompt evaluation (`v1` vs. `v2`).
* `requirements.txt` — Containing all the libraries required.
* `bmw_helpdesk_tickets.csv` — Tickets for training.

## Setup & Running Locally

### 1. Download required libraries

```powershell
pip install -r requirements.txt
```

### 2. Run Automated API Tests 
Verify `api.py` and `service.py` in mock mode:

```powershell
python -m pytest -v
```

### 3. Start FastAPI and Streamlit Together
Use two terminals in the same project folder with the venv activated:

* **Terminal 1 (FastAPI):**
To awake the API
  ```powershell
  python -m uvicorn api:app --reload
  ```

* **Terminal 2 (Streamlit Frontend):**
  ```powershell
  python -m streamlit run app.py
  ```

## Configuration (`mock`  Mode)

* **Mock Mode (Default):** Runs locally using deterministic fixture logic (`LLM_MODE=mock`) with no external API credentials required. Any accuracy or metric scores produced in mock mode are **mock/fixture results**, not live LLM performance.
