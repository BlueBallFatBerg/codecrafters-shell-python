from pydantic import BaseModel, Field
from typing import Optional
import os


class Completer(BaseModel):
    namespace: list[str] = Field(default=...)
    show_limit: int = Field(default=0)
    last_text: Optional[str] = Field(default=None)
    text_tab_count: int = Field(default=0)

    def complete(self, text: str, state: int):
        self._split(text, state)
        if text == "":
            return None

        hints = [item for item in self.namespace if item.startswith(text)]
        if self.show_limit > 0:
            hints = hints[:self.show_limit] if len(hints) > self.show_limit else hints
        if not hints:
            return self._bell()
        hints = sorted(hints)

        # cmp
        if len(hints) == 1:
            return self._complete(text, state, hints[0] + " ")
        common_prefix = os.path.commonprefix(hints)
        if common_prefix != text:
            return self._complete(text, state, common_prefix)

        # hint
        if self.text_tab_count == 0:
            return self._bell()
        return self._hint(text, state, hints)

    def _split(self, text, state):
        if self.last_text == text:
            self.text_tab_count += 1
        else:
            self.last_text = text
            self.text_tab_count = 0

    def _bell(self):
        """
        $ text<eos>
        >>
        $ text<eos>
        """
        print("\x07", end="", flush=True)
        return None

    def _complete(self, text, state, content):
        """
        $ text<eos>
        >>
        $ text_partial_completed<eos>
        or
        $ text_completed <eos>
        """
        if state == 0:
            return content
        return None

    def _hint(self, text, state, hints):
        """
        $ text<eos>
        >>
        $ text<eos>
        hints[0]  hints[1]  hints[2] ...
        $ text<eos>
        """
        # if state > len(hints) - 1:
        #     return None
        # return hints[state] + " "
        print("\n" + "  ".join(hints) + "\n$ " + text, end="", flush=True)
        return None


