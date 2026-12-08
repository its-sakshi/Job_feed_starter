# job-feed-starter

A small Python job feed with 325 fictional posts.

## Run tests
```bash
python -m pip install pytest
python -m pytest -q
```

## Run the API
No web framework is required; the API uses Python's standard library.
```bash
python app.py
```
Then visit `http://127.0.0.1:8000/jobs?city=Pune&q=analyst`.
Add `fresher_only=false` to include all experience levels.
