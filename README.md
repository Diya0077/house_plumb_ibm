# Plumb Home Valuations

A housing-price estimation prototype with a static frontend and a FastAPI backend. The backend loads the saved scikit-learn model, returns an estimate with an approximate 95% prediction range, and serves the frontend locally or in Docker. GitHub Pages hosts only the static frontend; deploy the API separately.

<img src="./datasets/assets/image.png">

---

## Requirements

- Python 3.12 or newer (the saved model was serialized with scikit-learn 1.10)
- Docker Desktop for container builds and runs

## Run locally

In PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py dev
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

For production-style local startup, use `python main.py start` or `poe start`. The server binds to `0.0.0.0` and uses the `PORT` environment variable, defaulting to `8000`. `poe dev` runs the development command with reload enabled.

## Prediction API

`POST /api/predict` accepts JSON with all four values:

```json
{
  "Square_Feet": 2000,
  "Bedrooms": 3,
  "Bathrooms": 2,
  "Age_Years": 15
}
```

Inputs are limited to 800–3,800 square feet, 1–5 bedrooms, 1–4.5 bathrooms, and 0–35 years. The response has this shape:

```json
{
  "estimate": 445328.14,
  "low": 406369.22,
  "high": 484287.06
}
```

The range is approximate: it uses ±1.96 times the notebook's held-out RMSE ($19,877), with the lower bound clipped at zero. `GET /health` is the container health endpoint.

## Frontend and deployment

The deployable site is in `public/` and can also be served from the FastAPI root. The frontend calls the API when available and uses its browser-side estimate as a fallback. For GitHub Pages, replace `https://YOUR-BACKEND-URL` in `public/index.html` with the public HTTPS URL of your separately hosted API. You can also set `window.API_BASE_URL` before the page's main script. The backend allows local origins and GitHub Pages origins matching `https://<username>.github.io`.

GitHub Pages does not run Docker containers. To enable the Pages workflow:

1. Open the repository's **Settings → Pages**.
2. Under **Build and deployment**, choose **GitHub Actions** as the source.

The Pages workflow publishes `public/` on pushes to `main` and on manual runs. The Docker workflow builds the backend image and checks its health and prediction endpoint.

## Docker

```powershell
docker build -t plumb-api .
docker run --rm -p 8000:8000 -e PORT=8000 plumb-api
```

Then open [http://localhost:8000](http://localhost:8000). The image uses a non-root user and includes a `/health` check.

## Reports and limitations

The frontend's **Download PDF report** button creates a single-page report with the current estimate and four charts rendered in light mode by Chart.js, regardless of the website's selected theme. Chart.js is loaded from a CDN, so charts and chart exports require that CDN to be reachable. Estimates are a statistical prototype based on sample listings—not an appraisal, loan offer, or financial advice.

## License

This project is distributed under the MIT License; see [LICENSE](LICENSE).
