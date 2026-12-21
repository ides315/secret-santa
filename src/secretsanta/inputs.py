#!/usr/bin/env python3
"""Parsing of the plain-text inputs to a Secret Santa run.

Everything here is independent of how the inputs were collected (command line,
config file, web form, ...). Functions take plain strings or paths, return
domain objects, never print, and report bad input by raising ValueError with a
message that says where the problem is.

An "entry" is a (location, text) pair. The location (e.g. "people.txt:3") is
used only in error messages.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Collection, Iterable, Iterator

from .person import Person, Pairing

Entry = tuple[str, str]

# "Alice Smith <alice@example.com>"
PERSON_RE = re.compile(r'^(?P<name>.+?)\s*<\s*(?P<email>[^<>\s]+)\s*>$')
# "Alice -> Bob" (one direction) or "Alice <-> Bob" (both directions)
EXCLUSION_RE = re.compile(r'^(?P<giver>.+?)\s*(?P<arrow><->|->)\s*(?P<receiver>.+)$')


def read_entries(path: str) -> Iterator[Entry]:
    'Yield (location, text) for each non-blank, non-comment line of a file.'
    try:
        text = Path(path).read_text(encoding='utf-8-sig')
    except OSError as exc:
        raise ValueError(f'cannot read {path}: {exc.strerror or exc}') from None
    for lineno, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if line and not line.startswith('#'):
            yield f'{path}:{lineno}', line


def parse_person(text: str, where: str = 'participant') -> Person:
    'Parse "Name <email>" into a Person.'
    match = PERSON_RE.match(text.strip())
    if match is None:
        raise ValueError(f'{where}: expected "Name <email>", got {text!r}')
    try:
        return Person(match['name'].strip(), match['email'])
    except ValueError as exc:
        raise ValueError(f'{where}: {exc}') from None


def parse_participants(entries: Iterable[Entry]) -> list[Person]:
    'Parse "Name <email>" entries; names and e-mails must each be unique.'
    participants: list[Person] = []
    names: set[str] = set()
    emails: set[str] = set()
    for where, text in entries:
        person = parse_person(text, where)
        if person.name.casefold() in names:
            raise ValueError(f'{where}: duplicate participant name {person.name!r}')
        if person.email.casefold() in emails:
            raise ValueError(f'{where}: duplicate e-mail address {person.email!r}')
        names.add(person.name.casefold())
        emails.add(person.email.casefold())
        participants.append(person)
    if len(participants) < 2:
        raise ValueError('at least two participants are required')
    return participants


def parse_exclusions(entries: Iterable[Entry],
                     participants: list[Person]) -> Collection[Pairing]:
    '''Parse "Giver -> Receiver" / "A <-> B" entries into
    Pairing objects. People are referenced by name or e-mail address, ignoring case.'''
    lookup: dict[str, Person] = {}
    for person in participants:
        lookup[person.name.casefold()] = person
        lookup[person.email.casefold()] = person

    def find(ref: str, where: str) -> Person:
        person = lookup.get(ref.strip().casefold())
        if person is None:
            raise ValueError(f'{where}: {ref.strip()!r} is not a participant')
        return person

    exclusions = set()
    for where, text in entries:
        match = EXCLUSION_RE.match(text.strip())
        if match is None:
            raise ValueError(f'{where}: expected "Giver -> Receiver" or '
                             f'"A <-> B", got {text!r}')
        giver = find(match['giver'], where)
        receiver = find(match['receiver'], where)
        bidirectional = match['arrow'] == '<->'
        if giver == receiver:
            raise ValueError(f'{where}: {giver.name!r} is excluded from themselves '
                             f'(this is already implied)')
        exclusions.add(Pairing(giver, receiver))
        if bidirectional:
            exclusions.add(Pairing(receiver, giver))
    return exclusions


def load_message_template(path: str) -> str:
    'Read an e-mail template from a UTF-8 text file.'
    try:
        return Path(path).read_text(encoding='utf-8-sig')
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f'cannot read {path}: {getattr(exc, "strerror", None) or exc}') from None