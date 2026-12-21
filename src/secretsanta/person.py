#!/usr/bin/env python3
"""Utility classes for Person and Pairing."""

from __future__ import annotations

import re
from typing import Collection


class EmailAddress:
    '''Descriptor class for validating e-mail addresses.'''

    private_name = '_email'
    EMAIL_RE = re.compile(r'[\w.+-]+@([\w-]+\.)+[\w-]{2,}')

    def __set_name__(self, owner, name):
        self.private_name = f'_{name}'

    def __get__(self, obj, owner=None):
        if obj is None:
            return self
        return getattr(obj, self.private_name)

    def __set__(self, obj, value):
        if hasattr(obj, self.private_name):
            raise AttributeError('email is immutable')
        if not self.validate(value):
            raise ValueError(f'{value!r} is not a valid e-mail address')
        object.__setattr__(obj, self.private_name, value)

    @classmethod
    def validate(cls, value: str) -> bool:
        return cls.EMAIL_RE.fullmatch(value) is not None


class Person:
    '''A participant in the Secret Santa exchange.'''
    __slots__ = ('_name', '_email')

    email = EmailAddress()

    def __init__(self, name: str, email: str):
        object.__setattr__(self, '_name', name)
        object.__setattr__(self, 'email', email)

    @property
    def name(self, /) -> str:
        return self._name

    def __setattr__(self, name, value, /) -> None:
        raise AttributeError('Person is immutable')

    def __delattr__(self, name, /) -> None:
        raise AttributeError('Person is immutable')

    def __repr__(self, /) -> str:
        return f'Person(name={self.name!r}, email={self.email!r})'

    def __eq__(self, other, /) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return (self.name, self.email) == (other.name, other.email)

    def __hash__(self, /) -> int:
        return hash((self.name, self.email))


class Pairing:
    '''A single giver -> receiver pairing of Secret Santa participants.'''
    __slots__ = ('_giver', '_receiver')

    def __init__(self, giver: Person, receiver: Person):
       object.__setattr__(self, '_giver', giver)
       object.__setattr__(self, '_receiver', receiver)

    @property
    def giver(self, /) -> Person:
        return self._giver

    @property
    def receiver(self, /) -> Person:
        return self._receiver

    def __setattr__(self, name, value, /) -> None:
        raise AttributeError('Pairing is immutable')

    def __delattr__(self, name, /) -> None:
        raise AttributeError('Pairing is immutable')

    def __repr__(self, /) -> str:
        return f'Pairing(giver={self.giver!r}, receiver={self.receiver!r})'

    def __eq__(self, other, /) -> bool:
        if type(other) is not type(self):
            return NotImplemented
        return (self.giver, self.receiver) == (other.giver, other.receiver)

    def __hash__(self, /) -> int:
        return hash((self.giver, self.receiver))

    def swapped(self, /) -> Pairing:
        'Return a new Pairing with the giver and receiver roles swapped.'
        return Pairing(self.receiver, self.giver)

    def is_valid(self, /, exclusions: Collection[Pairing]) -> bool:
        'Return True if the pairing is valid given the exclusions set.'
        if self.giver == self.receiver:
            return False
        elif self in exclusions:
            return False
        return True