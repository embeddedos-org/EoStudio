from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any


class OperationType(Enum):
    INSERT = auto()
    DELETE = auto()
    RETAIN = auto()


@dataclass
class CRDTOperation:
    type: OperationType
    position: int
    content: str = ""
    length: int = 0
    author: str = ""
    timestamp: float = 0.0
    vector_clock: dict[str, int] = field(default_factory=dict)


class CRDTDocument:
    def __init__(self, doc_id: str) -> None:
        self.doc_id = doc_id
        self._text: list[str] = []
        self._history: list[CRDTOperation] = []
        self._vector_clock: dict[str, int] = {}
        # The text and clock before the first operation in _history.
        self._base: list[str] = []
        self._base_clock: dict[str, int] = {}

    def insert(self, position: int, text: str, author: str) -> CRDTOperation:
        self._vector_clock[author] = self._vector_clock.get(author, 0) + 1
        op = CRDTOperation(
            type=OperationType.INSERT,
            position=position,
            content=text,
            length=len(text),
            author=author,
            timestamp=time.time(),
            vector_clock=dict(self._vector_clock),
        )
        self.apply(op)
        return op

    def delete(self, position: int, length: int, author: str) -> CRDTOperation:
        self._vector_clock[author] = self._vector_clock.get(author, 0) + 1
        op = CRDTOperation(
            type=OperationType.DELETE,
            position=position,
            content="",
            length=length,
            author=author,
            timestamp=time.time(),
            vector_clock=dict(self._vector_clock),
        )
        self.apply(op)
        return op

    def apply(self, op: CRDTOperation) -> None:
        if op.type == OperationType.INSERT:
            chars = list(op.content)
            for i, ch in enumerate(chars):
                self._text.insert(op.position + i, ch)
        elif op.type == OperationType.DELETE:
            for _ in range(op.length):
                if op.position < len(self._text):
                    self._text.pop(op.position)
        self._history.append(op)

    def merge(self, remote_ops: list[CRDTOperation]) -> None:
        """Add remote operations; sites that hold the same operations get the same text.

        An operation that is already part of the document is ignored.
        """
        seen = {self._op_id(op) for op in self._history}
        for op in remote_ops:
            author, number = op_id = self._op_id(op)
            if number and (op_id in seen or number <= self._base_clock.get(author, 0)):
                continue
            seen.add(op_id)
            self._history.append(op)
            for user, count in op.vector_clock.items():
                self._vector_clock[user] = max(count, self._vector_clock.get(user, 0))
        self._text = self._replay()

    @staticmethod
    def _op_id(op: CRDTOperation) -> tuple[str, int]:
        """The author and the author's own count; 0 for an operation without a clock."""
        return op.author, op.vector_clock.get(op.author, 0)

    def _replay(self) -> list[str]:
        """Rebuild the text from every operation, in an order all sites agree on.

        A position counts the characters its author could see: those from
        operations in the operation's vector clock. Deleted characters stay in
        the list, marked with the deletes, because a concurrent operation may
        still count them.
        """
        chars: list[tuple[str, tuple[str, int] | None, list[tuple[str, int]]]] = [(ch, None, []) for ch in self._base]
        # The sum of a clock is higher than that of every clock it includes.
        ordered = sorted(self._history, key=lambda op: (sum(op.vector_clock.values()), *self._op_id(op)))
        for op in ordered:
            clock = op.vector_clock
            visible = [
                i
                for i, (_, origin, deletes) in enumerate(chars)
                if (origin is None or 0 < origin[1] <= clock.get(origin[0], 0))
                and not any(0 < number <= clock.get(author, 0) for author, number in deletes)
            ]
            position = max(0, op.position)
            if op.type == OperationType.INSERT:
                before = visible[:position]
                at = before[-1] + 1 if before else 0
                chars[at:at] = [(ch, self._op_id(op), []) for ch in op.content]
            elif op.type == OperationType.DELETE:
                for i in visible[position : position + op.length]:
                    chars[i][2].append(self._op_id(op))
        return [ch for ch, _, deletes in chars if not deletes]

    def get_text(self) -> str:
        return "".join(self._text)

    def get_history(self) -> list[CRDTOperation]:
        return list(self._history)

    def transform(self, op1: CRDTOperation, op2: CRDTOperation) -> tuple[CRDTOperation, CRDTOperation]:
        new_op1 = CRDTOperation(
            type=op1.type,
            position=op1.position,
            content=op1.content,
            length=op1.length,
            author=op1.author,
            timestamp=op1.timestamp,
            vector_clock=dict(op1.vector_clock),
        )
        new_op2 = CRDTOperation(
            type=op2.type,
            position=op2.position,
            content=op2.content,
            length=op2.length,
            author=op2.author,
            timestamp=op2.timestamp,
            vector_clock=dict(op2.vector_clock),
        )
        if op1.type == OperationType.INSERT and op2.type == OperationType.INSERT:
            if op1.position <= op2.position:
                new_op2.position += op1.length
            else:
                new_op1.position += op2.length
        elif op1.type == OperationType.INSERT and op2.type == OperationType.DELETE:
            if op1.position <= op2.position:
                new_op2.position += op1.length
            elif op1.position >= op2.position + op2.length:
                new_op1.position -= op2.length
            else:
                new_op1.position = op2.position
        elif op1.type == OperationType.DELETE and op2.type == OperationType.INSERT:
            if op2.position <= op1.position:
                new_op1.position += op2.length
            elif op2.position >= op1.position + op1.length:
                new_op2.position -= op1.length
            else:
                new_op2.position = op1.position
        elif op1.type == OperationType.DELETE and op2.type == OperationType.DELETE:
            if op1.position >= op2.position + op2.length:
                new_op1.position -= op2.length
            elif op2.position >= op1.position + op1.length:
                new_op2.position -= op1.length
            elif op1.position <= op2.position:
                overlap = min(op1.position + op1.length, op2.position + op2.length) - op2.position
                new_op1.length -= overlap
                new_op2.position = op1.position
                new_op2.length -= overlap
            else:
                overlap = min(op2.position + op2.length, op1.position + op1.length) - op1.position
                new_op2.length -= overlap
                new_op1.position = op2.position
                new_op1.length -= overlap
        return new_op1, new_op2

    def snapshot(self) -> dict:
        return {
            "doc_id": self.doc_id,
            "text": self.get_text(),
            "vector_clock": dict(self._vector_clock),
        }

    @classmethod
    def from_snapshot(cls, data: dict) -> CRDTDocument:
        doc = cls(data["doc_id"])
        doc._text = list(data["text"])
        doc._vector_clock = dict(data.get("vector_clock", {}))
        doc._base = list(doc._text)
        doc._base_clock = dict(doc._vector_clock)
        return doc
