"""Pseudonymisation: real names never leave this computer.

Before anything is sent to an LLM, people's names and emails are swapped for
tokens like TALENT_07 or CONTACT_01. When the LLM answers, the tokens can be
swapped back, but only on screen, and only if "show real names" is on.

The tokens come from database ids, so TALENT_07 is always the same person.
Known limit: a first name typed alone ("Jonah") is not caught.
"""
import re

TOKEN_PATTERN = re.compile(r"\b(?:TALENT|CONTACT|EMAIL)_\d+\b")


class Pseudonymizer:
    def __init__(self, conn):
        self.token_of = {}  # "jonah wilkins" -> "TALENT_02" (lower case, to match any case)
        self.real_of = {}   # "TALENT_02" -> "Jonah Wilkins"
        for row in conn.execute("SELECT id, name FROM talents"):
            self._add(row["name"], f"TALENT_{row['id']:02d}")
        for row in conn.execute("SELECT id, name, email FROM contacts"):
            self._add(row["name"], f"CONTACT_{row['id']:02d}")
            self._add(row["email"], f"EMAIL_{row['id']:02d}")

        # One regex for all names. Longest first, so "Henri Paul Delacroix Jr."
        # wins over any shorter name inside it. (?<!\w) and (?!\w) mean "not in
        # the middle of a word".
        names = sorted(self.token_of, key=len, reverse=True)
        if names:
            self.pattern = re.compile(
                r"(?<!\w)(" + "|".join(re.escape(n) for n in names) + r")(?!\w)",
                re.IGNORECASE,
            )
        else:
            self.pattern = None

    def _add(self, real, token):
        if real:
            self.token_of[real.lower()] = token
            self.real_of[token] = real

    def mask(self, text):
        """Real names -> tokens."""
        if not text or self.pattern is None:
            return text
        return self.pattern.sub(lambda m: self.token_of[m.group(0).lower()], text)

    def unmask(self, text):
        """Tokens -> real names. Unknown tokens are left as they are."""
        if not text:
            return text
        return TOKEN_PATTERN.sub(lambda m: self.real_of.get(m.group(0), m.group(0)), text)

    def unmask_args(self, value):
        """Unmask every string inside the LLM's tool arguments (dicts, lists, strings)."""
        if isinstance(value, str):
            return self.unmask(value)
        if isinstance(value, dict):
            return {k: self.unmask_args(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self.unmask_args(v) for v in value]
        return value