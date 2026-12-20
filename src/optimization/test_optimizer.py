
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

    # CONSTANT FOLDING TESTS

    def test_constant_addition(self):
        instructions = [
            {"op": "ADD", "arg1": "10", "arg2": "5", "result": "t1"}
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ASSIGN")
        self.assertEqual(result[0]["arg1"], "15")
        self.assertEqual(result[0]["result"], "t1")

    def test_constant_multiplication(self):
        instructions = [
            {"op": "MUL", "arg1": "6", "arg2": "7", "result": "t1"}
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ASSIGN")
        self.assertEqual(result[0]["arg1"], "42")

    def test_constant_division(self):
        instructions = [
            {"op": "DIV", "arg1": "20", "arg2": "4", "result": "t1"}
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ASSIGN")
        self.assertEqual(result[0]["arg1"], "5")

    def test_constant_comparison(self):
        instructions = [
            {"op": "GT", "arg1": "10", "arg2": "5", "result": "t1"}
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ASSIGN")
        self.assertEqual(result[0]["arg1"], "true")

    def test_non_constant_expression_is_preserved(self):
        instructions = [
            {"op": "ADD", "arg1": "x", "arg2": "5", "result": "t1"}
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ADD")
        self.assertEqual(result[0]["arg1"], "x")

    def test_division_by_zero_is_preserved(self):
        instructions = [
            {"op": "DIV", "arg1": "10", "arg2": "0", "result": "t1"}
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "DIV")

    def test_unary_negation(self):
        instructions = [
            {"op": "NEG", "arg1": "8", "arg2": None, "result": "t1"}
        ]

        result = self.optimizer.constant_folding(instructions)

        self.assertEqual(result[0]["op"], "ASSIGN")
        self.assertEqual(result[0]["arg1"], "-8")

    def test_original_instructions_are_not_modified(self):
        instructions = [
            {"op": "ADD", "arg1": "3", "arg2": "4", "result": "t1"}
        ]

        original = [instruction.copy() for instruction in instructions]

        self.optimizer.constant_folding(instructions)

        self.assertEqual(instructions, original)

    # DEAD CODE ELIMINATION TESTS

    def test_removes_unused_assignment(self):
        instructions = [
            {"op": "ASSIGN", "arg1": "10", "arg2": None, "result": "x"}
        ]

        result = self.optimizer.dead_code_elimination(instructions)

        self.assertEqual(result, [])

    def test_removes_unused_arithmetic(self):
        instructions = [
            {"op": "ADD", "arg1": "5", "arg2": "3", "result": "t1"}
        ]

        result = self.optimizer.dead_code_elimination(instructions)

        self.assertEqual(result, [])

    def test_preserves_used_computation(self):
        instructions = [
            {"op": "ADD", "arg1": "5", "arg2": "3", "result": "t1"},
            {"op": "PRINT", "arg1": "t1", "arg2": None, "result": None},
        ]

        result = self.optimizer.dead_code_elimination(instructions)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["op"], "ADD")
        self.assertEqual(result[1]["op"], "PRINT")

    def test_removes_dead_computation_chain(self):
        instructions = [
            {"op": "ADD", "arg1": "2", "arg2": "3", "result": "t1"},
            {"op": "MUL", "arg1": "t1", "arg2": "4", "result": "t2"},
        ]

        result = self.optimizer.dead_code_elimination(instructions)

        self.assertEqual(result, [])

    def test_preserves_side_effects(self):
        instructions = [
            {"op": "PRINT", "arg1": "hello", "arg2": None, "result": None},
            {"op": "INPUT", "arg1": None, "arg2": None, "result": "user_input"},
            {"op": "CALL", "arg1": "my_function", "arg2": "0", "result": "t1"},
            {"op": "STACK_PUSH", "arg1": "5", "arg2": None, "result": None},
        ]

        result = self.optimizer.dead_code_elimination(instructions)

        self.assertEqual(len(result), 4)

    def test_preserves_control_flow(self):
        instructions = [
            {"op": "LABEL", "arg1": None, "arg2": None, "result": "L1"},
            {"op": "IF_FALSE", "arg1": "condition", "arg2": None, "result": "L2"},
            {"op": "GOTO", "arg1": None, "arg2": None, "result": "L1"},
        ]

        result = self.optimizer.dead_code_elimination(instructions)

        self.assertEqual(len(result), 3)

    def test_preserves_values_used_after_branch(self):
        instructions = [
            {"op": "ASSIGN", "arg1": "10", "arg2": None, "result": "x"},
            {"op": "IF_FALSE", "arg1": "condition", "arg2": None, "result": "L1"},
            {"op": "ASSIGN", "arg1": "20", "arg2": None, "result": "x"},
            {"op": "LABEL", "arg1": None, "arg2": None, "result": "L1"},
            {"op": "PRINT", "arg1": "x", "arg2": None, "result": None},
        ]

        result = self.optimizer.dead_code_elimination(instructions)

        self.assertEqual(len(result), 5)
        self.assertEqual(result[0]["arg1"], "10")

    def test_optimize_runs_both_passes(self):
        instructions = [
            {"op": "ADD", "arg1": "10", "arg2": "5", "result": "t1"},
            {"op": "PRINT", "arg1": "t1", "arg2": None, "result": None},
            {"op": "MUL", "arg1": "2", "arg2": "3", "result": "t2"},
        ]

        result = self.optimizer.optimize(instructions)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["op"], "ASSIGN")
        self.assertEqual(result[0]["arg1"], "15")
        self.assertEqual(result[1]["op"], "PRINT")


if __name__ == "__main__":
    unittest.main()
