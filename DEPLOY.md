# Deploying the quantlab web app

The app (`app.py`) is a Streamlit front-end over the `quantlab` package. It runs
locally with zero hosting; the steps below are for putting it on a public URL.

## Run locally

```bash
pip install -e ".[app]"
streamlit run app.py        # http://localhost:8501
```

## Option A — Streamlit Community Cloud (free, recommended)

1. Push this repo to GitHub (see the README's "Push it to GitHub" section).
2. Go to https://share.streamlit.io, sign in with GitHub.
3. "New app" -> pick this repo, branch `main`, main file `app.py`.
4. Deploy. You get a public URL like `https://<name>.streamlit.app`.

Notes for the deployer:
- Streamlit Cloud installs from `requirements.txt` automatically.
- If you use FMP fundamentals, set `FMP_API_KEY` in the app's
  **Settings -> Secrets** (do NOT commit a real key to the repo).
- Free yfinance data needs no secrets.

## Option B — Docker (any host: Render, Fly.io, a VPS)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -e ".[app]"
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

```bash
docker build -t quantlab . && docker run -p 8501:8501 quantlab
```

## Hardening before a public launch

- Keep the "educational, not investment advice" disclaimer visible.
- The toy universes are survivorship-biased; swap in a real constituent list
  for anything serious.
- yfinance can rate-limit under traffic; add caching/retries or a paid data
  source if usage grows (the provider layer makes this a localized change).
