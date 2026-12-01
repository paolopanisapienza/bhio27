# Black Holes Inside and Out II website

Static conference website for GitHub Pages, Netlify, or Cloudflare Pages.

## Quick edit
Edit the HTML files directly in GitHub or with any text editor.

## Publish with GitHub Pages
1. Create a new GitHub repository, e.g. `bhio27`.
2. Upload all files in this folder to the repository root.
3. In GitHub: Settings → Pages.
4. Under “Build and deployment”, choose “Deploy from a branch”.
5. Choose branch `main` and folder `/root`.
6. Save. The site will appear at `https://YOUR-USERNAME.github.io/bhio27/`.

## Main files
- `index.html`: home page
- `about.html`: about, committees, code of conduct
- `program.html`: tentative program
- `speakers.html`: invited speakers
- `participants.html`: participant list
- `posters.html`: poster information
- `registration.html`: registration information
- `accommodation.html`: venue and travel info
- `explore-rome.html`: Rome recommendations
- `assets/style.css`: visual design
- `assets/script.js`: mobile menu

## Updating the participants list

The table on `participants.html` is generated from the registration form export plus the invited speakers on `speakers.html`.

1. In the Google Sheet of form responses: *File → Download → Comma-separated values (.csv)*.
2. From the repository root run:
   ```
   python3 tools/update_participants.py ~/Downloads/<export>.csv
   ```
3. Commit `participants.html`. **Never commit the export itself**: it contains e-mails and dietary/accessibility data (`.gitignore` blocks `*Responses*.csv`).

The script keeps only first name, last name and institution; removes duplicate registrations (the latest one wins); fixes ALL-CAPS/lowercase names; adds every invited speaker (skipping `TBD` rows, and using the speakers-page institution for speakers who also registered); and sorts by last name.

- Fix a misspelled institution: add a `raw,fixed` line to `data/institution_fixes.csv` (quote fields containing commas).
- Remove someone (e.g. a cancellation): add `last,first` to `data/exclude.csv`.
