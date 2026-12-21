import email
import email.parser
import imaplib
import re

from .person import Person
from .emailer import Credentials


class Verifier:
    '''Verify that the Secret Santa system worked correctly by checking that each receiver was 
    assigned to exactly one giver.'''

    IMAP_URL = 'imap.gmail.com'
    DEFAULT_PATTERN = r'You are Secret Santa for: (.+)'

    def __init__(self, /, credentials: Credentials, participants: list[Person], 
                 message_pattern: str=DEFAULT_PATTERN):
        self.connection = imaplib.IMAP4_SSL(self.IMAP_URL)
        self.connection.login(credentials.username, credentials.password)
        status, _ = self.connection.select('"[Gmail]/All Mail"')
        if status != 'OK':
            self.__exit__()
            raise RuntimeError('Could not select the Gmail All Mail mailbox.')
        self.participants = {person.name: person for person in participants}
        self.pattern = message_pattern

    def __enter__(self, /):
        return self

    def __exit__(self, exc_type, exc, tb, /):
        try:
            self.connection.close()
        finally:
            self.connection.logout()

    def find_receiver(self, giver: Person, /) -> Person:
        '''Find the email that was sent to a participant, and return the person assigned to them.'''
        status, data = self.connection.search(None, 'TO', f'"{giver.email}"')
        if status != 'OK':
            raise RuntimeError(f'IMAP search failed for {giver.email!r}.')

        message_ids = data[0].split() if data and data[0] else []
        if not message_ids:
            raise LookupError(f'No assignment email found for {giver.email!r}.')

        matches = []
        for message_id in message_ids:
            status, response = self.connection.fetch(message_id, '(INTERNALDATE BODY.PEEK[])')
            if status != 'OK':
                raise RuntimeError(f'Could not fetch email {message_id!r}.')

            fetched = None
            for item in response:
                if isinstance(item, tuple):
                    fetched = item
                    break
            if fetched is None or len(fetched) < 2 or not isinstance(fetched[1], bytes):
                raise RuntimeError(f'IMAP returned no message data for {message_id!r}.')

            received_at = imaplib.Internaldate2tuple(fetched[0])
            if received_at is None:
                raise RuntimeError(f'IMAP returned no internal date for {message_id!r}.')

            message = email.parser.BytesParser(policy=email.policy.default).parsebytes(fetched[1])
            body = message.get_body(preferencelist=('plain',))
            if body is None:
                continue

            match = re.search(self.pattern, body.get_content())
            if match is not None:
                info = {
                    'date': received_at,
                    'message_id': int(message_id),
                    'receiver_name': match.group(1).strip(),
                }
                matches.append(info)

        if not matches:
            raise LookupError(f'No assignment email found for {giver.email!r}.')
        
        matches.sort(key=lambda match: (match['date'], match['message_id']), reverse=True)
        receiver_name = matches[0]['receiver_name']
        receiver = self.participants.get(receiver_name)

        return receiver

    def verify(self, /) -> bool:
        ''' Verify the Secret Santa system worked correctly by checking that each receiver was 
            was assigned to exactly one giver. '''
        givers = list(self.participants.values())
        givers.sort(key=lambda p: p.name)
        receivers = [self.find_receiver(giver) for giver in givers]
        receivers.sort(key=lambda p: p.name)
        return givers == receivers
