from app.modules.emails.templates import render

PAYLOAD = {
    "time": "21:00",
    "lines": "Warm-up · 6 phrases\nPresent Perfect · step 2",
    "link": "http://127.0.0.1:3000/today/",
    "change_link": "http://127.0.0.1:3000/reminder/?t=abc",
    "stop_link": "http://127.0.0.1:3000/reminder/?t=abc&stop=1",
}


def test_ac07_5_d91_the_reminder_has_text_and_html_with_the_real_plan() -> None:
    email = render("email.reminder", "minh.tran@example.com", PAYLOAD, "Working Name")

    assert email.subject == "Ten minutes tonight?"
    assert email.text == (
        "Working Name\n\nTonight's session is ready\n\nWarm-up · 6 phrases\nPresent Perfect · step 2\n\n"
        "Start: http://127.0.0.1:3000/today/\n\n"
        "You asked for a reminder at 21:00. Change the time or stop reminders.\n"
        "Change the time: http://127.0.0.1:3000/reminder/?t=abc\n"
        "Stop reminders: http://127.0.0.1:3000/reminder/?t=abc&stop=1\n"
    )
    assert "Working Name" in email.html
    assert '<a href="http://127.0.0.1:3000/reminder/?t=abc&amp;stop=1"' in email.html
    assert "Present Perfect · step 2" in email.html
    assert "minh.tran@example.com" not in email.html + email.text
