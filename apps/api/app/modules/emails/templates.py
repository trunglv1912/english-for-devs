from dataclasses import dataclass
from html import escape
from typing import Literal

from app.core.ports import Email

TemplateName = Literal[
    "email.signIn", "email.waitlist", "email.deleteConfirm", "email.deletionReminder", "email.reminder"
]
TOKEN_TEMPLATES: tuple[TemplateName, ...] = ("email.signIn", "email.deleteConfirm")


@dataclass(frozen=True)
class Content:
    subject: str
    preview: str
    heading: str
    footer: str
    body: str = ""
    button: str | None = None
    link: str | None = None
    lines: tuple[str, ...] = ()
    footer_links: tuple[tuple[str, str], ...] = ()


def _content(template: str, payload: dict[str, str], product: str) -> Content:
    match template:
        case "email.signIn":
            return Content(
                subject="Your sign-in link",
                preview="Expires in 15 minutes.",
                heading="Your sign-in link",
                button="Sign in",
                link=payload["link"],
                footer="The link works once and expires in 15 minutes. Didn't ask for it? Ignore this email.",
            )
        case "email.waitlist":
            return Content(
                subject=f"{product} is not open yet",
                preview="It's invite-only for now.",
                heading="Not open yet",
                body=f"Sign-up to {product} is by invitation for now.",
                footer="Didn't ask to sign in? Ignore this email.",
            )
        case "email.deleteConfirm":
            return Content(
                subject="Confirm account deletion",
                preview="You'll have 30 days to change your mind.",
                heading="Delete your account?",
                body="Confirm, and we delete everything in 30 days. You can cancel until then.",
                button="Delete account",
                link=payload["link"],
                footer="The link works once and expires in 15 minutes. "
                "Didn't ask for it? Ignore this email; your account stays.",
            )
        case "email.deletionReminder":
            due, days = payload["due_date"], int(payload["days_left"])
            left = "1 day left" if days == 1 else f"{days} days left"
            return Content(
                subject=f"Your account will be deleted {due}",
                preview=f"{left} to change your mind.",
                heading=left,
                body=f"On {due} we delete your messages, journal, notebook and progress. "
                "This can't be undone.",
                button="Keep my account",
                link=payload["link"],
                footer=f"Want a copy first? Download your data in Settings before {due}.",
            )
        case "email.reminder":
            lines = tuple(line for line in payload["lines"].split("\n") if line)
            return Content(
                subject="Ten minutes tonight?",
                preview=lines[0] if lines else "Tonight's session is ready.",
                heading="Tonight's session is ready",
                lines=lines,
                button="Start",
                link=payload["link"],
                footer=f"You asked for a reminder at {payload['time']}. Change the time or stop reminders.",
                footer_links=(
                    ("Change the time", payload["change_link"]),
                    ("Stop reminders", payload["stop_link"]),
                ),
            )
        case _:
            raise ValueError(f"unknown email template {template}")


def _text(content: Content, product: str) -> str:
    action = f"{content.button}: {content.link}\n\n" if content.button and content.link else ""
    body = f"{content.body}\n\n" if content.body else ""
    lines = "".join(f"{line}\n" for line in content.lines) + "\n" if content.lines else ""
    links = "".join(f"\n{label}: {link}" for label, link in content.footer_links)
    return f"{product}\n\n{content.heading}\n\n{body}{lines}{action}{content.footer}{links}\n"


def _button(content: Content) -> str:
    if not (content.button and content.link):
        return ""
    return (
        '<tr><td style="padding:8px 0 24px"><a href="'
        + escape(content.link)
        + '" style="display:inline-block;padding:12px 24px;border-radius:999px;background:#1F5AE6;'
        'color:#FFFFFF;font-weight:600;text-decoration:none">' + escape(content.button) + "</a></td></tr>"
    )


def _lines(content: Content) -> str:
    rows = "".join(f'<tr><td style="padding-bottom:4px">{escape(line)}</td></tr>' for line in content.lines)
    return (
        f'<tr><td style="padding-bottom:16px"><table role="presentation">{rows}</table></td></tr>'
        if rows
        else ""
    )


def _footer_links(content: Content) -> str:
    return "".join(
        f' <a href="{escape(link)}" style="color:#1F5AE6">{escape(label)}</a>'
        for label, link in content.footer_links
    )


def _html(content: Content, product: str) -> str:
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width"><title>'
        + escape(content.subject)
        + "</title></head>"
        '<body style="margin:0;background:#F5F7FC;color:#15173D;'
        'font-family:-apple-system,system-ui,Segoe UI,Roboto,sans-serif;font-size:15px;line-height:1.5">'
        '<div style="display:none;max-height:0;overflow:hidden">' + escape(content.preview) + "</div>"
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" '
        'style="padding:24px 16px"><table role="presentation" width="600" cellpadding="0" cellspacing="0" '
        'style="max-width:600px;width:100%;background:#FFFFFF;border:1px solid #DDE3F0;border-radius:16px;'
        'padding:32px"><tr><td style="font-weight:700;font-size:17px;padding-bottom:24px">'
        + escape(product)
        + '</td></tr><tr><td style="font-size:22px;font-weight:700;padding-bottom:8px">'
        + escape(content.heading)
        + "</td></tr>"
        + (f'<tr><td style="padding-bottom:16px">{escape(content.body)}</td></tr>' if content.body else "")
        + _lines(content)
        + _button(content)
        + '<tr><td style="font-size:13px;color:#5B6380">'
        + escape(content.footer)
        + _footer_links(content)
        + "</td></tr>"
        "</table></td></tr></table></body></html>"
    )


def render(template: str, to: str, payload: dict[str, str], product: str) -> Email:
    content = _content(template, payload, product)
    return Email(to=to, subject=content.subject, text=_text(content, product), html=_html(content, product))
