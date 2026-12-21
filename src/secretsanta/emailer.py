#!/usr/bin/env python3
"""Email sender for Secret Santa pairing generator.
This module contains classes for sending emails to participants in a Secret Santa exchange."""

import smtplib
import ssl
from dataclasses import dataclass

from .person import Person, Pairing
from .assign import SecretSanta


@dataclass(frozen=True)
class Credentials:
    username: str
    password: str


class EmailSender:

    DEFAULT_HOST = 'smtp.gmail.com'
    DEFAULT_PORT = 587
    DEFAULT_MESSAGE = (
        'Subject: Your {year} Secret Santa Assignment\n'
        '\n'
        'Hi, {giver.name}!\n'
        'You are Secret Santa for: {receiver.name}'
    )
    TEST_MESSAGE = (
        'Hi, {giver.name}!\n'
        'This is a test email for the Secret Santa assignment system.\n'
    )

    def __init__(self, /, credentials: Credentials, *, 
                 host: str=DEFAULT_HOST, port: int=DEFAULT_PORT, message_template: str=DEFAULT_MESSAGE):
        self.session = smtplib.SMTP(host, port, timeout=30)
        #self.session.starttls()
        self.session.starttls(context=ssl.create_default_context())
        self.session.login(credentials.username, credentials.password)
        self.sender = credentials.username
        self.message_template = message_template
        return

    def __enter__(self, /):
        return self

    def __exit__(self, exc_type, exc, tb, /):
        self.session.quit()
        return

    @staticmethod
    def validate_template(template: str, participants: list[Person], year: int) -> None:
        '''Raise ValueError unless the template renders, as plain ASCII, for everyone.

        Valid placeholders: {giver.name}, {giver.email}, {receiver.name},
        {receiver.email} and {year}. Literal braces are written {{ and }}.
        Needs no connection, so it can run before any e-mail is sent.'''
        for person in participants:
            try:
                rendered = template.format(giver=person, receiver=person, year=year)
            except (KeyError, IndexError, AttributeError, ValueError) as exc:
                raise ValueError(f'the message template cannot be rendered '
                                 f'({type(exc).__name__}: {exc}). Valid placeholders are '
                                 f'{{giver.name}}, {{giver.email}}, {{receiver.name}}, '
                                 f'{{receiver.email}} and {{year}}; write {{{{ and }}}} '
                                 f'for literal braces.') from None
            if not rendered.isascii():
                raise ValueError(f'the message for {person.name!r} contains non-ASCII '
                                 f'characters, which the SMTP sender cannot encode')

    @staticmethod
    def has_subject(template: str) -> bool:
        'Return True if the template begins with a "Subject:" header line.'
        return template.lstrip().lower().startswith('subject:')

    def send_test_email(self, /, giver: Person) -> None:
        'Send a test email to the giver with a test message.'
        message = self.TEST_MESSAGE.format(giver=giver)
        self.session.sendmail(self.sender, giver.email, message)
        return

    def send_test_emails(self, /, participants: list[Person]) -> None:
        'Send test emails to all participants to verify that the email system is working.'
        for giver in participants:
            self.send_test_email(giver)
        return

    def send_email(self, /, year: int, pairing: Pairing) -> None:
        'Send an email to the giver with the receiver\'s information.'
        message = self.message_template.format(giver=pairing.giver, receiver=pairing.receiver, year=year)
        self.session.sendmail(self.sender, pairing.giver.email, message)
        return

    def send_emails(self, /, secret_santa: SecretSanta) -> None:
        'Send emails to all givers with their receiver\'s information.'
        for pairing in secret_santa:
            self.send_email(secret_santa.year, pairing)
        return