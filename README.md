# CV

- [Software Engineer](CV_Ferdian_Gunawan_software_engineer.pdf)
- [Mobile](CV_Ferdian_Gunawan_mobile.pdf)
- [Mobile and Backend](CV_Ferdian_Gunawan_Mobile_Backend.pdf)

LaTeX sources and generated PDFs are in `Result/`. Keep the root PDF copies and iCloud Drive copies (`/Users/ferdiangunawan/Library/Mobile Documents/com~apple~CloudDocs/CVs`) synchronized with the generated files.

To rebuild the Software Engineer CV from the repository root and sync all root CVs to iCloud Drive:

```sh
tectonic --only-cached --untrusted --outdir Result Result/CV_Ferdian_Gunawan_software_engineer.tex
cp Result/CV_Ferdian_Gunawan_software_engineer.pdf CV_Ferdian_Gunawan_software_engineer.pdf
make sync
```

`make sync` runs `./scripts/sync_cvs.sh`, which copies/replaces `CV_*.pdf` from the repository root into `/Users/ferdiangunawan/Library/Mobile Documents/com~apple~CloudDocs/CVs` whenever a file is new or changed (`make build` rebuilds all three CVs and runs `make sync`). Local git hooks (`post-commit`, `post-merge`, `post-checkout`) also run this script automatically.

`/Users/kickavenue/Documents/cv_ferdian/` contains symlinks to the three root PDFs. Updating a root PDF updates the version accessible through its Documents link. If this repository moves, update the symlink targets.

## Remote job search

Use [$remote-job-search](.agents/skills/remote-job-search/SKILL.md) to find and verify remote Flutter, mobile, or fullstack jobs accessible from Indonesia. It matches roles against the current CVs and saves dated, sourced shortlists under `Remote_Jobs/`.

The saved preferences are fully remote work from Indonesia, any timezone, and a USD 1,200 gross monthly minimum. Override them in the request when needed. The skill includes an optional bounded Apify scraper; preparing searches is offline, and starting a paid run requires an authorized spending limit.
