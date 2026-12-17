# Space Oddity · ISSNAF Pacific Northwest Chapter · newsletter

One HTML page drives the whole newsletter. You edit `index.html`, push it, and within about a minute the event page and the newsletter pictures show the new version. People who reopen a newsletter they already received see the new version too, because the newsletter shows *pictures* of the page, and email apps download pictures again when an email is opened.

- **Event page:** https://giorgionatili.github.io/pnw-flyer-jan-27/
- **Landing page with every size (copy the newsletter code here):** https://giorgionatili.github.io/pnw-flyer-jan-27/embed.html
- **Printable PDF, US Letter:** https://giorgionatili.github.io/pnw-flyer-jan-27/newsletter/space-oddity-us-letter.pdf
- **Working with a collaborator, or changing how it all works:** see [CONTRIBUTING.md](CONTRIBUTING.md)

## How it works

1. **You edit `index.html`.** Text, links, layout, speakers, sponsors: it is ordinary HTML.
2. **You push to `main`.** GitHub Actions opens the page in a browser, saves it as pictures in `newsletter/960/`, `newsletter/600/` and `newsletter/400/` plus a US Letter PDF, and publishes everything to GitHub Pages. It takes about a minute; follow it under the **Actions** tab.
3. **The newsletter shows those pictures.** You paste the embed code into a newsletter once. It points at the pictures' fixed addresses, so every open fetches the current ones.

The newsletter has **two click areas**:

| Click area | What it shows | Where the click goes |
|---|---|---|
| Register | The blue block of the page (today: SAVE THE DATE) | `register/`, which forwards to one link you control |
| Everything else | The rest of the page | The live event page |

## Sending the newsletter

1. Open the [landing page](https://giorgionatili.github.io/pnw-flyer-jan-27/embed.html). Click a picture to see that size at full scale.
2. Choose a size:
   - **960 px** is the 600 layout drawn 1.6 times larger, for wide templates, web newsletters and large screens. Its pictures weigh about 900 KB, against about 500 KB for the other sizes.
   - **600 px** fits most newsletter templates (Mailchimp, Brevo, Constant Contact, MailerLite).
   - **400 px** uses the stacked phone layout. Choose it for narrow columns, or when most readers open the newsletter on a phone: the text stays readable.
3. Click **Copy HTML** and paste it into an HTML or code block of your newsletter. Most mailing tools have one. In Mailchimp you can also start the email with *Code your own → Paste in code*.
4. Send yourself a test, open it, click both areas.

The code also carries one line of plain text above the pictures (event name, date, place). It helps spam filters and screen readers, and it shows even when a reader's email app blocks pictures.

**Do not change the picture addresses in the code.** They are what keeps the content live.

## Changing the content

Edit `index.html` and push. Each part of the page starts with a comment like `<!-- ===== SPEAKERS ===== -->`, so you can find it quickly.

- **Text:** change the words between the tags. Keep the tags and their `style` attributes as they are.
- **A speaker:** in the SPEAKERS section, each speaker is one `<div class="col">` block holding a name, a role, a coloured bar and a talk title. Copy a block to add a speaker, delete one to remove a speaker. The page shows two per row.
- **A sponsor:** in the SPONSORS section, each sponsor is one `<div class="col">` block with its logo. Put the new logo in `assets/` and point the `<img src="…">` at its full address, for example `https://giorgionatili.github.io/pnw-flyer-jan-27/assets/new-logo.jpg`.
- **Links on the page:** change any `href`. Links work on the live page; in the newsletter, the only click targets are the two areas above.
- **Images:** put them in `assets/` and use full `https://` addresses. When you replace an image, keep its pixel size so the layout does not shift.

## Printing

`newsletter/space-oddity-us-letter.pdf` is the whole page on US Letter paper: 3 pages (title and key facts; speakers, agenda and location; registration and sponsors), with clickable links. It is rebuilt on every push, so it always matches the page. The page's footer links to it. Printing the event page from a browser gives the same layout.

## When registration opens

1. In `register/index.html`, replace the address in the link with `id="target"` with the registration form's address. That one link decides where the Register area goes, in the newsletter and on the page.
2. In `index.html`, in the REGISTER AREA section, change the words: for example the heading to REGISTER NOW and the button to "Register now".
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
| `index.html` | The event page: the single source of the newsletter | You |
| `register/index.html` | One link: where the Register area goes | You |
| `event.ics` | Calendar file (Apple Calendar, Outlook), linked from the page | You, if the date or place changes |
| `assets/` | Images and icons | You |
| `embed/960.html`, `embed/600.html`, `embed/400.html` | The code to paste into newsletters | Nobody, after the first send |
| `embed.html` | The landing page: every size, with previews and Copy HTML buttons | Rarely |
| `tools/render.mjs` | Turns the page into the pictures | See CONTRIBUTING.md |
| `.github/workflows/pages.yml` | Runs the render and publishes on every push to `main` | See CONTRIBUTING.md |
| `newsletter/` | The pictures; made by GitHub on every push, not stored in the repository | Nobody |
| `design/` | The designer's original flyer (JPG, PDF, HTML), for reference | Nobody |
| `logs/` | A results log for each working session | Whoever does the work |

The earlier generator (`event.json` and `build.py`, with its several email versions) is kept on the `generator-archive` branch.

## If something goes wrong

- **The Actions run is red.** Open it under **Actions** and read the failed step. Most often the page lost `id="register-area"` or `class="container"`; the error message names the one that is missing.
- **The newsletter shows an old picture.** Check that the Actions run finished green, wait 10 minutes for Gmail, and remember Apple Mail keeps its first copy.
- **A picture is broken on the page.** Its address is not a full `https://` address, or the file is not in `assets/`.
