# Record Matching System

This project matches CRM meeting records to calendar events when the two systems do not share an identifier. This implementation uses transparent scoring heuristics instead of a trained model.

## Quickstart

Requires Python 3.10+ and `streamlit` for the GUI frontend.

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the CLI:

```bash
python -m record_matcher.cli
```

This writes `outputs/predictions.json` with predicted matches, duplicate calendar records, top scored pairs, and evaluation details.

Run the Streamlit GUI:

```bash
streamlit run streamlit_app.py
```

Open the URL shown by Streamlit in your browser.

Run the API:

```bash
python -m record_matcher.api --port 8000
```

Useful endpoints:

- `GET /health`
- `GET /matches?limit=50`
- `GET /score?crm_id=CRM-1001&calendar_id=CAL-A1`
- `GET /duplicates/calendar`

## Approach

I normalize both sources into comparable signals rather than expecting exact equality. The matcher scores every CRM/calendar pair using:

- date agreement, including malformed CRM dates such as `03-15/2025`
- time proximity, while allowing missing CRM times
- relationship owner versus organizer/attendees
- client and company token overlap from CRM fields, calendar titles, descriptions, and attendee emails
- topic similarity from subjects, notes, titles, and descriptions
- location similarity, treated as useful but not decisive because the data contains known conflicts
- meeting mode agreement for virtual, in-person, and internal meetings

The final score is a weighted sum. A pair is considered a match when `score >= 0.60`. The threshold favors precision because false positive matches are usually more damaging in a sales workflow than asking a human to review an uncertain pair.

I also score calendar/calendar duplicate candidates. The duplicate detector uses date, time proximity, title/topic similarity, attendee overlap, and location similarity. It flags duplicates at `score >= 0.70`.

## Evaluation Results

On the provided partial labels:

- Cross-source matching: precision `1.0000`, recall `1.0000`, F1 `1.0000`, accuracy `1.0000`
- Calendar duplicate detection: precision `1.0000`, recall `1.0000`, F1 `1.0000`, accuracy `1.0000`

These results should not be interpreted as production-level proof. The labels are small and partial. The more useful evidence is that the system exposes per-pair reasons in `outputs/predictions.json`, making failures auditable.

## Key Decisions

I chose heuristics over training because there are only 13 labeled cross-source pairs and one labeled duplicate pair. A trained model would likely memorize the labels and be harder to explain.

I score all pairs instead of blocking aggressively. With 20 CRM records and 22 calendar records, all-pairs scoring is trivial and avoids hiding malformed-but-matchable records behind brittle blocking rules. With larger data I would block first by date windows, owner, and client/company tokens.

I keep location weight low. Location often helps, but the prompt states that locations can conflict. For example, "Zoom" versus "In-Person" should lower confidence without overriding strong date, client, owner, and topic evidence.

I do not automatically suppress cancelled CRM records. Cancellation is a strong penalty, not a hard filter, because upstream systems can disagree about cancellation status.

I treat missing fields as uncertainty rather than failure. Missing times and locations receive neutral-low scores, allowing other evidence to carry the decision.

## Known Limitations

The timestamp handling is intentionally conservative. A calendar timestamp with `Z` is parsed, but the matcher does not assume a single business timezone. For this small dataset, date and semantic evidence are enough; in production I would require source-specific timezone metadata.

The duplicate detector is implemented only for calendar records because the labels only include a calendar duplicate. The same scoring style could be extended to CRM duplicates.

Recurring calendar instances are not treated as duplicates when they happen on different dates, even if title, attendees, and location are identical.

The threshold was selected manually against the labeled subset. With more labels I would separate calibration and evaluation data, inspect precision-recall curves, and add an "uncertain/manual review" band.

## Time Spent

Approximately 7-8 hours.
