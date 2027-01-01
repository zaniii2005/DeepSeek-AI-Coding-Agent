import json
from pathlib import Path


class QuestionBank:
    def __init__(self, path: Path):
        self.path = path
        self.questions = self.load()

    def load(self) -> list[dict]:
        if not self.path.exists():
            return []
        return json.loads(self.path.read_text(encoding="utf-8"))

    def save(self, questions: list[dict]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(questions, indent=2), encoding="utf-8")
        self.questions = questions

    def add_question(self, prompt: str, options: list[str], answer: str) -> dict:
        next_id = max((q.get("id", 0) for q in self.questions), default=0) + 1
        item = {"id": next_id, "prompt": prompt, "options": options, "answer": answer}
        self.questions.append(item)
        self.save(self.questions)
        return item


class GameSession:
    def __init__(self, questions: list[dict]):
        self.questions = list(questions)
        self.index = 0
        self.score = 0
        self.state = "Playing"

    def current_question(self) -> dict | None:
        if self.index < len(self.questions):
            return self.questions[self.index]
        return None

    def submit_answer(self, choice: str) -> bool:
        if self.state != "Playing":
            return False
        q = self.current_question()
        if not q:
            return False
        correct = choice == q["answer"]
        if correct:
            self.score += 10
        self.index += 1
        if self.index >= len(self.questions):
            self.state = "GameOver"
        return correct

    def pause(self) -> None:
        if self.state == "Playing":
            self.state = "Paused"

    def resume(self) -> None:
        if self.state == "Paused":
            self.state = "Playing"
