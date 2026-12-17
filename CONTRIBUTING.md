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
2. Edit `index.html` with any editor or tool you like. The comment at the top lists the four rules that keep sent newsletters working; README.md explains speakers, sponsors and images.
3. Look at the page: open `index.html` in a browser. Its images load from the live site, so a brand-new image shows only after you publish; the render below shows it right away.
4. Draw the pictures: `npm run render`. They land in `newsletter/960/`, `newsletter/600/` and `newsletter/400/`; open them to check the cut lines (see section 5).
5. Commit, push the branch, and open a pull request, or push to `main` if the repository has no review rule. A push to `main` publishes.
6. Check the run under **Actions**, then the [embed page](https://giorgionatili.github.io/pnw-flyer-jan-27/embed.html).

## 4. How the pipeline works

```
index.html ──► tools/render.mjs ──► newsletter/600/*.jpg, newsletter/400/*.jpg ──► GitHub Pages ──► every newsletter open
   (you)        (Actions, on push)        (not stored in Git)                     (whole folder)
```

`.github/workflows/pages.yml` runs on every push to `main`:

1. Installs Playwright and Chromium.
2. Runs `npm run render`, which is `tools/render.mjs`.
3. Copies the whole repository, except `.git`, `.github`, `node_modules` and `_site`, into `_site/`.
4. Publishes `_site/` to GitHub Pages at https://giorgionatili.github.io/pnw-flyer-jan-27/.

`tools/render.mjs`, for each size:

1. Opens `index.html` through the site's public address. Requests to that address are answered from your local copy, so the pictures always match the commit being built, new images included.
2. Waits for the fonts, then makes the window as tall as the page.
3. Finds the card (`table.container`) and the register block (`#register-area`).
4. Saves four JPEGs at twice the size, for sharp screens:
   - `top.jpg`: from the top of the card to the top of the register block.
   - `register.jpg`: the register block.
   - `bottom.jpg`: from the bottom of the register block to the bottom of the card.
   - `full.jpg`: the whole card.

Last, it saves `newsletter/space-oddity-us-letter.pdf`: the page printed on US Letter, links kept. The print layout comes from the `@media print` rules in `index.html`'s `<style>`: page size and margins, no grey background, no row split across pages, and a new page before the rows marked `class="print-break"` (today: Speakers).

The settings sit at the top of `tools/render.mjs`:

| Setting | Today | What it controls |
|---|---|---|
| `SIZES` | `600` and `960` drawn in a 700 px window; `400` drawn in a 400 px window | One folder per entry. The page switches to its phone layout below 620 px, which is why 600 and 960 are drawn in a wider window. `zoom` draws the layout larger: 960 is the 600 layout at 1.6. |
| `SCALE` | 2 | Picture resolution. 2 keeps text sharp; a higher number makes heavier emails. |
| `QUALITY` | 85 | JPEG quality. Today one size weighs about 500 KB for its three newsletter pictures. |
| `AREA` | `#register-area` | Where the page is cut into the Register area. |
| `PDF_SCALE` | 1.15 | How large the page prints on Letter paper; 1.15 fills the width. A larger page may need another `print-break`. |
| `PDF_NAME` | `space-oddity-us-letter.pdf` | The PDF's file name. The page's footer links to it, so rename both together. |

## 5. Rules that protect newsletters already sent

A sent newsletter keeps its code forever: the picture addresses, the links and the one line of text. Content can change freely; that structure cannot.

1. **Never rename, move or delete** `newsletter/<size>/top.jpg`, `register.jpg` or `bottom.jpg`, or `register/index.html`. Sent emails ask for those exact addresses.
2. **Keep `id="register-area"` on the register block,** and keep that block where you want the cut. If it moves, the cut moves with it; check the three pictures after any layout change.
3. **Keep the card 600 px wide** (`table.container`, `max-width:600px`). A wider card makes the newsletter pictures wider than the code expects; for a bigger version, use `zoom` (section 4).
4. **Use full `https://` addresses** for images and links in `index.html`.
5. **Do not edit the files in `embed/` after a send.** Changes there reach only newsletters pasted afterwards.

## 6. Changing the flow safely

**Adding a size.** Add an entry to `SIZES`, for example `{ name: '720', viewport: 700, zoom: 1.2 }` for the 600 layout drawn 1.2 times larger. Then add `embed/720.html` (copy `embed/600.html` and change `600` to `720` in its widths and picture addresses) and copy one `<article>` in `embed.html`. Existing sizes are untouched.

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
| `index.html needs a table with class="container" and an element with id="register-area"` | One of the two markers was removed | Put it back |
| `… would be empty: check where id="register-area" sits` | The register block moved to the very top or bottom of the card | Move it back between other sections |
| An image is missing in the pictures | The image is not in `assets/`, or its address is not the site's full address | Check the path and the spelling |
| Fonts look different locally | Google Fonts is blocked on your network | Harmless locally; GitHub's build has the fonts |
| The PDF splits a section awkwardly or leaves a heading alone at a page bottom | The content grew | Add `class="print-break"` to the `<tr>` that should start a new page, or lower `PDF_SCALE` |
| `browserType.launch: Executable doesn't exist` | Chromium is not installed | `npx playwright install chromium`, or set `CHROME_PATH` |
