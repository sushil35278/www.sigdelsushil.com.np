# www.sigdelsushil.com.np

## Local preview

Serve the site over HTTP so the browser can load `assets/data/blogs.json`:

```sh
python3 -m http.server 8000
```

Then open <http://localhost:8000>. Opening `index.html` directly with a `file://` URL blocks the blog data request; the page will show the static latest-post links instead.

## Refreshing existing blog articles

The archive refresh uses Gemini and makes one API request per article. Keep `GEMINI_API_KEY` in your local environment; never put it in source control or chat. Install `google-genai` locally if it is not already available.

```sh
python3 scripts/refresh_existing_blogs.py --status
python3 scripts/refresh_existing_blogs.py --generate --limit 5
python3 scripts/refresh_existing_blogs.py --generate
python3 scripts/refresh_existing_blogs.py --write
```

Drafts are checkpointed under `~/.cache/sigdelsushil-blog-refresh/` so generation can resume. `--write` updates pages only after all drafts are ready and saves originals alongside the checkpoint.