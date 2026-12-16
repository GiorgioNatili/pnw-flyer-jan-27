#!/usr/bin/env python3
"""Build the Space Oddity newsletter from event.json.

    python3 build.py                      # writes site/ with the GitHub Pages URLs
    python3 build.py --base-url URL       # same, with another absolute base URL
    python3 build.py --local              # file:// URLs, to preview on this computer

Outputs in site/:
    index.html            web version (the "view in browser" page, shareable link)
    email.html            full email for any tool (Mailchimp, Brevo, Constant Contact, ...)
    email-mailchimp.html  same, with Mailchimp's footer merge tags (unsubscribe, address)
    email-fragment.html   one 600 px block to paste into an existing newsletter's HTML/code block
    email-update.html     short follow-up email (update_email in event.json + current line-up)
    email-update-mailchimp.html  same, with Mailchimp's footer merge tags
    event.ics             calendar file (Apple Calendar, Outlook)
    register/             fixed address for the register button: holding page now, redirect once registration.url is set
    calendar/             fixed address that forwards to a Google Calendar entry built from event.json
    embed.html            helper page with copy buttons for each version
    assets/               images and the printable flyer

No dependencies beyond the Python 3 standard library.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import pathlib
import re
import shutil
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent
F = "Inter,'Helvetica Neue',Helvetica,Arial,sans-serif"
INK = "#0b1b4d"
BLUE = "#1d5bd8"
SLATE = "#3d4b7a"
BAND = "#edf2fd"
LINE = "#d5dcec"
PAGE_BG = "#eef1f8"
GMAIL_CLIP_BYTES = 102 * 1024


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def seattle_today() -> str:
    """Today's date in Seattle, written the US way ("December 16, 2026")."""
    try:
        from zoneinfo import ZoneInfo
        now = dt.datetime.now(ZoneInfo("America/Los_Angeles"))
    except Exception:  # no time-zone data on this machine
        now = dt.datetime.now(dt.timezone.utc)
    return f"{now:%B} {now.day}, {now.year}"


class Builder:
    def __init__(self, data: dict, base_url: str):
        self.d = data
        self.base = base_url if base_url.endswith("/") else base_url + "/"
        # Image versions: the first 10 hex characters of each asset file's SHA-1 (see asset()).
        self.versions = {
            f"assets/{f.name}": hashlib.sha1(f.read_bytes()).hexdigest()[:10]
            for f in sorted((ROOT / "assets").iterdir()) if f.is_file()
        }
        # "Line-up as of …": the date in event.json if set, otherwise the build date.
        self.as_of = data.get("lineup_note", {}).get("as_of") or seattle_today()

    # Fixed addresses that the sent email points to. What they open is rebuilt from event.json,
    # so they stay correct after the email has gone out.
    def register_link(self) -> str:
        return self.url("register/")

    def calendar_link(self) -> str:
        return self.url("calendar/")

    def lineup_link(self) -> str:
        return self.url("") + "#speakers"

    # ---------- URLs ----------
    def url(self, path: str) -> str:
        """Absolute URL for a site path (assets, pages)."""
        if re.match(r"^(https?:|mailto:|file:)", path):
            return path
        return urllib.parse.urljoin(self.base, path)

    def asset(self, path: str) -> str:
        """Absolute URL of an asset with ?v=<content hash>.

        The hash changes only when the file's content changes. Each new send therefore asks for a new URL,
        so no email app can show it an image cached from an earlier send. The path itself never changes and
        GitHub Pages ignores the query string, so an email already sent keeps asking for the same file and
        gets the replaced image wherever the app downloads it again (Gmail: after GitHub's 10-minute cache).
        Apple Mail keeps the copy it downloaded when the email arrived; nothing reaches that copy.
        """
        v = self.versions.get(path)
        return self.url(path) + (f"?v={v}" if v else "")

    def track(self, link: str) -> str:
        """Add UTM parameters to ISSNAF and registration links, so visits from the email show up in analytics."""
        utm = self.d["site"].get("utm", "")
        if not utm or not link:
            return link
        parts = urllib.parse.urlsplit(link)
        query = parts.query + ("&" if parts.query else "") + utm
        return urllib.parse.urlunsplit(parts._replace(query=query))

    def gcal_url(self) -> str:
        e, v = self.d["event"], self.d["venue"]
        start = e["start_utc"].replace("-", "").replace(":", "")
        end = e["end_utc"].replace("-", "").replace(":", "")
        params = {
            "action": "TEMPLATE",
            "text": e["calendar_title"],
            "dates": f"{start}/{end}",
            "details": e["calendar_description"] + "\n\n" + self.url(""),
            "location": f"{v['name']}, {', '.join(v['address_lines'][1:])}",
        }
        return "https://calendar.google.com/calendar/render?" + urllib.parse.urlencode(params)

    # ---------- building blocks ----------
    @staticmethod
    def columns(cols: list[str], widths: list[int], valign: str = "top") -> str:
        """Hybrid ("spongy") columns: side by side on desktop, stacked on phones, fixed widths in Outlook."""
        total = sum(widths)
        out = [f'<!--[if mso]><table role="presentation" border="0" cellpadding="0" cellspacing="0" width="{total}"><tr><![endif]-->']
        for body, w in zip(cols, widths):
            out.append(f'<!--[if mso]><td width="{w}" valign="{valign}"><![endif]-->')
            out.append(f'<div class="col" style="display:inline-block;width:100%;max-width:{w}px;vertical-align:{valign};">{body}</div>')
            out.append("<!--[if mso]></td><![endif]-->")
        out.append("<!--[if mso]></tr></table><![endif]-->")
        return "".join(out)

    @staticmethod
    def label(text: str) -> str:
        return (
            '<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0"><tr>'
            f'<td style="font-family:{F};font-size:13px;line-height:16px;font-weight:800;letter-spacing:4px;color:{BLUE};white-space:nowrap;padding-right:16px;">{esc(text.upper())}</td>'
            '<td width="100%" valign="middle"><table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0"><tr>'
            f'<td height="1" style="height:1px;line-height:1px;font-size:1px;background:{LINE};" bgcolor="{LINE}">&nbsp;</td>'
            "</tr></table></td></tr></table>"
        )

    @staticmethod
    def button(href: str, label: str, bg: str = "#ffffff", color: str = "#0f3bb5", width: int = 260) -> str:
        h, l = esc(href), esc(label)
        return (
            '<table role="presentation" border="0" cellpadding="0" cellspacing="0" align="center"><tr><td align="center">'
            f'<!--[if mso]><v:roundrect xmlns:v="urn:schemas-microsoft-com:vml" xmlns:w="urn:schemas-microsoft-com:office:word" href="{h}" '
            f'style="height:48px;v-text-anchor:middle;width:{width}px;" arcsize="50%" stroke="f" fillcolor="{bg}"><w:anchorlock/>'
            f'<center style="color:{color};font-family:Arial,sans-serif;font-size:16px;font-weight:bold;">{l}</center></v:roundrect><![endif]-->'
            f'<!--[if !mso]><!--><a href="{h}" target="_blank" style="background:{bg};border-radius:24px;color:{color};display:inline-block;'
            f'font-family:{F};font-size:16px;font-weight:800;line-height:48px;text-align:center;text-decoration:none;width:{width}px;'
            f'-webkit-text-size-adjust:none;">{l}</a><!--<![endif]-->'
            "</td></tr></table>"
        )

    @staticmethod
    def gradient_letters(word: str) -> str:
        """Colour each letter along the flyer's blue → purple → magenta gradient (works in every client)."""
        stops = [(0.05, (0x1D, 0x4F, 0xD8)), (0.60, (0x6A, 0x35, 0xD0)), (1.00, (0xC0, 0x26, 0x7A))]

        def at(t: float) -> str:
            t = max(stops[0][0], min(1.0, t))
            for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
                if t <= p1:
                    k = (t - p0) / (p1 - p0)
                    return "#%02x%02x%02x" % tuple(round(a + (b - a) * k) for a, b in zip(c0, c1))
            return "#%02x%02x%02x" % stops[-1][1]

        n = len(word)
        return "".join(f'<span style="color:{at((i + 0.5) / n)};">{esc(ch)}</span>' for i, ch in enumerate(word))

    def img(self, path: str, w: int, h: int, alt: str, fluid: bool = False, extra: str = "") -> str:
        cls = ' class="fluid"' if fluid else ""
        size = f"width:100%;max-width:{w}px;height:auto;" if fluid else f"width:{w}px;height:{h}px;"
        return (f'<img src="{esc(self.asset(path))}" width="{w}" height="{h}" alt="{esc(alt)}"{cls} '
                f'style="display:block;border:0;outline:none;text-decoration:none;{size}{extra}">')

    # ---------- sections ----------
    def hero(self) -> str:
        e = self.d["event"]
        logo = self.img("assets/logo-issnaf-pnw.jpg", 176, 155,
                        "ISSNAF Pacific Northwest Chapter – Italian Scientists & Scholars in North America Foundation")
        left = (
            '<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0">'
            f'<tr><td class="px" style="padding:28px 12px 0 28px;text-align:left;">{logo}</td></tr>'
            f'<tr><td class="px title" style="padding:20px 12px 0 28px;text-align:left;font-family:{F};font-size:58px;line-height:54px;'
            f'mso-line-height-rule:exactly;font-weight:900;letter-spacing:-2px;color:#0a1745;">'
            f'{esc(e["title_line1"])}<br>{self.gradient_letters(e["title_line2"])}</td></tr></table>'
        )
        right = self.img("assets/hero-art.jpg", 300, 297,
                         "Illustration: the Earth rising over the Seattle skyline and the Space Needle", fluid=True)
        subtitle = "<br>".join(esc(s) for s in e["subtitle_lines"])
        return (
            f'<tr><td style="font-size:0;text-align:left;">{self.columns([left, right], [300, 300])}</td></tr>'
            f'<tr><td class="px" style="padding:22px 28px 0;font-family:{F};font-size:21px;line-height:28px;mso-line-height-rule:exactly;'
            f'font-weight:800;letter-spacing:-0.3px;color:{INK};text-transform:uppercase;text-align:left;">{subtitle}</td></tr>'
            f'<tr><td class="px" style="padding:12px 28px 30px;font-family:{F};font-size:16px;line-height:24px;color:#2b3350;text-align:left;">'
            f'{esc(e["lead"])}</td></tr>'
        )

    def facts(self) -> str:
        e, v = self.d["event"], self.d["venue"]
        day, _, rest = e["date_label"].partition(", ")

        def fact(icon: str, text_html: str) -> str:
            return (
                '<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0">'
                '<tr><td align="center" style="padding:18px 12px 10px;">'
                '<table role="presentation" align="center" border="0" cellpadding="0" cellspacing="0"><tr><td>'
                f'{self.img(icon, 44, 44, "")}</td></tr></table></td></tr>'
                f'<tr><td align="center" style="padding:0 12px 18px;font-family:{F};font-size:16px;line-height:21px;font-weight:700;color:{INK};text-align:center;">'
                f"{text_html}</td></tr></table>"
            )

        date_html = f"{esc(day)},<br>{esc(rest)}" if rest else esc(e["date_label"])
        time_html = (f'{esc(e["time_label"])}<br><span style="font-size:14px;color:{BLUE};font-weight:700;">'
                     f'{esc(e["timezone_label"])}</span>')
        loc_html = (f'<a href="{esc(v["map_url"])}" target="_blank" style="color:{INK};text-decoration:none;">{esc(v["short_name"])}</a><br>'
                    f'<span style="font-size:13px;line-height:18px;font-weight:400;color:#2d3556;">'
                    f'{"<br>".join(esc(s) for s in v["fact_lines"])}</span>')
        cols = [fact("assets/icon-calendar.png", date_html), fact("assets/icon-clock.png", time_html),
                fact("assets/icon-pin.png", loc_html)]
        return (f'<tr><td bgcolor="{BAND}" style="background:{BAND};border-top:3px solid {BLUE};border-bottom:1px solid {LINE};'
                f'font-size:0;text-align:center;padding:4px 0;">{self.columns(cols, [200, 200, 200])}</td></tr>')

    def speakers(self, variant: str) -> str:
        placeholder = self.d.get("talk_placeholder", "Talk title to be confirmed")

        def card(s: dict) -> str:
            if s.get("description"):
                body = f'<td style="font-family:{F};font-size:14px;line-height:20px;color:#1f2748;text-align:left;">{esc(s["description"])}</td>'
            elif s.get("talk"):
                body = f'<td style="font-family:{F};font-size:15px;line-height:21px;font-weight:700;color:{INK};text-align:left;">{esc(s["talk"])}</td>'
            else:
                body = f'<td style="font-family:{F};font-size:14px;line-height:20px;font-style:italic;color:#8791ad;text-align:left;">{esc(placeholder)}</td>'
            return (
                '<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0">'
                f'<tr><td style="padding:0 12px;font-family:{F};font-size:19px;line-height:24px;font-weight:800;letter-spacing:-0.3px;color:{INK};text-align:left;">{esc(s["name"])}</td></tr>'
                f'<tr><td valign="top" style="padding:6px 12px 0;height:40px;font-family:{F};font-size:14px;line-height:20px;color:{SLATE};text-align:left;">{esc(s["role"])}</td></tr>'
                '<tr><td style="padding:12px 12px 10px;"><table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0"><tr>'
                f'<td height="4" bgcolor="{s["color"]}" style="height:4px;line-height:4px;font-size:4px;background:{s["color"]};">&nbsp;</td></tr></table></td></tr>'
                f'<tr><td style="padding:0 12px 26px;"><table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0"><tr>{body}</tr></table></td></tr>'
                "</table>"
            )

        anchor = ' id="speakers"' if variant == "web" else ""
        rows = [f'<tr><td{anchor} class="px" style="padding:34px 28px 0;">{self.label("Speakers")}</td></tr>']
        sp = self.d["speakers"]
        for i in range(0, len(sp), 2):
            pair = sp[i:i + 2]
            top = "22px" if i == 0 else "0"
            rows.append(f'<tr><td class="pxc" style="padding:{top} 16px 0;font-size:0;text-align:left;">'
                        f'{self.columns([card(s) for s in pair], [284] * len(pair))}</td></tr>')
        rows.append(self.lineup_note(variant))
        return "".join(rows)

    def lineup_note(self, variant: str) -> str:
        """A sent email is frozen, so it says when its line-up was current and links to the live page."""
        n = self.d.get("lineup_note", {})
        if variant == "web":
            text = esc(n.get("web_text", "Last updated {date}.").format(date=self.as_of))
        else:
            text = (esc(n.get("email_text", "Line-up as of {date}.").format(date=self.as_of))
                    + f' <a href="{esc(self.lineup_link())}" target="_blank" style="color:{BLUE};font-weight:700;text-decoration:none;">'
                    + f'{esc(n.get("link_label", "See the latest line-up"))}&nbsp;&rarr;</a>')
        return (f'<tr><td class="px" style="padding:0 28px 26px;"><table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0"><tr>'
                f'<td style="border-top:1px solid {LINE};padding:12px 0 0;font-family:{F};font-size:13px;line-height:19px;color:#6b7390;text-align:left;">'
                f'{text}</td></tr></table></td></tr>')

    def agenda_and_location(self) -> str:
        steps = self.d["agenda"]
        step_rows = []
        for i, st in enumerate(steps):
            last = i == len(steps) - 1
            line = ""
            if not last:
                nxt = steps[i + 1]["color"]
                line = ('<table role="presentation" align="center" border="0" cellpadding="0" cellspacing="0"><tr>'
                        f'<td width="2" height="52" bgcolor="{st["color"]}" style="width:2px;height:52px;font-size:0;line-height:0;'
                        f'background:{st["color"]};background-image:linear-gradient({st["color"]},{nxt});">&nbsp;</td></tr></table>')
            step_rows.append(
                f'<tr><td width="24" valign="top" align="center" style="width:24px;">{self.img("assets/" + st["dot"] + ".png", 24, 24, "")}{line}</td>'
                f'<td valign="top" style="padding:0 0 {0 if last else 32}px 14px;font-family:{F};text-align:left;">'
                f'<span style="display:block;font-size:18px;line-height:22px;font-weight:800;letter-spacing:-0.3px;color:{INK};">{esc(st["title"])}</span>'
                f'<span style="display:block;font-size:15px;line-height:22px;font-weight:500;color:{BLUE};">{esc(st["time"])}</span></td></tr>'
            )
        agenda = (
            '<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0">'
            f'<tr><td style="padding:0 12px;">{self.label("Agenda")}</td></tr>'
            '<tr><td style="padding:22px 12px 26px;"><table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0">'
            f'{"".join(step_rows)}</table></td></tr></table>'
        )

        v = self.d["venue"]
        map_img = self.img("assets/map-burke.jpg", 260, 101, "Map: the Burke Museum on the University of Washington campus",
                           fluid=True, extra="border-radius:10px;")
        location = (
            '<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0">'
            f'<tr><td style="padding:0 12px;">{self.label("Location")}</td></tr>'
            f'<tr><td style="padding:20px 12px 0;font-family:{F};font-size:18px;line-height:23px;font-weight:800;letter-spacing:-0.3px;color:{INK};text-align:left;">{esc(v["name"])}</td></tr>'
            f'<tr><td style="padding:10px 12px 0;font-family:{F};font-size:15px;line-height:22px;color:#252d50;text-align:left;">{"<br>".join(esc(s) for s in v["address_lines"])}</td></tr>'
            '<tr><td style="padding:14px 12px 0;"><table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0"><tr>'
            f'<td bgcolor="{BAND}" style="background:{BAND};border-left:4px solid {BLUE};padding:10px 12px;font-family:{F};font-size:14px;line-height:20px;color:#1f2748;text-align:left;">'
            f'<b>{esc(v["parking_label"])}</b> {esc(v["parking"])}</td></tr></table></td></tr>'
            f'<tr><td style="padding:14px 12px 0;"><a href="{esc(v["map_url"])}" target="_blank" style="text-decoration:none;">{map_img}</a></td></tr>'
            f'<tr><td style="padding:8px 12px 26px;font-family:{F};font-size:14px;line-height:20px;font-weight:700;text-align:left;">'
            f'<a href="{esc(v["map_url"])}" target="_blank" style="color:{BLUE};text-decoration:none;">{esc(v["map_link_label"])} &rarr;</a></td></tr>'
            "</table>"
        )
        return (f'<tr><td class="pxc" style="padding:6px 16px 0;font-size:0;text-align:left;">'
                f'{self.columns([agenda, location], [284, 284])}</td></tr>')

    def registration(self) -> str:
        """Call-to-action block. Every link in it is a fixed address on this site (register/, calendar/,
        event.ics), so an email sent before registration opens still leads to the right place afterwards."""
        r = self.d["registration"]
        is_open = bool(r.get("url"))
        cal = self.calendar_link()
        ics = self.url("event.ics")
        if is_open:
            heading, kicker, text, label = r["open_heading"], r["open_kicker"], r["open_text"], r["open_button"]
        else:
            heading, kicker, text, label = r["pending_heading"], r["pending_kicker"], r["pending_text"], r["pending_button"]
        btn = self.button(self.register_link(), label)
        links = (f'{esc(r["calendar_links_label"])} <a href="{esc(cal)}" target="_blank" style="color:#ffffff;text-decoration:underline;">Google</a>'
                 f' &middot; <a href="{esc(ics)}" target="_blank" style="color:#ffffff;text-decoration:underline;">{esc(r["ics_label"])}</a>')
        return (
            '<tr><td class="px" style="padding:6px 28px 6px;">'
            '<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" bgcolor="#1747c9" '
            'style="background:#1747c9;background-image:linear-gradient(170deg,#1f5ae6 0%,#0f3bb5 55%,#0a2a8c 100%);border-radius:18px;">'
            f'<tr><td align="center" style="padding:30px 24px 0;font-family:{F};font-size:32px;line-height:36px;mso-line-height-rule:exactly;font-weight:900;letter-spacing:-0.5px;color:#ffffff;text-align:center;">{esc(heading)}</td></tr>'
            f'<tr><td align="center" style="padding:8px 24px 0;font-family:{F};font-size:12px;line-height:18px;font-weight:600;letter-spacing:3px;color:#cfe0ff;text-transform:uppercase;text-align:center;">{esc(kicker)}</td></tr>'
            f'<tr><td align="center" style="padding:14px 32px 0;font-family:{F};font-size:15px;line-height:22px;font-weight:600;color:#ffffff;text-align:center;">{esc(text)}</td></tr>'
            f'<tr><td align="center" style="padding:20px 24px 0;">{btn}</td></tr>'
            f'<tr><td align="center" style="padding:14px 24px 30px;font-family:{F};font-size:13px;line-height:18px;color:#cfe0ff;text-align:center;">{links}</td></tr>'
            "</table></td></tr>"
        )

    def sponsors(self) -> str:
        cells, widths = [], []
        for s in self.d["sponsors"]:
            logo = self.img(s["logo"], s["width"], s["height"], s["name"])
            if s.get("url"):
                logo = f'<a href="{esc(s["url"])}" target="_blank" style="text-decoration:none;">{logo}</a>'
            name = ""
            if s.get("name_lines"):
                name = (f'<td valign="middle" style="padding-left:10px;font-family:{F};font-size:13px;line-height:17px;font-weight:700;color:{INK};text-align:left;">'
                        f'{"<br>".join(esc(x) for x in s["name_lines"])}</td>')
            cells.append('<table role="presentation" align="center" border="0" cellpadding="0" cellspacing="0" style="margin:0 auto;">'
                         f'<tr><td valign="middle" style="padding:8px 0;">{logo}</td>{name}</tr></table>')
            widths.append(260 if s.get("name_lines") else 154)
        # keep the row inside 568 px
        scale = min(1.0, 568 / sum(widths))
        widths = [int(w * scale) for w in widths]
        return (f'<tr><td class="px" style="padding:30px 28px 0;">{self.label("Sponsors")}</td></tr>'
                f'<tr><td class="pxc" style="padding:16px 16px 26px;font-size:0;text-align:center;">{self.columns(cells, widths, "middle")}</td></tr>')

    def footer(self, variant: str) -> str:
        f = self.d["footer"]
        tag = (f'<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0"><tr>'
               f'<td class="center-m" style="padding:6px 12px;font-family:{F};font-size:13px;line-height:18px;color:#ffffff;text-align:left;">'
               f'{esc(f["tagline_plain"])} <span style="color:#4fc3ff;font-weight:700;">{esc(f["tagline_accent"])}</span></td></tr></table>')
        site = (f'<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0"><tr>'
                f'<td class="center-m" style="padding:6px 12px 6px 0;font-family:{F};font-size:13px;line-height:18px;font-weight:700;text-align:right;">'
                f'<a href="{esc(self.track(f["website_url"]))}" target="_blank" style="color:#ffffff;text-decoration:none;">{esc(f["website_label"])}</a></td></tr></table>')
        util = [f'<a href="{esc(self.asset(f["flyer_pdf"]))}" target="_blank" style="color:{SLATE};text-decoration:underline;">{esc(f["flyer_label"])}</a>']
        if variant != "web":
            util.append(f'<a href="{esc(self.url(""))}" target="_blank" style="color:{SLATE};text-decoration:underline;">View online</a>')
        return (f'<tr><td bgcolor="#0b2a8f" style="background:#0b2a8f;padding:12px 16px;font-size:0;text-align:center;">'
                f'{self.columns([tag, site], [440, 128], "middle")}</td></tr>'
                f'<tr><td bgcolor="#f6f8fc" style="background:#f6f8fc;padding:14px 28px;font-family:{F};font-size:12px;line-height:18px;color:#6b7390;text-align:center;">'
                f'{" &nbsp;&middot;&nbsp; ".join(util)}</td></tr>')

    def container(self, variant: str) -> str:
        rows = (self.hero() + self.facts() + self.speakers(variant) + self.agenda_and_location()
                + self.registration() + self.sponsors() + self.footer(variant))
        return (
            '<!--[if mso]><table role="presentation" align="center" border="0" cellpadding="0" cellspacing="0" width="600"><tr><td><![endif]-->'
            '<table role="presentation" class="container" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" bgcolor="#ffffff" '
            f'style="width:100%;max-width:600px;margin:0 auto;background:#ffffff;">{rows}</table>'
            "<!--[if mso]></td></tr></table><![endif]-->"
        )


    # ---------- update email ----------
    def update_container(self, variant: str) -> str:
        """Short follow-up email: what's new (headline + intro from update_email), the current line-up,
        the registration block, sponsors. Everything except the headline and intro comes from the rest of event.json."""
        u, e, v = self.d["update_email"], self.d["event"], self.d["venue"]
        placeholder = self.d.get("talk_placeholder", "Talk title to be confirmed")
        logo = self.img("assets/logo-issnaf-pnw.jpg", 150, 132,
                        "ISSNAF Pacific Northwest Chapter – Italian Scientists & Scholars in North America Foundation")
        left = (f'<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0"><tr>'
                f'<td class="px" style="padding:26px 12px 0 28px;text-align:left;">{logo}</td></tr></table>')
        right = (
            '<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0">'
            f'<tr><td class="px" style="padding:30px 28px 0 12px;font-family:{F};font-size:12px;line-height:16px;font-weight:800;letter-spacing:3px;color:{BLUE};text-transform:uppercase;text-align:left;">{esc(u["kicker"])}</td></tr>'
            f'<tr><td class="px" style="padding:8px 28px 0 12px;font-family:{F};font-size:46px;line-height:46px;mso-line-height-rule:exactly;font-weight:900;letter-spacing:-1.5px;color:#0a1745;text-align:left;">'
            f'{esc(e["title_line1"])}<br>{self.gradient_letters(e["title_line2"])}</td></tr>'
            f'<tr><td class="px" style="padding:10px 28px 0 12px;font-family:{F};font-size:14px;line-height:20px;font-weight:700;color:{SLATE};text-align:left;">'
            f'{esc(" ".join(e["subtitle_lines"]))}</td></tr></table>'
        )
        header = f'<tr><td style="font-size:0;text-align:left;">{self.columns([left, right], [200, 400], "middle")}</td></tr>'
        news = (f'<tr><td class="px" style="padding:28px 28px 0;font-family:{F};font-size:26px;line-height:32px;font-weight:800;letter-spacing:-0.5px;color:{INK};text-align:left;">{esc(u["headline"])}</td></tr>'
                f'<tr><td class="px" style="padding:10px 28px 0;font-family:{F};font-size:16px;line-height:24px;color:#2b3350;text-align:left;">{esc(u["intro"])}</td></tr>')

        def fact_row(icon: str, text: str) -> str:
            return (f'<tr><td width="24" valign="top" style="width:24px;padding:3px 0;">{self.img(icon, 24, 24, "")}</td>'
                    f'<td valign="middle" style="padding:3px 0 3px 12px;font-family:{F};font-size:15px;line-height:22px;color:{INK};text-align:left;">{text}</td></tr>')
        facts = (
            '<tr><td class="px" style="padding:20px 28px 0;"><table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0"><tr>'
            f'<td bgcolor="{BAND}" style="background:{BAND};border-left:4px solid {BLUE};padding:12px 16px;">'
            '<table role="presentation" border="0" cellpadding="0" cellspacing="0">'
            + fact_row("assets/icon-calendar.png", f'<b>{esc(e["date_label"])}</b>')
            + fact_row("assets/icon-clock.png", f'<b>{esc(e["time_label"])}</b> <span style="color:{BLUE};font-weight:700;">{esc(e["timezone_label"])}</span>')
            + fact_row("assets/icon-pin.png", f'<a href="{esc(v["map_url"])}" target="_blank" style="color:{INK};text-decoration:none;"><b>{esc(v["name"])}</b></a><br>'
                       f'<span style="font-size:14px;color:{SLATE};">{esc(", ".join(v["address_lines"]))}</span>')
            + "</table></td></tr></table></td></tr>"
        )

        def speaker_row(s: dict) -> str:
            if s.get("description"):
                extra = f'<span style="display:block;padding-top:4px;font-size:14px;line-height:20px;color:#1f2748;">{esc(s["description"])}</span>'
            elif s.get("talk"):
                extra = f'<span style="display:block;padding-top:4px;font-size:15px;line-height:21px;font-weight:700;color:{INK};">{esc(s["talk"])}</span>'
            else:
                extra = f'<span style="display:block;padding-top:4px;font-size:14px;line-height:20px;font-style:italic;color:#8791ad;">{esc(placeholder)}</span>'
            return (f'<tr><td style="padding:0 0 16px;"><table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0"><tr>'
                    f'<td style="border-left:4px solid {s["color"]};padding:2px 0 2px 14px;font-family:{F};text-align:left;">'
                    f'<span style="display:block;font-size:17px;line-height:22px;font-weight:800;letter-spacing:-0.2px;color:{INK};">{esc(s["name"])}</span>'
                    f'<span style="display:block;font-size:14px;line-height:20px;color:{SLATE};">{esc(s["role"])}</span>{extra}</td></tr></table></td></tr>')
        lineup = (f'<tr><td class="px" style="padding:30px 28px 0;">{self.label(u.get("lineup_label", "Line-up"))}</td></tr>'
                  '<tr><td class="px" style="padding:18px 28px 0;"><table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0">'
                  + "".join(speaker_row(s) for s in self.d["speakers"]) + "</table></td></tr>"
                  + self.lineup_note(variant))
        details = (f'<tr><td class="px" align="center" style="padding:14px 28px 0;font-family:{F};font-size:14px;line-height:20px;font-weight:700;text-align:center;">'
                   f'<a href="{esc(self.url(""))}" target="_blank" style="color:{BLUE};text-decoration:none;">{esc(u["details_link_label"])}&nbsp;&rarr;</a></td></tr>')
        rows = header + news + facts + lineup + self.registration() + details + self.sponsors() + self.footer(variant)
        return (
            '<!--[if mso]><table role="presentation" align="center" border="0" cellpadding="0" cellspacing="0" width="600"><tr><td><![endif]-->'
            '<table role="presentation" class="container" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" bgcolor="#ffffff" '
            f'style="width:100%;max-width:600px;margin:0 auto;background:#ffffff;">{rows}</table>'
            "<!--[if mso]></td></tr></table><![endif]-->"
        )

    # ---------- documents ----------
    HEAD_CSS = """
body,table,td,a{-webkit-text-size-adjust:100%;-ms-text-size-adjust:100%}
table,td{mso-table-lspace:0pt;mso-table-rspace:0pt;border-collapse:collapse}
img{-ms-interpolation-mode:bicubic;border:0;outline:none;text-decoration:none}
a[x-apple-data-detectors]{color:inherit!important;text-decoration:none!important;font-size:inherit!important;font-family:inherit!important;font-weight:inherit!important;line-height:inherit!important}
#MessageViewBody a{color:inherit;text-decoration:none;font-size:inherit;font-family:inherit;font-weight:inherit;line-height:inherit}
@media only screen and (max-width:620px){
  .col{max-width:100%!important}
  .fluid{max-width:100%!important;width:100%!important;height:auto!important}
  .px{padding-left:20px!important;padding-right:20px!important}
  .title{font-size:52px!important;line-height:50px!important}
  .center-m{text-align:center!important;padding-left:12px!important;padding-right:12px!important}
  .pxc{padding-left:8px!important;padding-right:8px!important}
}"""

    def document(self, variant: str, kind: str = "main") -> str:
        """kind "main" is the event email (and its web version); kind "update" is the short follow-up email."""
        em, e = (self.d["update_email"] if kind == "update" else self.d["email"]), self.d["event"]
        body = self.update_container(variant) if kind == "update" else self.container(variant)
        meta_extra = ""
        if variant == "web":
            desc = esc(f'{e["date_label"]} · {e["time_label"]} {e["timezone_label"]} · {self.d["venue"]["name"]}. {e["lead"]}')
            meta_extra = (
                f'<meta name="description" content="{desc}">'
                f'<meta property="og:type" content="website"><meta property="og:url" content="{esc(self.url(""))}">'
                f'<meta property="og:title" content="{esc(em["subject"])}"><meta property="og:description" content="{desc}">'
                f'<meta property="og:image" content="{esc(self.asset("assets/Space-Oddity-flyer.jpg"))}">'
                '<meta name="twitter:card" content="summary_large_image">'
            )
        pre_pad = "&nbsp;&zwnj;" * 90
        preheader = ("" if variant == "web" else
                     f'<div style="display:none;font-size:1px;color:{PAGE_BG};line-height:1px;max-height:0;max-width:0;opacity:0;overflow:hidden;mso-hide:all;">'
                     f'{esc(em["preheader"])}{pre_pad}</div>')
        top_bar = ""
        if variant != "web":
            top_bar = (
                '<!--[if mso]><table role="presentation" align="center" border="0" cellpadding="0" cellspacing="0" width="600"><tr><td><![endif]-->'
                '<table role="presentation" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" style="max-width:600px;margin:0 auto;"><tr>'
                f'<td align="center" style="padding:12px 16px;font-family:{F};font-size:12px;line-height:16px;color:#6b7390;text-align:center;">'
                f'<a href="{esc(self.url(""))}" target="_blank" style="color:{SLATE};text-decoration:underline;">{esc(em["view_in_browser_label"])}</a></td></tr></table>'
                "<!--[if mso]></td></tr></table><![endif]-->"
            )
        if variant == "mailchimp":
            esp_footer = (
                '<!--[if mso]><table role="presentation" align="center" border="0" cellpadding="0" cellspacing="0" width="600"><tr><td><![endif]-->'
                '<table role="presentation" align="center" width="100%" border="0" cellpadding="0" cellspacing="0" style="max-width:600px;margin:0 auto;"><tr>'
                f'<td align="center" style="padding:20px 28px 32px;font-family:{F};font-size:12px;line-height:18px;color:#6b7390;text-align:center;">'
                '*|LIST:DESCRIPTION|*<br><br>'
                f'<a href="*|UPDATE_PROFILE|*" style="color:{SLATE};text-decoration:underline;">Update your preferences</a> &nbsp;&middot;&nbsp; '
                f'<a href="*|UNSUB|*" style="color:{SLATE};text-decoration:underline;">Unsubscribe</a><br><br>'
                '*|HTML:LIST_ADDRESS_HTML|*<br>*|IF:REWARDS|* *|HTML:REWARDS|* *|END:IF|*'
                "</td></tr></table><!--[if mso]></td></tr></table><![endif]-->"
            )
        elif variant == "generic":
            esp_footer = ('<!-- Your email tool adds its required footer (unsubscribe link, postal address) below this line. '
                          'If it asks for a placeholder, put its unsubscribe tag here. -->'
                          '<div style="height:24px;line-height:24px;font-size:1px;">&nbsp;</div>')
        else:
            esp_footer = '<div style="height:32px;line-height:32px;font-size:1px;">&nbsp;</div>'
        title = esc(em["subject"] if variant != "web" else f'{e["title_line1"]} {e["title_line2"]} – {e["chapter"]}')
        return (
            '<!DOCTYPE html>\n<html lang="en" xmlns="http://www.w3.org/1999/xhtml" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office">\n'
            '<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta http-equiv="X-UA-Compatible" content="IE=edge">\n<meta name="x-apple-disable-message-reformatting">\n'
            '<meta name="format-detection" content="telephone=no,address=no,email=no,date=no,url=no">\n'
            '<meta name="color-scheme" content="light">\n<meta name="supported-color-schemes" content="light">\n'
            f"<title>{title}</title>\n{meta_extra}\n"
            '<!--[if mso]><noscript><xml><o:OfficeDocumentSettings><o:PixelsPerInch>96</o:PixelsPerInch></o:OfficeDocumentSettings></xml></noscript><![endif]-->\n'
            '<!--[if !mso]><!--><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&amp;display=swap" rel="stylesheet"><!--<![endif]-->\n'
            f"<style>{self.HEAD_CSS}\n</style>\n</head>\n"
            f'<body id="body" style="margin:0;padding:0;width:100%;background:{PAGE_BG};">\n{preheader}\n'
            f'<table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" bgcolor="{PAGE_BG}" style="background:{PAGE_BG};">'
            f'<tr><td align="center" style="padding:{"0" if variant != "web" else "24px"} 0 0;">\n{top_bar}\n{body}\n{esp_footer}\n'
            "</td></tr></table>\n</body>\n</html>\n"
        )

    def fragment(self) -> str:
        return ("<!-- ISSNAF PNW · Space Oddity · paste this block into your newsletter's HTML/code block. "
                "All links and images are absolute URLs on GitHub Pages. -->\n" + self.container("fragment") + "\n")

    def ics(self) -> str:
        e, v = self.d["event"], self.d["venue"]

        def icsesc(s: str) -> str:
            return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

        def fold(line: str) -> str:
            """RFC 5545: lines longer than 75 octets continue on the next line after a space."""
            out, cur = [], b""
            for ch in line:
                b = ch.encode("utf-8")
                if len(cur) + len(b) > (75 if not out else 74):
                    out.append(cur)
                    cur = b""
                cur += b
            out.append(cur)
            return "\r\n ".join(x.decode("utf-8") for x in out)

        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        start = e["start_utc"].replace("-", "").replace(":", "")
        end = e["end_utc"].replace("-", "").replace(":", "")
        lines = [
            "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ISSNAF Pacific Northwest Chapter//Space Oddity//EN",
            "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "BEGIN:VEVENT",
            f"UID:space-oddity-{start}@issnaf-pnw", f"DTSTAMP:{stamp}", f"DTSTART:{start}", f"DTEND:{end}",
            f"SUMMARY:{icsesc(e['calendar_title'])}",
            f"LOCATION:{icsesc(v['name'] + ', ' + ', '.join(v['address_lines'][1:]))}",
            f"DESCRIPTION:{icsesc(e['calendar_description'] + chr(10) + chr(10) + self.url(''))}",
            f"URL:{self.url('')}", "END:VEVENT", "END:VCALENDAR",
        ]
        return "\r\n".join(fold(l) for l in lines) + "\r\n"

    # ---------- fixed-address pages (register/, calendar/) ----------
    @staticmethod
    def redirect_page(target: str, title: str, label: str) -> str:
        t = esc(target)
        return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={t}">
<link rel="canonical" href="{t}"><title>{esc(title)}</title>
<script>location.replace({json.dumps(target).replace("</", "<\\/")});</script></head>
<body style="font-family:{F};color:{INK};padding:40px 20px;text-align:center;">
<p>Taking you there now. If nothing happens, <a href="{t}" style="color:{BLUE};font-weight:700;">{esc(label)}</a>.</p></body></html>
"""

    def register_page(self) -> str:
        """register/: forwards to the sign-up form once registration.url is set; until then a holding page."""
        r, e, v = self.d["registration"], self.d["event"], self.d["venue"]
        if r.get("url"):
            return self.redirect_page(self.track(r["url"]), "Register: " + e["calendar_title"], "continue to registration")
        logo = self.img("assets/logo-issnaf-pnw.jpg", 150, 132, "ISSNAF Pacific Northwest Chapter")
        facts = f'{esc(e["date_label"])} &middot; {esc(e["time_label"])} {esc(e["timezone_label"])}<br>{esc(v["name"])}, {esc(", ".join(v["address_lines"]))}'
        cal_btn = self.button(self.calendar_link(), "Add to Google Calendar", bg=BLUE, color="#ffffff")
        return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>{esc(r.get("holding_title", "Registration opens soon"))}: {esc(e["calendar_title"])}</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800;900&amp;display=swap" rel="stylesheet"></head>
<body style="margin:0;background:{PAGE_BG};font-family:{F};color:{INK};">
<main style="max-width:560px;margin:40px auto;background:#fff;border-radius:18px;padding:32px 28px;text-align:center;box-shadow:0 1px 3px rgba(11,27,77,.08);">
<div style="display:inline-block;">{logo}</div>
<p style="margin:18px 0 0;font-size:44px;line-height:44px;font-weight:900;letter-spacing:-1.5px;color:#0a1745;">{esc(e["title_line1"])} {self.gradient_letters(e["title_line2"])}</p>
<h1 style="margin:22px 0 8px;font-size:24px;line-height:30px;font-weight:800;">{esc(r.get("holding_title", "Registration opens soon"))}</h1>
<p style="margin:0 0 14px;font-size:16px;line-height:24px;color:#2b3350;">{esc(r.get("holding_text", ""))}</p>
<p style="margin:0 0 22px;font-size:14px;line-height:21px;color:{SLATE};">{facts}</p>
{cal_btn}
<p style="margin:16px 0 0;font-size:14px;"><a href="{esc(self.url("event.ics"))}" style="color:{BLUE};font-weight:700;">{esc(r["ics_label"])}</a> &middot; <a href="{esc(self.url(""))}" style="color:{BLUE};font-weight:700;">Event details</a></p>
</main></body></html>
"""

    def calendar_page(self) -> str:
        """calendar/: always forwards to a Google Calendar entry built from the current event.json."""
        return self.redirect_page(self.gcal_url(), "Add to calendar: " + self.d["event"]["calendar_title"], "open Google Calendar")

    def embed_page(self, sizes: dict) -> str:
        items = [
            ("email.html", "Full email, any tool", "Paste into a tool's “code your own” or “import HTML” option (Mailchimp, Brevo, Constant Contact, MailerLite, Sendinblue, Outlook). The tool adds its own unsubscribe footer."),
            ("email-mailchimp.html", "Full email, Mailchimp", "Same email with Mailchimp's unsubscribe, preferences and postal-address merge tags already in the footer."),
            ("email-fragment.html", "Block for an existing newsletter", "Only the 600 px event block. Paste it into an HTML/code block inside another newsletter."),
            ("email-update.html", "Update email, any tool", "Short follow-up for news (registration open, talk titles confirmed): your headline and intro, the current line-up, the register button and the sponsors. Edit update_email in event.json before each send."),
            ("email-update-mailchimp.html", "Update email, Mailchimp", "The same update email with Mailchimp's footer merge tags."),
        ]
        cards = "".join(
            f'<section><h2>{esc(t)}</h2><p>{esc(desc)}</p><p class="meta">{esc(f)} · {sizes.get(f, 0) / 1024:.1f} KB</p>'
            f'<p><button data-f="{esc(f)}">Copy HTML</button> <a href="{esc(self.url(f))}" target="_blank">Preview</a></p></section>'
            for f, t, desc in items)
        return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>Embed: Space Oddity newsletter</title>
<style>body{{font-family:{F};background:{PAGE_BG};color:{INK};margin:0;padding:32px 16px}}main{{max-width:720px;margin:0 auto}}
h1{{font-size:26px;margin:0 0 6px}}section{{background:#fff;border-radius:14px;padding:18px 20px;margin:16px 0;box-shadow:0 1px 3px rgba(11,27,77,.08)}}
h2{{font-size:18px;margin:0 0 6px}}p{{margin:6px 0;line-height:1.45}}.meta{{color:#6b7390;font-size:13px}}
button{{font:inherit;font-weight:700;background:{BLUE};color:#fff;border:0;border-radius:999px;padding:8px 16px;cursor:pointer}}a{{color:{BLUE};font-weight:700}}</style></head>
<body><main><h1>Space Oddity: newsletter embed</h1><p>Every image and link in these files is an absolute URL under <a href="{esc(self.url(""))}">{esc(self.url(""))}</a>, so they work in any mailing tool. Edit <code>event.json</code> in the repository to change the content; this page updates in about a minute.</p>
{cards}<p class="meta">Also: <a href="{esc(self.url("event.ics"))}">event.ics</a> · <a href="{esc(self.asset("assets/Space-Oddity-flyer.pdf"))}">printable flyer (PDF)</a></p></main>
<script>document.querySelectorAll('button[data-f]').forEach(b=>b.addEventListener('click',async()=>{{try{{const t=await (await fetch(b.dataset.f,{{cache:'no-store'}})).text();await navigator.clipboard.writeText(t);b.textContent='Copied';}}catch(e){{b.textContent='Copy failed: open Preview and view source';}}setTimeout(()=>b.textContent='Copy HTML',2500);}}));</script>
</body></html>
"""


def check_absolute(name: str, text: str, allow_merge_tags: bool) -> list[str]:
    problems = []
    for attr, val in re.findall(r'\b(src|href)="([^"]*)"', text):
        if val.startswith(("https://", "http://", "mailto:", "file://")):
            continue
        if allow_merge_tags and val.startswith("*|"):
            continue
        problems.append(f"{name}: {attr}=\"{val}\" is not an absolute URL")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", help="absolute URL the site is served from (default: site.base_url in event.json)")
    ap.add_argument("--local", action="store_true", help="use file:// URLs to preview the output on this computer")
    ap.add_argument("--out", default="site", help="output folder (default: site)")
    args = ap.parse_args()

    data = json.loads((ROOT / "event.json").read_text(encoding="utf-8"))
    out = (ROOT / args.out).resolve()
    base = out.as_uri() + "/" if args.local else (args.base_url or data["site"]["base_url"])
    b = Builder(data, base)

    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "assets", out / "assets")

    docs = {
        "index.html": b.document("web"),
        "email.html": b.document("generic"),
        "email-mailchimp.html": b.document("mailchimp"),
        "email-fragment.html": b.fragment(),
        "email-update.html": b.document("generic", kind="update"),
        "email-update-mailchimp.html": b.document("mailchimp", kind="update"),
    }
    problems = []
    for name, text in docs.items():
        problems += check_absolute(name, text, allow_merge_tags=name.endswith("mailchimp.html"))
        (out / name).write_text(text, encoding="utf-8")
    (out / "event.ics").write_text(b.ics(), encoding="utf-8", newline="")
    pages = {"register/index.html": b.register_page(), "calendar/index.html": b.calendar_page()}
    for name, text in pages.items():
        problems += check_absolute(name, text, allow_merge_tags=False)
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(text, encoding="utf-8")
    sizes = {n: len(t.encode("utf-8")) for n, t in docs.items()}
    (out / "embed.html").write_text(b.embed_page(sizes), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")

    # every referenced asset must exist
    for name, text in docs.items():
        for val in set(re.findall(r'(?:src|href)="([^"]*)"', text)):
            val = html.unescape(val)
            if val.startswith(b.base + "assets/"):
                rel = val[len(b.base):].split("?", 1)[0]
                if not (out / rel).exists():
                    problems.append(f"{name}: missing file {rel}")

    print(f"base URL: {b.base}")
    print(f"registration: {'OPEN, register/ forwards to ' + data['registration']['url'] if data['registration'].get('url') else 'pending, register/ shows the holding page'}")
    print(f"line-up as of: {b.as_of}")
    for n, s in sizes.items():
        flag = "  ⚠ over Gmail's 102 KB clipping limit" if s > GMAIL_CLIP_BYTES else ""
        print(f"{n:22s} {s / 1024:6.1f} KB{flag}")
    if problems:
        print("\nPROBLEMS:")
        print("\n".join("  - " + p for p in problems))
        return 1
    print("all src/href values are absolute; all referenced assets exist")
    return 0


if __name__ == "__main__":
    sys.exit(main())
