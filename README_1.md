# Gradvia

Find PhD professors, labs, internship programs and universities worldwide.
Live data from open research sources, with official links for emails, deadlines and requirements.

**Live app:** https://gradvia.streamlit.app

> If the app is asleep, click **"Yes, get this app back up!"** and wait a minute. Free hosting pauses it when nobody has visited for a while.

## What it does

**PhD mode**
- Describe your research area, and Gradvia ranks professors whose recent papers match it.
- Each card shows the lab, whether the page says they take students, NSF funding, career stage, your start term and why the match was made.
- Contact links and public emails come from ORCID and official pages. Emails are never guessed.

**Internship mode**
- Programs and deadlines: reads official program pages (IITs, IISc, TIFR, Caltech SURF, MIT MSRP, DAAD WISE, Mitacs and more) for application windows, eligibility, period, stipend and how to apply.
- Labs and professors: finds labs whose pages mention interns or summer students.

**Universities mode**
- Browse universities by country, state, city, field and subfield.
- Choose the course level: PhD, Master's, Bachelor's, or diploma and certificate.
- Reads admission pages for intake terms, deadlines, GRE, TOEFL/IELTS, GPA, fees and documents.
- For PhD, choose your qualification to see whether it is enough to apply.
- Research ranking by recent papers in your field, with h-index and links to QS, THE, US News and ShanghaiRanking.

**In every mode**
- All 26 OpenAlex fields with their subfields.
- "Edit search" goes back to the form with your answers kept. In PhD and Universities modes you can also change the start term on the results page.
- Main labels and buttons in 15 languages, including English, Hindi, Chinese, Spanish, French, Arabic and Japanese.
- Voice input for the PhD and Internship text boxes, spelling help, and CSV download of results.

## Data sources

OpenAlex, ORCID, Wikipedia, NSF Awards API, Wikimedia Commons (photos) and Brave Search (finding official pages).

## Run it on your PC

```
pip install -r requirements.txt
py -m streamlit run app.py
```

For emails, deadlines and requirements, add a Brave Search API key.
Either create a file named `brave_key.txt` next to `app.py` containing only the key,
or set the environment variable `BRAVE_API_KEY`.
On Streamlit Community Cloud, put it in Secrets: `BRAVE_API_KEY = "your-key"`.
Never commit your key.

## Daily limit on a hosted app

The search key is shared by all visitors, so detailed lookups are limited each day.
After the limit, searches still work, but the cards show search links instead of page details.
Visitors can enter their own Brave key to skip the limit; the app keeps it only for that visit.

Owners can change the limits in Secrets:

```
DAILY_RUNS_PER_VISITOR = 3
GLOBAL_DAILY_CALLS = 200
```

## Limits

- Results are leads, not guarantees. Always check the official page before applying or emailing.
- The research ranking counts papers. It is not an official ranking and does not measure teaching quality.
- Details that could not be found are shown as "Not found on the pages checked".
- Internship programs come from a fixed list of known programs plus general searches.
- Descriptions should be written in English. Research data and most pages are in English too.
- Voice input needs Chrome or Edge and microphone permission.

## Built with

Python, Streamlit, scikit-learn, pandas.
