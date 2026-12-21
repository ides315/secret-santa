# Secret Santa

Secret Santa is a Python command-line tool that creates random, valid
giver-to-recipient assignments and sends them by email. It supports
participation and exclusion files, minimum gift-cycle lengths, test emails,
custom SMTP settings, and custom email templates.

## Requirements

- Python 3.10 or newer
- An SMTP account that supports STARTTLS (Gmail is the default provider)
- Internet access to the SMTP server

The project has no third-party runtime dependencies.

## Installation

Clone or download the project, then install it from the repository root:

```powershell
python -m pip install .
```

For development, install it in editable mode:

```powershell
python -m pip install -e .
```

This installs the `secretsanta` command.

## Quick start

Prepare a participants file:

```text
# people.txt
Alice Smith <alice.smith@example.com>
Bob Johnson <bob.johnson@example.com>
Carol Williams <carol.williams@example.com>
David Brown <david.brown@example.com>
```

Test assignment generation and print results to console without sending email:

```powershell
secretsanta --dry-run --participants-file people.txt
```

Note that test assignments printed to the console from a test run will differ 
from the emailed assignments of a later real run.

Send assignments using a Gmail or other STARTTLS SMTP account:

```powershell
secretsanta --username santa@example.com --participants-file people.txt
```

The password is requested interactively and hidden as it is typed.

This app uses a **bring your own account** approach: you provide an SMTP
sender account, and the app sends email on your behalf. It does not provide
email hosting or credentials of its own.

For Gmail, use an app password rather than the account password. Two-Step
Verification must be enabled before Gmail allows creation of an app password.
Using a separate utility email account is recommended so Secret Santa messages
do not appear in your personal sent-mail history.

## Participants

Each participant must be written on one line in this format:

```text
Name <email@example.com>
```

Names and email addresses must be unique. Blank lines and lines beginning with
`#` are ignored.

Participants can be supplied with a file, command-line options, or both:

```powershell
secretsanta --dry-run `
  --participants-file people.txt `
  --participant "Eve <eve@example.com>"
```

The repeated `--participant` (`-p`) option may be used for each additional
person.

## Exclusions

Exclusion files contain one rule per line:

```text
# Nobody can receive themselves, including without an explicit rule.
Alice Smith -> Bob Johnson
Carol Williams <-> David Brown
```

`Giver -> Receiver` forbids one direction.
`A <-> B` forbids assignments in both directions.

People in exclusion rules are matched by exact name or email address, ignoring
case. Blank lines and lines beginning with `#` are ignored.

Exclusions can come from a file and command-line options together:

```powershell
secretsanta --dry-run `
  --participants-file people.txt `
  --exclusions-file exclusions.txt `
  --exclude "Alice Smith -> Bob Johnson"
```

## Minimum cycle length

A cycle is a chain of gift exchanges that eventually returns to the starting
participant. For example, Alice gives to Bob and Bob gives to Alice is a 
two-person cycle. Alice gives to Bob, Bob gives to Carol, and Carol gives to 
Alice is a three-person cycle.

Use `--min-cycle` (`-c`) to control the smallest allowed gift cycle:

```powershell
secretsanta --dry-run --participants-file people.txt --min-cycle 3
```

- The default is `2`, which allows two-person swaps.
- `3` prevents two-person swaps.
- A value equal to the number of participants forces every person into one
  single cycle.
- The value cannot exceed the number of participants.

The assignment generator rejects random mappings until a valid one is found
and reports an error if a participant or the selected restrictions make a valid
assignment impossible.

## Test emails

Before sending real assignments, verify the SMTP account and participant
addresses:

```powershell
secretsanta --username santa@example.com `
  --participants-file people.txt `
  --test-emails
```

Test mode sends a standard test message to every participant instead of
assignment emails. It can also be previewed without sending email:

```powershell
secretsanta --dry-run --participants-file people.txt --test-emails
```

## Custom email messages

Create a UTF-8 template file with a subject header, a blank line, and the
message body. For example:

```text
Subject: {year} Secret Santa Assignment

Hello {giver.name},

Your Secret Santa recipient is {receiver.name} ({receiver.email}).

Happy gifting!
```

Use it with:

```powershell
secretsanta --username santa@example.com `
  --participants-file people.txt `
  --message-file message.txt
```

Available placeholders are:

- `{giver.name}`
- `{giver.email}`
- `{receiver.name}`
- `{receiver.email}`
- `{year}`

Write `{{` and `}}` for literal braces. Templates must use plain ASCII
characters and are validated before sending.

If a template does not begin with `Subject:`, the sender issues a warning and
sends the emails without a subject header.

If no custom message is supplied, the app sends a default Secret Santa
message.

## SMTP configuration

The default SMTP host is `smtp.gmail.com` and the default port is `587`.

To use another STARTTLS server:

```powershell
secretsanta --username santa@example.com `
  --smtp-host smtp.example.com `
  --smtp-port 587 `
  --participants-file people.txt
```

Port 465 with implicit TLS is not supported. The SMTP server must support
STARTTLS.

## Command-line options

Run the following for complete built-in help:

```powershell
secretsanta --help
```

Most-used options:

| Option | Purpose |
| --- | --- |
| `-u`, `--username EMAIL` | SMTP sender account |
| `-P`, `--participants-file FILE` | Load participants from a file |
| `-p`, `--participant "NAME <EMAIL>"` | Add a participant; repeat as needed |
| `-X`, `--exclusions-file FILE` | Load exclusion rules from a file |
| `-x`, `--exclude "GIVER -> RECEIVER"` | Add an exclusion; repeat as needed |
| `-c`, `--min-cycle N` | Set the minimum gift-cycle length |
| `-m`, `--message-file FILE` | Use a custom email template |
| `-y`, `--year YEAR` | Set the year used in subjects and templates |
| `--test-emails` | Send test emails instead of assignments |
| `-n`, `--dry-run` | Generate assignments and print them without sending |
| `--smtp-host HOST` | Set the STARTTLS SMTP host |
| `--smtp-port PORT` | Set the STARTTLS SMTP port |

## Running as a Python module

The package can also be run through Python:

```powershell
python -m secretsanta --dry-run --participants-file people.txt
```

## Development

Run the project locally with an editable install:

```powershell
python -m pip install -e .
```

The repository includes example participant, exclusion, and message files under
`tests/`. For example:

```powershell
secretsanta --dry-run `
  --participants-file tests/test1/participants.txt `
  --exclusions-file tests/test1/exclusions.txt `
  --message-file tests/message.txt
```
