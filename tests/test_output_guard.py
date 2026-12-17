"""LLM由来文字列の不可視文字除去と表示上限を検証する"""

import unittest

from utils.output_guard import clean_multiline_text, clean_text


class OutputGuardTest(unittest.TestCase):
    """保存・表示前の文字列正規化が視覚的な偽装を残さないことを保護する"""

    def test_control_and_bidi_characters_are_removed(self) -> None:
        """制御文字とbidi overrideを除去し、可視文字の順序を維持する"""
        self.assertEqual(clean_text("前\x00半\u202e後半", 20), "前半後半")

    def test_multiline_text_preserves_paragraph_boundaries(self) -> None:
        """背景情報の段落を残しつつ行内空白と過剰な空行を正規化する"""
        value = "前提  A\r\n\r\n\r\n 例外\tB"

        self.assertEqual(clean_multiline_text(value, 40), "前提 A\n\n例外 B")


if __name__ == "__main__":
    unittest.main()
