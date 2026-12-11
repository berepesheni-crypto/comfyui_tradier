import unittest

from nodes.example_nodes import NODE_CLASS_MAPPINGS, TextConcat, pick_path


class NodeContractTest(unittest.TestCase):
    """ComfyUI'nin her node'dan beklediği sözleşmeyi kontrol eder."""

    def test_every_node_has_required_attributes(self):
        for name, cls in NODE_CLASS_MAPPINGS.items():
            with self.subTest(node=name):
                self.assertIn("required", cls.INPUT_TYPES())
                self.assertIsInstance(cls.RETURN_TYPES, tuple)
                self.assertTrue(callable(getattr(cls(), cls.FUNCTION)))
                if hasattr(cls, "RETURN_NAMES"):
                    self.assertEqual(len(cls.RETURN_NAMES), len(cls.RETURN_TYPES))


class TextConcatTest(unittest.TestCase):
    def test_joins_and_skips_empty(self):
        self.assertEqual(TextConcat().run("a", "b", ", "), ("a, b",))
        self.assertEqual(TextConcat().run("  a ", "", " | "), ("a",))


class PickPathTest(unittest.TestCase):
    def test_nested(self):
        data = {"quotes": {"quote": [{"symbol": "AAPL", "last": 1.5}]}}
        self.assertEqual(pick_path(data, "quotes.quote.0.symbol"), "AAPL")
        self.assertIs(pick_path(data, ""), data)


if __name__ == "__main__":
    unittest.main()
