# Space Oddity · ISSNAF Pacific Northwest Chapter · newsletter

Two HTML pages drive the whole newsletter:

| Page | Layout | What it makes |
|---|---|---|
| `index.html` | The email layout, one column | The event page, and the 600 and 400 px newsletter pictures |
| `flyer.html` | The designer's flyer layout | The 960 px newsletter pictures and the printable PDF (one US Letter page) |

You edit a page, push it, and within about a minute everything made from it shows the new version. People who reopen a newsletter they already received see the new version too, because the newsletter shows *pictures* of the page, and email apps download pictures again when an email is opened.

**When the content changes (speakers, talk titles, registration, sponsors), change it in both pages.**

- **Event page:** https://giorgionatili.github.io/pnw-flyer-jan-27/
- **Landing page with every size (copy the newsletter code here):** https://giorgionatili.github.io/pnw-flyer-jan-27/embed.html
- **Printable flyer, PDF, one US Letter page:** https://giorgionatili.github.io/pnw-flyer-jan-27/newsletter/space-oddity-us-letter.pdf
- **Flyer page:** https://giorgionatili.github.io/pnw-flyer-jan-27/flyer.html
- **Working with a collaborator, or changing how it all works:** see [CONTRIBUTING.md](CONTRIBUTING.md)

## How it works

1. **You edit `index.html` and `flyer.html`.** Text, links, layout, speakers, sponsors: it is ordinary HTML.
2. **You push to `main`.** GitHub Actions opens both pages in a browser, saves them as pictures in `newsletter/600/`, `newsletter/400/` (from `index.html`) and `newsletter/960/` (from `flyer.html`), prints `flyer.html` as the US Letter PDF, and publishes everything to GitHub Pages. It takes about a minute; follow it under the **Actions** tab.
3. **The newsletter shows those pictures.** You paste the embed code into a newsletter once. It points at the pictures' fixed addresses, so every open fetches the current ones.

The newsletter has **two click areas**:

| Click area | What it shows | Where the click goes |
|---|---|---|
| Register | The blue register block (600 and 400: a full-width band; 960: the box at the right of the Agenda and Location row) | `register/`, which forwards to one link you control |
| Everything else | The rest of the page | The live event page |

## Sending the newsletter

1. Open the [landing page](https://giorgionatili.github.io/pnw-flyer-jan-27/embed.html). Click a picture to see that size at full scale.
2. Choose a size:
   - **960 px** is the designer's flyer layout: speakers side by side, and Agenda, Location and Register in one row. For wide templates, web newsletters and large screens.
   - **600 px** fits most newsletter templates (Mailchimp, Brevo, Constant Contact, MailerLite).
   - **400 px** uses the stacked phone layout. Choose it for narrow columns, or when most readers open the newsletter on a phone: the text stays readable.

   Each size's pictures weigh about 500 KB in total.
3. Click **Copy HTML** and paste it into an HTML or code block of your newsletter. Most mailing tools have one. In Mailchimp you can also start the email with *Code your own → Paste in code*.
4. Send yourself a test, open it, click both areas.

The code also carries one line of plain text above the pictures (event name, date, place). It helps spam filters and screen readers, and it shows even when a reader's email app blocks pictures.

**Do not change the picture addresses in the code.** They are what keeps the content live.

## Changing the content

Edit `index.html` and `flyer.html`, then push. Each part of both pages starts with a comment like `<!-- ===== SPEAKERS ===== -->`, so you can find it quickly.

- **Text:** change the words between the tags. Keep the tags and their `style` attributes as they are.
- **A speaker:**
  - In `index.html`, each speaker is one `<div class="col">` block holding a name, a role, a coloured bar and a talk title. Copy a block to add a speaker, delete one to remove a speaker. The page shows two per row.
  - In `flyer.html`, each speaker is one `<div class="sp">` line; `--c` is the colour of its bar. The column widths are set in the `.cards{grid-template-columns:…}` line of the `<style>` block: one value per speaker, so add or remove a value with the speaker.
- **A sponsor:** in `index.html`, each sponsor is one `<div class="col">` block with its logo; in `flyer.html`, one `<img>` (or the `<div class="cn">` with a name) in the SPONSORS section. Put the new logo in `assets/` and point the `<img src="…">` at its full address, for example `https://giorgionatili.github.io/pnw-flyer-jan-27/assets/logo-new.png`. **Cut the logo file tight to the logo (no white margin) and make its background pure white**, like the `assets/logo-*.png` files: every sponsor logo is then drawn at the same height (`flyer.html`: `.sl img{height:7em}`; `index.html`: `height="36"` with the width that keeps its proportions), so the row lines up. `npm run qa` checks it. The old `sponsor-*.jpg` files stay only for emails sent before this change.
- **Links on the page:** change any `href`. Links work on the live page; in the newsletter, the only click targets are the two areas above.
- **Images:** put them in `assets/` and use full `https://` addresses. When you replace an image, keep its pixel size so the layout does not shift.

## Printing

`newsletter/space-oddity-us-letter.pdf` is `flyer.html` on one US Letter page, with clickable links (Register box, map, issnaf.org). It is rebuilt on every push, so it always matches the flyer page. The event page's footer links to it. If the content grows taller than one page, the flyer prints slightly narrower so it still fits on one page.

Printing `flyer.html` from a browser gives the same page. Printing the event page (`index.html`) from a browser gives a longer, 3-page version of the email layout.

## When registration opens

1. In `register/index.html`, replace the address in the link with `id="target"` with the registration form's address. That one link decides where the Register area goes, in the newsletter and on the page.
2. Change the words of the register block in both pages. In `index.html` it is the REGISTER AREA section: for example, the heading becomes REGISTER NOW and the button "Register now". In `flyer.html` it is the `<a class="reg">` box: for example, replace "QR CODE COMING SOON" and "Registration details coming soon."
3. Push. Every newsletter already sent now sends readers to the form, and shows the new words wherever the email app downloads the picture again.

## What readers see after you push

| Email app | Sees your change when they reopen the email? |
|---|---|
| Gmail (web and app) | Yes, about 10 minutes after the push (GitHub keeps pictures cached for 10 minutes) |
| Outlook on the web | Usually; it sometimes shows a cached copy |
| Outlook for Windows | Expected yes; check with a test send, especially if the page grows a lot |
| Apple Mail with Mail Privacy Protection | No. It downloads the pictures when the email arrives and keeps that copy |

**Tip for a second send with the same code within a few days:** Apple Mail may show the copy it kept from the first send. Add `?c=` and the send date to the three picture addresses for that campaign, for example `top.jpg?c=2027-01-20`. GitHub ignores the addition, so the pictures stay live; Apple Mail sees a new address and downloads them fresh.

## What is in the repository

| Path | What it is | Edited by |
|---|---|---|
| `index.html` | The event page; source of the 600 and 400 px pictures | You |
| `flyer.html` | The flyer layout; source of the 960 px pictures and the PDF | You |
| `register/index.html` | One link: where the Register area goes | You |
| `event.ics` | Calendar file (Apple Calendar, Outlook), linked from the page | You, if the date or place changes |
| `assets/` | Images and icons; sponsor logos are `logo-*.png` | You |
| `fonts/` | Inter, kept here so the PDF embeds real fonts (licence inside) | Nobody |
| `embed/960.html`, `embed/600.html`, `embed/400.html` | The code to paste into newsletters | Nobody, after the first send |
| `embed.html` | The landing page: every size, with previews and Copy HTML buttons | Rarely |
| `tools/render.mjs` | Turns both pages into the pictures and the PDF | See CONTRIBUTING.md |
| `tools/qa.mjs` | `npm run qa`: layout and print check (overlaps, spacing, sponsor alignment, contrast, PDF fonts and links) | See CONTRIBUTING.md |
| `.github/workflows/pages.yml` | Runs the render and publishes on every push to `main` | See CONTRIBUTING.md |
| `newsletter/` | The pictures and the PDF; made by GitHub on every push, not stored in the repository | Nobody |
| `design/` | The designer's original flyer (JPG, PDF, HTML), for reference | Nobody |
| `logs/` | A results log for each working session | Whoever does the work |

The earlier generator (`event.json` and `build.py`, with its several email versions) is kept on the `generator-archive` branch.

## If something goes wrong

- **The Actions run is red.** Open it under **Actions** and read the failed step. Most often a page lost `id="register-area"`, `class="container"` (index.html) or `class="f"` (flyer.html), or the register box in `flyer.html` moved sideways ("The 960 cut moved"). The error message names what is missing.
- **The newsletter shows an old picture.** Check that the Actions run finished green, wait 10 minutes for Gmail, and remember Apple Mail keeps its first copy.
- **A picture is broken on the page.** Its address is not a full `https://` address, or the file is not in `assets/`.
