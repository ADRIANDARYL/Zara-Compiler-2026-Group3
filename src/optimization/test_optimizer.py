
import os
import sys
import unittest

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from optimizer import ZaraOptimizer


class TestZaraOptimizer(unittest.TestCase):

    def setUp(self):
        self.optimizer = ZaraOptimizer()

    def test_constant_addition(self):
        instructions = [
            {
                "op": "ADD",
                "arg1": "10",
                "arg2": "5",
                "result": "t1",
            }
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ASSIGN")
        self.assertEqual(result[0]["arg1"], "15")
        self.assertEqual(result[0]["result"], "t1")

    def test_constant_multiplication(self):
        instructions = [
            {
                "op": "MUL",
                "arg1": "6",
                "arg2": "7",
                "result": "t1",
            }
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ASSIGN")
        self.assertEqual(result[0]["arg1"], "42")

    def test_constant_division(self):
        instructions = [
            {
                "op": "DIV",
                "arg1": "20",
                "arg2": "4",
                "result": "t1",
            }
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ASSIGN")
        self.assertEqual(result[0]["arg1"], "5")

    def test_constant_comparison(self):
        instructions = [
            {
                "op": "GT",
                "arg1": "10",
                "arg2": "5",
                "result": "t1",
            }
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ASSIGN")
        self.assertEqual(result[0]["arg1"], "true")

    def test_non_constant_expression_is_preserved(self):
        instructions = [
            {
                "op": "ADD",
                "arg1": "x",
                "arg2": "5",
                "result": "t1",
            }
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ADD")
        self.assertEqual(result[0]["arg1"], "x")

    def test_division_by_zero_is_preserved(self):
        instructions = [
            {
                "op": "DIV",
                "arg1": "10",
                "arg2": "0",
                "result": "t1",
            }
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "DIV")

    def test_unary_negation(self):
        instructions = [
            {
                "op": "NEG",
                "arg1": "8",
                "arg2": None,
                "result": "t1",
            }
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ASSIGN")
        self.assertEqual(result[0]["arg1"], "-8")

    def test_original_instructions_are_not_modified(self):
        instructions = [
            {
                "op": "ADD",
                "arg1": "3",
                "arg2": "4",
                "result": "t1",
            }
        ]

        original = [instruction.copy() for instruction in instructions]

        self.optimizer.constant_folding(instructions)

        self.assertEqual(instructions, original)


if __name__ == "__main__":
    unittest.main()
