"""Disposable byte offsets for a single-writer, append-only experience store."""

from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path

from memory.persistent import MemoryRecord
from orchestration.attention.adaptive_focus import cues


class ConversationIndex:
    """Rebuild on open. Never persist a second source of conversation truth."""

    def __init__(self, path: Path):
        self.path = path
        self.identity = None
        self.modified = None
        self.offset = 0
        self.chats = {}
        self.threads = defaultdict(list)
        self.observations = {}
        self.outputs = {}
        self.exposures = Counter()
        self.gaps = {}

    def sync(self):
        try:
            stat = self.path.stat()
        except FileNotFoundError:
            if self.offset:
                raise ValueError("Experience journal is missing. No automatic reset.")
            return
        identity = stat.st_dev, stat.st_ino
        if self.identity is not None and (
            self.identity != identity or self.offset > stat.st_size
            or (self.offset == stat.st_size and self.modified != stat.st_mtime_ns)
        ):
            raise ValueError("Experience journal changed outside Delta. Reopen to validate it.")
        self.identity = identity
        self.modified = stat.st_mtime_ns
        if self.offset == stat.st_size:
            return
        with self.path.open("rb") as file:
            file.seek(self.offset)
            while line := file.readline():
                if not line.endswith(b"\n"):
                    raise ValueError("Incomplete experience journal entry. No automatic repair.")
                if line.strip():
                    self._index(MemoryRecord(**json.loads(line)))
                self.offset = file.tell()

    def _index(self, record):
        chat = next((tag for tag in record.tags if tag.startswith("chat:")), None)
        if not chat:
            return
        if record.kind == "observation" and record.source == "operator":
            if record.memory_id in self.observations:
                raise ValueError("Duplicate operator turn in experience journal.")
            self.chats[chat] = self.chats.pop(chat, record.text[:72])
            self.threads[chat].append(record.memory_id)
            self.observations[record.memory_id] = self.offset
        elif record.kind in {"orchestration_output", "orchestration_failure"}:
            prompt = record.metadata.get("prompt_memory_id")
            self.outputs[chat, prompt] = self.offset
            if record.source == "delta:knowledge_gap":
                question = record.metadata["prompt"]
                signature = tuple(sorted(cues(question)))
                if signature:
                    self.exposures[signature] += 1
                    self.gaps[signature] = question

    @staticmethod
    def _read(file, offset):
        file.seek(offset)
        return MemoryRecord(**json.loads(file.readline()))

    def observation(self, turn):
        self.sync()
        if turn in self.observations:
            with self.path.open("rb") as file:
                return self._read(file, self.observations[turn])
        return None

    def prior(self, thread):
        self.sync()
        if not thread:
            return []
        if thread not in self.threads:
            raise ValueError("Unknown conversation.")
        with self.path.open("rb") as file:
            return [self._read(file, self.observations[key]) for key in self.threads[thread][-3:]]

    def turns(self, thread, *, limit=None, before=""):
        self.sync()
        keys = self.threads.get(thread, ())
        end = keys.index(before) if before else len(keys)
        start = 0 if limit is None else max(0, end - limit)
        if not end:
            return [], False
        turns = []
        with self.path.open("rb") as file:
            for key in keys[start:end]:
                record = self._read(file, self.observations[key])
                turn = {"turn": key, "question": record.text, "answer": "",
                        "trace": record.metadata["context_trace"], "route": "interrupted"}
                if (thread, key) in self.outputs:
                    output = self._read(file, self.outputs[thread, key])
                    turn.update(answer=output.text, route=output.source.removeprefix("delta:"),
                                success=output.kind != "orchestration_failure")
                turns.append(turn)
        return turns, start > 0
