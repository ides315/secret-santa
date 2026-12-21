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


# def get_all_targets(participants):
#     ''' Get all Secret Santa giftees to make sure the system worked,
#     but sort them alphabetically so that the pairing remains unknown. '''
#     targets = []
#     for person in participants:
#         target = get_target(person, ok=True)
#         targets.append(target)
#     targets.sort()
#     return targets

# def get_target(person, *, ok):
#     ''' DANGER: Get the Secret Santa giftee for a single person.
#     DO NOT look at the output from this function directly! To prevent this 
#     happening accidentally, raises RuntimeError unless ok=True is explicitly
#     passed in as a keyword argument. '''
#     if not ok:
#         raise RuntimeError('No lookies! Access is private only!')
#     test = 'This is a test email to make sure the system is working.\r\n'
#     pattern = f'Hi, {person.name}!\r\nYou are Secret Santa for: (\\w+)\r\n'
#     for msg in get_emails(search('TO', person.email, conn)):
#         data = msg[0][1].decode()
#         if test in data:
#             # Skip the test message I sent out to everyone
#             continue
#         if not (match := re.search(pattern, data)):
#             # Skip anything unrelated, like automated setup emails from Google
#             continue
#         else:
#             target = match.group(1)
#             if person.name == 'Ryan' and target == 'Ryan':
#                 # Skip the test email I sent to myself before the group test
#                 continue
#             else:
#                 # This is the actual email with the target name
#                 break
#     return target

# def search(key, value, conn):
#     ''' Search the email account for matching messages '''
#     result, data = conn.search(None, key, '"{}"'.format(value))
#     return data

# def get_emails(result_bytes):
#     ''' Decode returned message byte IDs to actual message data '''
#     msgs = []
#     for num in result_bytes[0].split():
#         typ, data = conn.fetch(num, '(RFC822)')
#         msgs.append(data)
#     return msgs


##def get_body(msg):
##    if msg.is_multipart():
##        return get_body(msg.get_payload(0))
##    else:
##        return msg.get_payload(None, True)


# if __name__ == '__main__':

#     people = sorted(person.name for person in participants)
#     if get_all_targets(participants) != people:
#         print('Uh-oh :/ something is very wrong!', file=sys.stderr)
#     else:
#         print('Phew! Looks like everything is OK!', file=sys.stdout)
