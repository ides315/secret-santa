#!/usr/bin/env python3
"""Secret Santa pairing generator.
This module contains classes for assigning participants to a Secret Santa exchange."""

from __future__ import annotations

import math
import random
import sys
from typing import Collection, Iterator

from .person import Person, Pairing

sys.setrecursionlimit(10000)


class SecretSanta:
    '''A set of giver -> receiver pairings which define the Secret Santa exchange.'''

    MIN_ATTEMPTS = 1000
    MAX_ATTEMPTS = 250000

    def __init__(self, /, year: int, participants: list[Person], *, exclusions: Collection[Pairing]=(), min_allowed_cycle: int=2):
        self.year = year
        self.participants = participants
        self.exclusions = frozenset(exclusions)
        self.min_allowed_cycle = min_allowed_cycle
        self.pairings = None
        self.cycles = None

    def __iter__(self, /) -> Iterator[Pairing]:
        'Iterate over the Secret Santa pairings.'
        if not self.is_generated():
            raise RuntimeError('Secret Santa mapping has not been generated yet.')
        return iter(self.pairings)

    def as_dict(self, /) -> dict[Person, Person]:
        'Return the Secret Santa mapping as a dictionary of giver -> receiver.'
        if not self.is_generated():
            raise RuntimeError('Secret Santa mapping has not been generated yet.')
        return {pairing.giver: pairing.receiver for pairing in self.pairings}
    
    def is_generated(self, /) -> bool:
        'Return True if the Secret Santa pairings have been generated.'
        return self.pairings is not None

    # def allowed_receivers(self, /, giver: Person) -> set[Person]:
    #     'Return the set of allowed receivers for a given giver.'
    #     if giver not in self.participants:
    #         raise ValueError(f'{giver.name!r} is not a participant in this Secret Santa exchange.')
    #     return {p for p in self.participants if p != giver and Pairing(giver, p) not in self.exclusions}

    def allowed_receivers(self, /) -> dict[Person, set[Person]]:
        'Return the set of allowed receivers for each giver.'
        allowed = {}
        for giver in self.participants:
            allowed[giver] = {r for r in self.participants 
                              if giver != r and Pairing(giver, r) not in self.exclusions}
        return allowed

    def allowed_givers(self, /) -> dict[Person, set[Person]]:
        'Return the set of allowed givers for each receiver.'
        allowed = {}
        for receiver in self.participants:
            allowed[receiver] = {g for g in self.participants
                                 if g != receiver and Pairing(g, receiver) not in self.exclusions}
        return allowed

    def invert_exclusions(self, /) -> Collection[Pairing]:
        'Invert the giver -> receiver exclusions to return the set of excluded receiver -> giver pairings.'
        return frozenset(pairing.swapped() for pairing in self.exclusions)

    def run_graph_checks(self, /) -> None:
        '''Check the giver <-> receiver graphs, and raise an error if any participant has no feasible 
        givers or receivers. Print a warning if anyone has only one feasible giver or receiver.'''
        feasible_givers = MatchingGraphChecker(self.allowed_givers()).feasible()
        for receiver in self.participants:
            num_feasible = len(feasible_givers[receiver])
            if num_feasible == 0:
                raise RuntimeError(f'{receiver.name!r} has no feasible givers.')
            elif num_feasible == 1:
                print(f'Warning: {receiver.name!r} has only one feasible giver.')
        feasible_receivers = MatchingGraphChecker(self.allowed_receivers()).feasible()
        for giver in self.participants:
            num_feasible = len(feasible_receivers[giver])
            if num_feasible == 0:
                raise RuntimeError(f'{giver.name!r} has no feasible recipients.')
            elif num_feasible == 1:
                print(f'Warning: {giver.name!r} has only one feasible recipient.')
        return

    def generate(self, /) -> None:
        '''Randomize the Secret Santa pairings, using either rejection sampling or circular generation 
        depending on the number of participants and the minimum cycle length.'''
        self.run_graph_checks()
        if self.min_allowed_cycle > len(self.participants) / 2:
            self.generate_circular()
        else:
            self.generate_randomly()
        return

    @property
    def max_attempts(self, /) -> int:
        '''Number of random attempts after which generation gives up.

        Estimates the chance q that one attempt succeeds, then allows about 40/q attempts, which makes 
        a false failure on a feasible setup very unlikely.'''
        n = len(self.participants)
        if n < 2:
            return self.MIN_ATTEMPTS
        # All n giver->receiver pairs must avoid the excluded ordered pairs.
        excluded_fraction = len(self.exclusions) / (n * (n - 1))
        q = (1 - excluded_fraction) ** n
        if self.min_allowed_cycle <= n / 2:
            # Rejection sampling must also hit the cycle-length requirement.
            m = max(self.min_allowed_cycle, 2)
            h = sum(1 / j for j in range(1, m))
            q *= math.exp(-h)
        if q <= 0:
            return self.MAX_ATTEMPTS
        return min(self.MAX_ATTEMPTS, max(self.MIN_ATTEMPTS, math.ceil(40 / q)))

    def generate_circular(self, /) -> None:
        'Randomize the Secret Santa pairings by generating a single circular permutation.'
        givers = self.participants[:]
        for _ in range(self.max_attempts):
            random.shuffle(givers)
            receivers = givers[1:] + givers[:1]
            self.pairings = [Pairing(giver, receiver) for giver, receiver in zip(givers, receivers)]
            self.pairings.sort(key=lambda pairing: pairing.giver.name)
            self.cycles = [self.pairings[:]]
            if self.is_valid():
                return
        raise RuntimeError(f'Failed to generate a valid Secret Santa mapping after {self.max_attempts} attempts.')

    def generate_randomly(self, /) -> None:
        'Randomize the Secret Santa pairings with rejection sampling.'
        givers = self.participants
        receivers = self.participants[:]
        for _ in range(self.max_attempts):
            random.shuffle(receivers)
            self.pairings = [Pairing(giver, receiver) for giver, receiver in zip(givers, receivers)]
            self.find_cycles()
            if self.is_valid():
                return
        raise RuntimeError(f'Failed to generate a valid Secret Santa mapping after {self.max_attempts} attempts.')

    def find_cycles(self, /) -> None:
        'Partition of the contraction mapping into closed cycles.'
        pairings = {pairing.giver: pairing.receiver for pairing in self.pairings}
        self.cycles = []
        cycle = []
        while pairings:
            if cycle:
                giver = cycle[-1].receiver
                receiver = pairings.pop(giver)
            else:
                giver, receiver = pairings.popitem()
            cycle.append(Pairing(giver, receiver))
            if receiver == cycle[0].giver:
                self.cycles.append(cycle)
                cycle = []
        if cycle:
            raise RuntimeError('Unclosed cycle found in Secret Santa mapping.')
        return

    @property
    def min_cycle_length(self, /) -> int:
        'Return the length of the shortest cycle in the Secret Santa mapping.'
        if not self.is_generated():
            raise RuntimeError('Secret Santa mapping has not been generated yet.')
        return min(len(cycle) for cycle in self.cycles)

    def is_valid(self, /) -> bool:
        ''' Ensure a Secret Santa mapping satisfies the minimum cycle length
            and lacks any excluded (giver, receiver) pairings.'''
        if not self.is_generated():
            raise RuntimeError('Secret Santa mapping has not been generated yet.')
        if self.min_cycle_length < self.min_allowed_cycle:
            return False
        for pairing in self.pairings:
            if not pairing.is_valid(self.exclusions):
                return False
        return True


class MatchingGraphChecker:
    '''A checker to traverse the giver -> receiver graph and identify sets of reachable pairings.'''

    def __init__(self, /, allowed: dict[Person, set[Person]]):
        self.allowed = allowed

    @property
    def participants(self, /) -> Collection[Person]:
        return frozenset(self.allowed)

    def _find_valid_assignment(self, /) -> dict[Person, Person] | None:
        '''Find the receiver for each giver in one valid assignment, or return None 
        if no valid assignment exists.'''
        giver_holding = {}                            # receiver -> giver currently assigned to them

        def try_to_place(giver: Person, receivers_tried: set[Person]) -> bool:
            'Give this giver a receiver, bumping the current holder to another one if needed.'
            for receiver in self.allowed[giver]:
                if receiver not in receivers_tried:
                    receivers_tried.add(receiver)
                    if giver_holding.get(receiver) is None or try_to_place(giver_holding[receiver], receivers_tried):
                        giver_holding[receiver] = giver
                        return True
            return False

        for giver in self.participants:
            if not try_to_place(giver, set()):
                return None

        receiver_for_giver = {giver: receiver for receiver, giver in giver_holding.items()}
        return receiver_for_giver

    def _strongly_connected_components(self, successors: dict[Person, Collection[Person]], /) -> dict[Person, int]:
        'Kosaraju: returns {node: component id}; nodes share an id iff each can reach the other.'
        finish_order = []
        visited = set()

        def visit_forward(node: Person) -> None:
            visited.add(node)
            for successor in successors[node]:
                if successor not in visited:
                    visit_forward(successor)
            finish_order.append(node)

        for node in self.participants:
            if node not in visited:
                visit_forward(node)

        predecessors = {node: set() for node in self.participants}
        for node in self.participants:
            for successor in successors[node]:
                predecessors[successor].add(node)

        component_of = {}

        def assign_component(node: Person, component_id: int) -> None:
            component_of[node] = component_id
            for predecessor in predecessors[node]:
                if predecessor not in component_of:
                    assign_component(predecessor, component_id)

        next_component_id = 0
        for node in reversed(finish_order):
            if node not in component_of:
                assign_component(node, next_component_id)
                next_component_id += 1
        return component_of

    def feasible(self, /) -> dict[Person, Collection[Person]] | None:
        '''None if no valid assignment exists; otherwise 
        {giver: set of receivers that occur in at least one valid assignment}.'''
        assignment = self._find_valid_assignment()                        # one valid assignment
        if assignment is None:
            return None
        giver_of_receiver = {receiver: giver for giver, receiver in assignment.items()}
        # giver -> every giver whose receiver this giver could take over
        could_displace = {giver: {giver_of_receiver[receiver]
                                  for receiver in self.allowed[giver]
                                  if receiver != assignment[giver]}
                          for giver in self.participants}
        component_of = self._strongly_connected_components(could_displace)
        feasible_sets = {}
        for giver in self.participants:
            feasible_sets[giver] = {assignment[giver]}
            for receiver in self.allowed[giver]:
                if component_of[giver] == component_of[giver_of_receiver[receiver]]:
                    feasible_sets[giver].add(receiver)
        return feasible_sets