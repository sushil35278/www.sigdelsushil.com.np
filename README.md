# www.sigdelsushil.com.np

## Local preview

Serve the site over HTTP so the browser can load `assets/data/blogs.json`:

```sh
python3 -m http.server 8000
```

Then open <http://localhost:8000>. Opening `index.html` directly with a `file://` URL blocks the blog data request; the page will show the static latest-post links instead.