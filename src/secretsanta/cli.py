#!/usr/bin/env python3
"""Command-line interface for the Secret Santa assignment emailer."""

from __future__ import annotations

import argparse
import getpass
import smtplib
import sys
from datetime import date

from .inputs import load_message_template, parse_exclusions, parse_participants, read_entries
from .emailer import Credentials, EmailSender
from .person import Person
from .assign import SecretSanta

EPILOG = f'''\
formats:
  participant   Name <email>             e.g. "Alice Smith <alice@example.com>"
  exclusion     Giver -> Receiver        Giver may not be assigned Receiver
                A <-> B                  neither may be assigned the other
                (people are referenced by the exact name or e-mail address
                 they were given as a participant; matching ignores case)

files:
  Participant and exclusion files hold one entry per line. Blank lines and
  lines starting with '#' are ignored. Entries from files and from the
  command line are combined.

username:
  Creating a separate utility or throwaway account is recommended over using 
  your personal email to prevent you from accidentally seeing everyone's 
  Secret Santa in your sent items mailbox. Please note that this app cannot 
  prevent you from logging into the utility account manually and spoiling  
  the holiday fun by peeking at its sent items - so don't do that.

password:
  You are prompted for the password (input is hidden) to the utility email 
  account which sends everyone their Secret Santa assignments.
  For Gmail, use an app password rather than your account password.

examples:
  %(prog)s -u santa@gmail.com -P people.txt -X rules.txt
  %(prog)s -u santa@gmail.com -p "Ann <ann@x.com>" -p "Bo <bo@x.com>" \\
           -p "Cy <cy@x.com>" -x "Ann <-> Bo" --min-cycle 3
  %(prog)s -P people.txt --dry-run
'''


def positive_int(text: str) -> int:
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f'{text!r} is not an integer') from None
    if value < 1:
        raise argparse.ArgumentTypeError('must be at least 1')
    return value


def port_number(text: str) -> int:
    value = positive_int(text)
    if value > 0xffff:
        raise argparse.ArgumentTypeError('must be between 1 and 65535')
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='secretsanta',
        description='Randomly assign Secret Santa pairings and e-mail each '
                    'giver the name of their receiver.',
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    creds = parser.add_argument_group('sender account (Gmail SMTP)')
    creds.add_argument('-u', '--username', metavar='EMAIL',
                       help='e-mail account that sends the assignments '
                            '(required unless --dry-run)')
    creds.add_argument('--smtp-host', default=EmailSender.DEFAULT_HOST, metavar='HOST',
                       help='SMTP server used to send the e-mails (default: %(default)s)')
    creds.add_argument('--smtp-port', type=port_number, default=EmailSender.DEFAULT_PORT,
                       metavar='PORT',
                       help='SMTP server port. The server must support STARTTLS, as '
                            'port 587 normally does; port 465 (implicit TLS) is not '
                            'supported (default: %(default)s)')

    people = parser.add_argument_group('participants and rules')
    people.add_argument('-p', '--participant', action='append', default=[],
                        metavar='"NAME <EMAIL>"',
                        help='add a participant; repeat for each person')
    people.add_argument('-P', '--participants-file', metavar='FILE',
                        help='read participants from FILE, one "Name <email>" per line')
    people.add_argument('-x', '--exclude', action='append', default=[],
                        metavar='"GIVER -> RECEIVER"',
                        help='forbid a pairing; use "A <-> B" to forbid both '
                             'directions; repeat as needed')
    people.add_argument('-X', '--exclusions-file', metavar='FILE',
                        help='read exclusions from FILE, one per line')
    people.add_argument('-c', '--min-cycle', type=positive_int, default=2, metavar='N',
                        help='smallest allowed gift cycle (default: %(default)s). '
                             '2 permits A<->B swaps; 3 forbids them; '
                             'a value equal to the number of participants forces '
                             'one big loop')

    run = parser.add_argument_group('run options')
    run.add_argument('-y', '--year', type=int, default=date.today().year, metavar='YEAR',
                     help='year shown in the e-mail subject (default: current year)')
    run.add_argument('-t', '--test-emails', action='store_true',
                     help='send every participant a test e-mail instead of '
                          'assignments, to verify addresses and credentials')
    run.add_argument('-m', '--message-file', metavar='FILE',
                     help='read the e-mail template from FILE instead of using the '
                          'built-in one. The first line should be "Subject: ...", '
                          'then a blank line, then the body. Placeholders: '
                          '{giver.name} {giver.email} {receiver.name} '
                          '{receiver.email} {year}. Write {{ and }} for literal '
                          'braces. Plain ASCII only.')
    run.add_argument('-n', '--dry-run', action='store_true',
                    help='generate and validate pairings, print the e-mails that would be '
                         'sent, but send nothing')
    return parser


# --------------------------------------------------------------------------
# Input parsing
# --------------------------------------------------------------------------

def gather(path: str | None, items: list[str], label: str) -> list[tuple[str, str]]:
    'Combine entries from an optional file and from repeated command-line options.'
    entries = list(read_entries(path)) if path else []
    entries.extend((f'{label} #{i}', text) for i, text in enumerate(items, start=1))
    return entries

def build_secret_santa(args: argparse.Namespace,
                       participants: list[Person]) -> SecretSanta:
    if args.min_cycle > len(participants):
        raise ValueError(f'--min-cycle {args.min_cycle} exceeds the number of '
                         f'participants ({len(participants)})')
    exclusions = parse_exclusions(
        gather(args.exclusions_file, args.exclude, '--exclude'), participants
    )
    santa = SecretSanta(args.year, participants, exclusions=exclusions, min_allowed_cycle=args.min_cycle)
    santa.generate()
    return santa


def get_credentials(args: argparse.Namespace) -> Credentials:
    return Credentials(args.username, getpass.getpass(f'Password for {args.username}: '))


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.dry_run and not args.username:
        parser.error('-u/--username is required unless --dry-run is given')

    try:
        participants = parse_participants(
            gather(args.participants_file, args.participant, '--participant'))
        template = (load_message_template(args.message_file)
                    if args.message_file else EmailSender.DEFAULT_MESSAGE)
        if args.message_file and not EmailSender.has_subject(template):
            print(f'warning: {args.message_file} does not start with a "Subject:" '
                  f'line; e-mails will be sent without a subject.', file=sys.stderr)
        if args.test_emails:
            santa = None
        else:
            EmailSender.validate_template(template, participants, args.year)
            santa = build_secret_santa(args, participants)
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))

    if args.dry_run:
        if santa is not None:
            lengths = sorted(len(cycle) for cycle in santa.cycles)
            print(f'Dry run OK: generated a valid assignment for '
                  f'{len(participants)} participants (cycle lengths: {lengths}).')
            for pairing in santa:
                message = template.format(
                    giver=pairing.giver, receiver=pairing.receiver, year=santa.year)
                print(f'\n--- To: {pairing.giver.email} ---\n{message}')
        else:
            print(f'Dry run OK: {len(participants)} participants loaded.')
            for person in participants:
                message = EmailSender.TEST_MESSAGE.format(giver=person)
                print(f'\n--- To: {person.email} ---\n{message}')
        print('\nNo e-mails were sent.')
        return 0

    sent = 0
    try:
        with EmailSender(get_credentials(args), host=args.smtp_host, port=args.smtp_port,
                         message_template=template) as sender:
            if santa is None:
                sender.send_test_emails(participants)
                print(f'Sent test e-mails to {len(participants)} participants.')
            else:
                for pairing in santa:
                    sender.send_email(santa.year, pairing)
                    sent += 1
                    print(f'[{sent}/{len(participants)}] Sent to {pairing.giver.name}')
    except smtplib.SMTPAuthenticationError as exc:
        print(f'error: the server rejected the username or password ({exc.smtp_code}). '
              f'Most providers, including Gmail, require an app password rather '
              f'than your normal password; Gmail also requires 2-Step Verification '
              f'before it will let you create one.', file=sys.stderr)
        return 1
    except (smtplib.SMTPException, OSError) as exc:
        print(f'error: e-mail failed: {exc}', file=sys.stderr)
        if santa is not None and sent:
            print(f'{sent} of {len(participants)} assignments were already sent. '
                  f'Re-running draws NEW pairings, so you will need to notify '
                  f'everyone if you start over.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
