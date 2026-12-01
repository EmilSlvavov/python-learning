import json
from pathlib import Path
from typing import Literal, cast

from openai.types.responses import ResponseInputParam

Role = Literal["user", "assistant"]
HISTORY_FILE = Path(__file__).parent / "demo_history.json"

class ChatMemory:
    def __init__(self, max_messages: int = 10):
        self.max_messages = max_messages
        self._messages: list[tuple[Role, str]] = []

    def __len__(self) -> int:
        return len(self._messages)

    def _trim(self) -> None:
        while len(self) > self.max_messages:
            del self._messages[0]
        while self._messages and self._messages[0][0] == "assistant":
            del self._messages[0]

    def add(self, role: Role, content: str) -> None:
        self._messages.append((role, content))
        self._trim()

    def remove_last(self) -> None:
        if self._messages:
            _ = self._messages.pop()      # or: del self._messages[-1]

    def clear(self) -> None:
        self._messages.clear()


    def to_input(self) -> ResponseInputParam:
        return [{"role": role, "content": content} for role, content in self._messages]

    def format_history(self) -> str:
        if not self._messages:
            return "(empty)"
        return "\n".join(f"{'You' if role == 'user' else 'Bot'}: {content}" for role, content in self._messages)


    def save(self, path: Path) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_input(), f, indent=2, ensure_ascii=False)
            
    def load(self, path: Path) -> None:
        self.clear()
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = cast(list[dict[str, str]], json.load(f))
            for item in data:
                role = item["role"]
                if role in ("user", "assistant"):               # narrows str -> Role (section 6)
                    self.add(role, item["content"])
        except FileNotFoundError:
            return

if __name__ == "__main__":
    m = ChatMemory(max_messages=4)
    m.add("user", "u1"); m.add("assistant", "a1"); m.add("user", "u2"); m.add("assistant", "a2")
    print(len(m))                       # 4
    m.add("user", "u3")          # 5 > 4: drops u1, then a1 is first, so it drops a1 too
    print(len(m))                       # 3
    print(m.to_input())                 #) [{'role': 'user', 'content': 'u2'}, {'role': 'assistant', 'content': 'a2'}, {'role': 'user', 'content': 'u3'}]
    m.remove_last() 
    print(len(m))      # 2)
    m.format_history()           # 'You: u2\nBot: a2'
    print(ChatMemory().format_history())  # '(empty)')
    print(ChatMemory().remove_last())     # no error)
    m.save(HISTORY_FILE)
    m2 = ChatMemory(max_messages=4)
    m2.load(HISTORY_FILE)
    print(m2.to_input() == m.to_input())  # True
    ChatMemory().load(Path("does_not_exist.json"))
    HISTORY_FILE.unlink()


