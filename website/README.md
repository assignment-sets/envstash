# EnvStash website

From the repository root, run

```sh
python3 website/build.py
python3 website/check.py
python3 -m http.server 8077 --directory build/site --bind 127.0.0.1
```

Open http://localhost:8077/secretMan/ and rebuild after edits. Only the generated secretMan directory is published. Changes to website sources or the Pages workflow on master trigger deployment. Use the Actions tab to rerun a deployment manually.

Edit home.html for the landing page and pages/ for individual article fragments. Update contact.html and security.html when private reporting is available. Navigation and shared components live in build.py. Keep the locally hosted font notices alongside the WOFF2 files. The project path is case sensitive.
