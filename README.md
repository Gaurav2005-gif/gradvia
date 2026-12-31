# Gradvia

Find PhD professors, labs, internship programs and universities worldwide.
Live data from open research sources, with official links for emails, deadlines and requirements.

**Live app:** https://gradvia.streamlit.app

## What it does

**PhD mode**
- Describe your research area, and Gradvia ranks professors whose recent papers match it.
- Each card shows the lab, whether the page says they take students, NSF funding, career stage, your start term and why the match was made.
- Contact links and public emails come from ORCID and official pages.

**Internship mode**
- Programs and deadlines: reads official program pages (IITs, IISc, TIFR, Caltech SURF, MIT MSRP, DAAD WISE, Mitacs and more) for application windows, eligibility, period, stipend and how to apply.
- Labs and professors: finds labs whose pages mention interns or summer students.

**Universities mode**
- Browse universities by country and field.
- Reads PhD admission pages for terms, deadlines, GRE, TOEFL/IELTS, GPA, fees and documents.
- Optional: choose your latest qualification to see the entry requirement for it.

## Data sources

OpenAlex, ORCID, Wikipedia, NSF Awards API, Wikimedia Commons (photos) and Brave Search (reading official pages).

## Run it on your PC

```
pip install -r requirements.txt
py -m streamlit run app.py
```

For emails, deadlines and requirements, add a free Brave Search API key.
Either create a file named `brave_key.txt` next to `app.py` containing only the key,
or set the environment variable `BRAVE_API_KEY`.
On Streamlit Community Cloud, put it in Secrets: `BRAVE_API_KEY = "your-key"`.
Never commit your key.

## Limits

- Results are leads, not guarantees. Always check the official page before applying or emailing.
- Fields that a page does not state are shown as "Not stated".
- Internship programs come from a fixed list of known programs plus general searches.
- The microphone input works only in Chrome or Edge.
- The free hosted app may sleep when idle, and its search quota is shared.

## Built with

Python, Streamlit, scikit-learn, pandas.
