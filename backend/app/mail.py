import smtplib
import ssl
import threading
from email.message import EmailMessage

from flask import current_app


def send_password_reset(user, link):
    app = current_app._get_current_object()
    if not app.config["SMTP_HOST"]:
        print(
            f"\n--- Password reset for {user.email} (SMTP not configured) ---\n{link}\n",
            flush=True,
        )
        return

    message = EmailMessage()
    message["Subject"] = "Reset your Spender password"
    message["From"] = app.config["SMTP_FROM"]
    message["To"] = user.email
    message.set_content(
        f"Hi {user.username},\n\n"
        "Use this link to set a new Spender password:\n\n"
        f"{link}\n\n"
        "It works once and expires in 1 hour. If you didn't ask for it, you can "
        "ignore this email.\n"
    )
    # In the background, so the response time doesn't reveal whether the account exists.
    threading.Thread(target=_deliver, args=(app, message), daemon=True).start()


def _deliver(app, message):
    config = app.config
    address = (config["SMTP_HOST"], config["SMTP_PORT"])
    try:
        context = ssl.create_default_context()
        if config["SMTP_USE_SSL"]:
            smtp = smtplib.SMTP_SSL(*address, timeout=20, context=context)
        else:
            smtp = smtplib.SMTP(*address, timeout=20)
        with smtp:
            if config["SMTP_USE_TLS"] and not config["SMTP_USE_SSL"]:
                smtp.starttls(context=context)
            if config["SMTP_USERNAME"]:
                smtp.login(config["SMTP_USERNAME"], config["SMTP_PASSWORD"])
            smtp.send_message(message)
    except Exception:
        app.logger.exception("Could not send the password reset email")
