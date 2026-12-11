# Deploying to Render

**STATUS: NOT YET DEPLOYED.** The blueprint and the image are written against
Render's documented behaviour, and CI builds and runs the same image. Treat the
first deploy as the real test and update this line when it works.

## What works on the free plan, and what does not

**Works:** soil tests, the OpenCV pipeline, the deficiency model with SHAP,
crop advisory, fertiliser arithmetic, PDF reports, trends and the degradation
regression, four languages, Sarvam voice, the PWA.

**Does not work: the soil-type CNN, Grad-CAM, and fused predictions.** The free
instance has 512 MB of RAM; PyTorch needs roughly a gigabyte before a model is
loaded. `INSTALL_ML` stays `false` and the API reports the CNN unavailable —
the same honest answer it gives on a machine without torch installed.

**Uploaded photographs do not survive a deploy.** They are written to the
container's own disk, which Render replaces each time. Soil tests are safe in
PostgreSQL. Attach a Render disk, or set `S3_BUCKET`, to keep images.

## Deploying

1. **render.com** → sign in with GitHub
2. **New** → **Blueprint**
3. Pick `Assrar2007/ai-soil-analytics-system`
4. Render reads `render.yaml` and proposes a web service and a database
5. **Apply**

First build takes 5–10 minutes. The URL is
`https://soil-analytics.onrender.com` or similar.

Nothing to type: the blueprint sets the worker count, generates `SECRET_KEY`,
and wires `DATABASE_URL` from the database it creates.

Optional afterwards: paste `SARVAM_API_KEY` in the service's Environment tab
for cloud speech.

## Three things that would have broken this, and what was done

These were found before deploying, by reading what Render expects rather than
by watching it fail:

| | |
|---|---|
| **Hard-coded port** | The container listened on 8000. Render assigns `$PORT` and marks a deploy failed with "no open ports detected" if the app binds anything else. The Dockerfile now binds `${PORT}`, defaulting to 8000. |
| **Two workers** | Each worker holds its own copy of every loaded model. Two in 512 MB are killed by the OOM reaper mid-request. `WEB_CONCURRENCY=1`. |
| **`postgres://`** | Render supplies that scheme; SQLAlchemy 2 removed it, failing with `Can't load plugin: sqlalchemy.dialects:postgres` — which reads like a missing package rather than a URL needing one word changed. `normalise_database_url` handles it, with seven tests. |

## Free-plan behaviour worth knowing

- **It sleeps after about 15 minutes idle.** The next request takes 30+
  seconds while it wakes. Open the URL a minute before demonstrating.
- **The free database has a time limit.** Check the current terms in the Render
  dashboard; export your data before it lapses.

## What this proves, and what it does not

**Proves:** the image runs on a real platform, reachable over the public
internet, with a managed PostgreSQL, from a blueprint anyone can re-apply.

**Does not prove:** anything about the CNN in production, since it is not
loaded there. The trained model is evidenced by `docs/MODEL_EVALUATION.md` and
by running locally, not by this deployment. Say both.
