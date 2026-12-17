# Working on this repository

This guide is for anyone who joins the project as a GitHub collaborator: to change the text with their own tools, or to change how the pictures are made. Read [README.md](README.md) first; it explains what the project does.

## 1. Adding a collaborator (the owner does this)

1. On GitHub, open the repository, then **Settings → Collaborators** (in the *Access* group).
2. Click **Add people**, type their GitHub username or email, and send the invitation.
3. They accept it from the email, or from their notifications on github.com.

On a repository owned by a personal account there is one collaborator level. A collaborator can push to every branch, including `main`, change the workflow, and open and merge pull requests. Only the owner can add or remove people, change the repository's settings (GitHub Pages included) or delete it.

**Optional: review before anything goes live.** Anything pushed to `main` is published within a minute, and reaches newsletters already sent. If you want to approve each change first, add a rule in **Settings → Rules → Rulesets** that requires a pull request before merging into `main`. Collaborators then work on branches and you merge.

## 2. Setting up (the collaborator)

You need Git and Node.js 20 or later.

```bash
git clone https://github.com/GiorgioNatili/pnw-flyer-jan-27.git
cd pnw-flyer-jan-27
npm install                      # Playwright, the browser driver used to draw the pictures
npx playwright install chromium  # once; or skip it and set CHROME_PATH to a Chrome you already have
```

## 3. Changing the content

1. Make a branch: `git switch -c text-update`.
2. Edit `index.html` and `flyer.html` with any editor or tool you like. Content lives in both: `index.html` makes the event page and the 600 and 400 px pictures, `flyer.html` makes the 960 px pictures and the PDF. The comment at the top of each lists the rules that keep sent newsletters working; README.md explains speakers, sponsors and images.
3. Look at the pages: open `index.html` and `flyer.html` in a browser. Its images load from the live site, so a brand-new image shows only after you publish; the render below shows it right away.
4. Draw the pictures and the PDF: `npm run render`. They land in `newsletter/600/`, `newsletter/400/`, `newsletter/960/` and `newsletter/space-oddity-us-letter.pdf`; open them to check the cut lines and the page (see section 5). Then run `npm run qa`: it reports overlaps, blocks that are too close, logos that are not aligned, text that is too pale or too small to print, and PDF problems (more than one page, Type 3 fonts, links off their spot). Fix every FAIL before you publish; a WARN is a note.
5. Commit, push the branch, and open a pull request, or push to `main` if the repository has no review rule. A push to `main` publishes.
6. Check the run under **Actions**, then the [embed page](https://giorgionatili.github.io/pnw-flyer-jan-27/embed.html).

## 4. How the pipeline works

```
index.html ─┐                     ┌─► newsletter/600/*.jpg, newsletter/400/*.jpg ─┐
            ├─► tools/render.mjs ─┤                                                ├─► GitHub Pages ──► every newsletter open
flyer.html ─┘  (Actions, on push) └─► newsletter/960/*.jpg, space-oddity-us-letter.pdf ┘   (whole folder)
   (you)                              (not stored in Git)
```

`.github/workflows/pages.yml` runs on every push to `main`:

1. Installs Playwright and Chromium.
2. Runs `npm run render`, which is `tools/render.mjs`.
3. Copies the whole repository, except `.git`, `.github`, `node_modules` and `_site`, into `_site/`.
4. Publishes `_site/` to GitHub Pages at https://giorgionatili.github.io/pnw-flyer-jan-27/.

`tools/render.mjs`, for each size in `SIZES`:

1. Opens the size's page (`index.html` or `flyer.html`) through the site's public address. Requests to that address are answered from your local copy, so the pictures always match the commit being built, new images included.
2. Waits for the fonts, then makes the window as tall as the page.
3. Finds the card (`table.container` in `index.html`, `.f` in `flyer.html`) and the register block (`#register-area`).
4. Saves JPEGs at twice the size, for sharp screens:
   - `top.jpg`: from the top of the card to the top of the register block.
   - With `cut: 'rows'` (600, 400), `register.jpg` is the register block across the full width.
   - With `cut: 'columns'` (960), the register box sits at the right of its row, so that row is cut in two: `middle.jpg` (left of the box) and `register.jpg` (the box to the right edge). `embed/960.html` places them side by side with fixed widths (623 + 337 px), and the build stops if the box moves sideways.
   - `bottom.jpg`: from the bottom of the register block to the bottom of the card.
   - `full.jpg`: the whole card.

Last, it prints `flyer.html` as `newsletter/space-oddity-us-letter.pdf`: one US Letter page, 0.25 in margins, links kept. The flyer is sized in `em` (1em = its width / 156.8), so it scales as one piece. If its content grows taller than the page, the script draws it narrower until it fits, so the PDF stays one page. The page size and the print-only colours come from the `@media print` and `@page` rules in `flyer.html`'s `<style>`.

The settings sit at the top of `tools/render.mjs`:

| Setting | Today | What it controls |
|---|---|---|
| `SIZES` | `600` (index.html, 700 px window, rows), `400` (index.html, 400 px window, rows), `960` (flyer.html, 960 px window, columns) | One folder per entry: which page, which element is the card, how it is cut. `index.html` switches to its phone layout below 620 px, which is why 600 is drawn in a wider window. |
| `SCALE` | 2 | Picture resolution. 2 keeps text sharp; a higher number makes heavier emails. |
| `QUALITY` | 85 | JPEG quality. Today each size weighs about 500 KB for its newsletter pictures. |
| `AREA` | `#register-area` | Where the page is cut into the Register area. |
| `PDF` | `flyer.html`, `space-oddity-us-letter.pdf`, 768 x 1008 px printable, 0.25 in margins | The PDF's source page, file name and printable area. The event page's footer links to the file name, so rename both together. |

## 5. Rules that protect newsletters already sent

A sent newsletter keeps its code forever: the picture addresses, the links and the one line of text. Content can change freely; that structure cannot.

1. **Never rename, move or delete** `newsletter/<size>/top.jpg`, `register.jpg` or `bottom.jpg`, or `register/index.html`. Sent emails ask for those exact addresses.
2. **Keep `id="register-area"` on the register block in both pages,** and keep that block where it is. In `index.html`, if it moves, the cut moves with it; check the pictures after any layout change. In `flyer.html`, the box must stay in the right column of its row: the 960 code has fixed widths for the two pictures of that row.
3. **Keep `index.html`'s card 600 px wide** (`table.container`, `max-width:600px`). A wider card makes the newsletter pictures wider than the code expects.
4. **Use full `https://` addresses** for images and links in both pages.
5. **Do not edit the files in `embed/` after a send.** Changes there reach only newsletters pasted afterwards.

## 6. Changing the flow safely

**Adding a size.** Add an entry to `SIZES`, for example `{ name: '1100', page: 'flyer.html', card: '.f', viewport: 1100, cut: 'columns' }` for the flyer at 1100 px. Then add `embed/1100.html` (copy `embed/960.html`, change the folder and the widths to what the render prints for `middle.jpg` and `register.jpg`) and copy one `<article>` in `embed.html`. Existing sizes are untouched.

**A third click area, or a different cut.** This changes the structure that sent newsletters depend on, so make it a new version next to the old one:

1. Write a second render step that saves into a new folder, for example `newsletter/v2/600/`, with the new parts.
2. Add new embed code in `embed/v2/`.
3. Keep the original render running, so older newsletters keep their live pictures.

**A different picture format** (PNG, WebP). Keep `.jpg` for the existing names: sent emails ask for `.jpg`. WebP does not display in every email app.

**Replacing Playwright or Chromium.** Any tool that saves the same files at the same addresses works. Check the cut lines afterwards.

**Testing a change to the workflow.** The workflow runs on every push to `main`, and by hand from the **Actions** tab. Run `npm run render` locally first, then push and watch the run. If it fails, the site keeps the last good version.

## 7. Logs

Each working session adds a short results log to `logs/` (for example `2026-12-17-live-picture-results.txt`): what changed, what was checked, what was not tested. It lets anyone see afterwards what happened and why.

## 8. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `… needs an element matching "table.container"` (or `".f"`) `and one with id="register-area"` | One of the markers was removed from that page | Put it back |
| `… would be empty: check where id="register-area" sits` | The register block moved to the very top or bottom of the card | Move it back between other sections |
| An image is missing in the pictures | The image is not in `assets/`, or its address is not the site's full address | Check the path and the spelling |
| Fonts look different locally | Google Fonts is blocked on your network (`index.html` only; `flyer.html` uses `fonts/`) | Harmless locally; GitHub's build has the fonts |
| `npm run qa` says `Type 3` | `flyer.html` loads a variable font (for example from Google Fonts) | Keep the `@font-face` lines that point to `fonts/` |
| `npm run qa` says `sponsors` | A logo file has white margins, or a logo got its own height | Cut the file tight to the logo; remove the extra `height` |
| `The 960 cut moved: embed/960.html expects …` | The register box in `flyer.html` moved sideways or changed width | Put it back where it was; for a new layout, add a new versioned size (section 6) |
| `flyer taller than a Letter page … printed … px wide` (a note, not an error) | The flyer's content grew | Fine as is; to keep the full width, shorten text or reduce a section's height in `flyer.html` |
| `browserType.launch: Executable doesn't exist` | Chromium is not installed | `npx playwright install chromium`, or set `CHROME_PATH` |
