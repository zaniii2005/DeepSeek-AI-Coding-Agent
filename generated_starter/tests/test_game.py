import unittest
from desktop_game.game_logic import GameSession


class TestGameSession(unittest.TestCase):
    def test_scoring_and_game_over(self):
        qs = [
            {"id": 1, "prompt": "1/2 + 1/2", "options": ["1", "2"], "answer": "1"},
            {"id": 2, "prompt": "1/4 + 1/4", "options": ["1/2", "1"], "answer": "1/2"},
        ]
        session = GameSession(qs)
        self.assertTrue(session.submit_answer("1"))
        self.assertEqual(session.score, 10)
        session.pause()
        self.assertEqual(session.state, "Paused")
        session.resume()
        self.assertFalse(session.submit_answer("1"))
        self.assertEqual(session.state, "GameOver")


if __name__ == "__main__":
    unittest.main()
