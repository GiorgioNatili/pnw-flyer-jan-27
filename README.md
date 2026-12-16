# Space Oddity · ISSNAF Pacific Northwest Chapter · newsletter

This repository turns the *Space Oddity* flyer (Burke Museum, Seattle, Thursday 28 January 2027) into email-safe HTML. You can paste it into Mailchimp or any other mailing tool. GitHub Pages hosts every image and link, and the email points at them with absolute URLs, so the email renders the same wherever it is pasted.

**Live site:** https://giorgionatili.github.io/pnw-flyer-jan-27/

| File on the site | What it is for |
|---|---|
| [`index.html`](https://giorgionatili.github.io/pnw-flyer-jan-27/) | The web version. It is the "view in browser" page and the link to share on social media (it has Open Graph tags). |
| [`email.html`](https://giorgionatili.github.io/pnw-flyer-jan-27/email.html) | The full email for any tool. Your tool adds its own unsubscribe footer. |
| [`email-mailchimp.html`](https://giorgionatili.github.io/pnw-flyer-jan-27/email-mailchimp.html) | The same email, with Mailchimp's unsubscribe, preferences and postal-address merge tags already in the footer. |
| [`email-fragment.html`](https://giorgionatili.github.io/pnw-flyer-jan-27/email-fragment.html) | Only the 600 px event block, for an HTML or code block inside a newsletter that already exists. |
| [`email-update.html`](https://giorgionatili.github.io/pnw-flyer-jan-27/email-update.html) | The short **update email** for news (registration open, talk titles confirmed). |
| [`email-update-mailchimp.html`](https://giorgionatili.github.io/pnw-flyer-jan-27/email-update-mailchimp.html) | The update email with Mailchimp's footer merge tags. |
| [`event.ics`](https://giorgionatili.github.io/pnw-flyer-jan-27/event.ics) | A calendar file for Apple Calendar and Outlook. |
| [`register/`](https://giorgionatili.github.io/pnw-flyer-jan-27/register/) · [`calendar/`](https://giorgionatili.github.io/pnw-flyer-jan-27/calendar/) | Fixed addresses that the emails' buttons point to (see "What changes after an email is sent"). |
| [`embed.html`](https://giorgionatili.github.io/pnw-flyer-jan-27/embed.html) | A helper page with a **Copy HTML** button for each version. |

## Changing the content

All the text lives in **`event.json`**: speakers, talk titles, agenda, venue, parking, registration link, sponsors and footer. To change something, open `event.json` on GitHub, click the pencil, edit, and commit. The workflow in `.github/workflows/pages.yml` runs `build.py` and republishes the site in about a minute. Check its progress under the **Actions** tab.

The fields you are most likely to change:

- **Talk titles.** Put the title in a speaker's `"talk"` field. While it is empty, the email shows *Talk title to be confirmed*.
- **Registration.** Paste the link into `registration.url`. While it is empty, the blue block reads **SAVE THE DATE**. Once the link is set, emails pasted afterwards read **REGISTER NOW**. In both cases the button goes to the fixed address `/register/` (see below), so emails already sent start working as soon as you add the link. UTM tags from `site.utm` are added to the registration link and to issnaf.org, so traffic from the email shows up in analytics.
- **Sponsors.** Each sponsor has a `logo`, a size and an optional `url`. A sponsor with a `url` gets a clickable logo.
- **Subject line and preheader.** Edit `email.subject` and `email.preheader`. The preheader is the grey preview text that follows the subject line in the inbox.

Images go in `assets/`. A new logo needs its real pixel size halved in the `width` and `height` fields, because images are kept at 2× for sharp screens.

**After each change, paste the HTML into your mailing tool again.** Images and links always come live from the site, but the text of a campaign is frozen when you paste it. A campaign that has already been sent does not change.

## What changes after an email is sent, and what doesn't

Each recipient's mailbox keeps a copy of the email's HTML, so **the text and layout of a sent email never change**: speakers, talk titles, sponsors, the number of rows. Only what the email *points to* stays current. The email is built around that:

| Fixed address in the email | What it opens today | What it opens later |
|---|---|---|
| `/register/` (the main button) | A "registration opens soon" page with calendar buttons | Once `registration.url` is set: forwards straight to the sign-up form, with UTM tags |
| `/calendar/` (Add to calendar: Google) | Google Calendar with the date, time and venue from `event.json` | The same, with any change to the date, time or venue |
| `/event.ics` (Apple / Outlook) | The calendar file built from `event.json` | The same, always current |
| `/#speakers` (link under the speakers) | The web version's line-up | The latest line-up |

Under the speakers, the email says **"Line-up as of [date]"** with a link to the latest line-up. The date is the day of the latest build, or `lineup_note.as_of` if you set one. On the web version the same line reads "Last updated [date]".

**Images** load from this site each time an email app fetches them, so they can change after sending, within limits. Every image URL ends in `?v=` plus a short code taken from the file's content:

- **The code changes only when the image changes,** so each new send asks for a new URL. No email app can show it an image cached from an earlier send.
- **The path never changes, and GitHub Pages ignores the code.** An email already sent keeps asking for the same file. If you replace `assets/sponsor-gemateg.jpg` with a new logo, a reopened email shows it wherever the app downloads images again. Gmail does so after GitHub's 10-minute cache.
- **Apple Mail is the exception.** With Mail Privacy Protection, it downloads images when the email arrives and keeps that copy. Nothing reaches an email already delivered there.
- **Replace an image with one of the same pixel size.** Sent emails keep the width and height they were sent with, so a different shape would look stretched.

A random ID added at send time does not force a reload either. It is written into the email once and stays the same on every reopen.

For news that should reach people again, such as registration opening or the final talk titles, send the **update email** (see below) instead of relying on people reopening the first one.

## Sending an update

`email-update.html` is the follow-up email. It contains your headline and intro, the date and venue, **the current line-up**, the register button, the sponsors and the footer. Before each update:

1. In `event.json`, edit `update_email`: the `subject`, the `preheader`, the `headline` (for example "Registration is open" or "Talk titles are in") and a one- or two-sentence `intro`.
2. Make any other change the news needs, such as `registration.url` or the speakers' `talk` fields, and commit. The update email picks those up automatically.
3. Wait for the green tick under **Actions**, then copy `email-update.html` (or the Mailchimp version) from the embed page into a new campaign.

## Using it in a mailing tool

- **Mailchimp:** create the campaign, choose *Code your own → Paste in code*, and paste `email-mailchimp.html`. Set the subject line to the one in `event.json`. The template already holds the required `*|UNSUB|*` link, so Mailchimp does not add a second footer.
- **Brevo, Constant Contact, MailerLite, HubSpot, Outlook and others:** use the tool's *import HTML* or *custom code* option with `email.html`. Most tools add their unsubscribe footer automatically. If yours asks for its unsubscribe tag, put it where the comment near the end of the file says.
- **Inside another newsletter:** add an HTML or code block and paste `email-fragment.html`.

The easiest way to copy any of these is the **Copy HTML** button on [`embed.html`](https://giorgionatili.github.io/pnw-flyer-jan-27/embed.html).

## How the email is built

- The layout is 600 px of tables with inline styles. Columns use the hybrid "spongy" method: side by side on desktop, stacked on phones (even in apps that ignore media queries), and fixed-width ghost tables for Outlook on Windows.
- Gmail and Outlook do not show SVG, so the flyer's icons are rendered to PNG by `tools/make_icons.py`.
- Gradient text is unsafe in Gmail, where it can turn invisible. Each letter of "ODDITY" gets its own colour along the flyer's gradient, which looks the same in every client.
- The button uses VML so it stays a rounded, clickable button in Outlook.
- The page includes a hidden preheader, Apple and Gmail auto-link resets, `color-scheme: light` and alt text on every image.
- The build stops if any `src` or `href` is not an absolute URL, or if a referenced asset is missing. It warns when a file passes Gmail's 102 KB clipping limit (each version is about 30 KB today).

## Previewing on your own computer

```bash
python3 build.py --local      # writes site/ with file:// links; open site/email.html in a browser
python3 build.py              # what GitHub Actions runs: GitHub Pages URLs
```

`build.py` needs nothing but Python 3. `tools/make_icons.py` needs `pip install cairosvg`, and only when an icon colour changes.

## Before each send

1. Send a test to yourself in Gmail (web and phone), Apple Mail and Outlook.
2. Click every link: Google Maps, calendar, registration, issnaf.org and the flyer PDF.
3. Turn images off once and check that the alt text still makes sense.

## Folder map

```
event.json                 all editable content
build.py                   builds site/ from event.json (standard library only)
assets/                    images, icons and the printable flyer, served from GitHub Pages
design/                    the designer's originals (JPG, PDF and the single-file HTML), for reference
tools/make_icons.py        renders the SVG icons to PNG
logs/                      verification logs, one per setup or change session
.github/workflows/pages.yml  build and deploy on every push to main
```

`assets/Space-Oddity-flyer.pdf` and `.jpg` are snapshots of the designer's flyer. Unlike the email, they do not update from `event.json`, so replace them when the design changes.
