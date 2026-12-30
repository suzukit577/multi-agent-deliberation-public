"""Check invisible character removal and display limits for model output."""

import unittest

from utils.output_guard import clean_multiline_text, clean_text


class OutputGuardTest(unittest.TestCase):
    """Remove misleading formatting before text reaches storage or the screen."""

    def test_control_and_bidi_characters_are_removed(self) -> None:
        """Strip control characters and bidirectional overrides while preserving visible character order."""
        self.assertEqual(clean_text("前\x00半\u202e後半", 20), "前半後半")

    def test_multiline_text_preserves_paragraph_boundaries(self) -> None:
        """Preserve paragraph breaks while normalizing inline spaces and excess blank lines."""
        value = "前提  A\r\n\r\n\r\n 例外\tB"

        self.assertEqual(clean_multiline_text(value, 40), "前提 A\n\n例外 B")


if __name__ == "__main__":
    unittest.main()
