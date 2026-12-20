
"""Tests for Loop-Invariant Code Motion."""

import os
import sys
import unittest

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from optimizer import ZaraOptimizer


class TestLoopInvariantCodeMotion(unittest.TestCase):

    def setUp(self):
        self.optimizer = ZaraOptimizer()

    def make_loop(self):
        """Build a loop containing invariant and variant computations."""
        return [
            {
                "op": "ASSIGN",
                "arg1": "0",
                "arg2": None,
                "result": "i",
            },
            {
                "op": "LABEL",
                "arg1": None,
                "arg2": None,
                "result": "L1",
            },
            {
                "op": "LT",
                "arg1": "i",
                "arg2": "5",
                "result": "t1",
            },
            {
                "op": "IF_FALSE",
                "arg1": "t1",
                "arg2": None,
                "result": "L2",
            },
            {
                "op": "MUL",
                "arg1": "a",
                "arg2": "b",
                "result": "t3",
            },
            {
                "op": "ADD",
                "arg1": "i",
                "arg2": "t3",
                "result": "t4",
            },
            {
                "op": "PRINT",
                "arg1": "t4",
                "arg2": None,
                "result": None,
            },
            {
                "op": "ADD",
                "arg1": "i",
                "arg2": "1",
                "result": "t2",
            },
            {
                "op": "ASSIGN",
                "arg1": "t2",
                "arg2": None,
                "result": "i",
            },
            {
                "op": "GOTO",
                "arg1": None,
                "arg2": None,
                "result": "L1",
            },
            {
                "op": "LABEL",
                "arg1": None,
                "arg2": None,
                "result": "L2",
            },
        ]

    def test_hoists_invariant_multiplication(self):
        instructions = self.make_loop()

        optimized = self.optimizer.loop_invariant_code_motion(
            instructions
        )

        label_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "LABEL"
            and instruction["result"] == "L1"
        )

        multiplication_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "MUL"
            and instruction["result"] == "t3"
        )

        self.assertLess(multiplication_index, label_index)

    def test_does_not_hoist_condition_using_loop_variable(self):
        instructions = self.make_loop()

        optimized = self.optimizer.loop_invariant_code_motion(
            instructions
        )

        condition_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "LT"
            and instruction["result"] == "t1"
        )

        label_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "LABEL"
            and instruction["result"] == "L1"
        )

        self.assertGreater(condition_index, label_index)

    def test_does_not_hoist_increment_using_loop_variable(self):
        instructions = self.make_loop()

        optimized = self.optimizer.loop_invariant_code_motion(
            instructions
        )

        increment_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "ADD"
            and instruction["result"] == "t2"
        )

        label_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "LABEL"
            and instruction["result"] == "L1"
        )

        self.assertGreater(increment_index, label_index)

    def test_does_not_hoist_when_operand_is_modified(self):
        instructions = self.make_loop()

        instructions.insert(
            5,
            {
                "op": "MUL",
                "arg1": "i",
                "arg2": "b",
                "result": "t5",
            },
        )

        optimized = self.optimizer.loop_invariant_code_motion(
            instructions
        )

        label_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "LABEL"
            and instruction["result"] == "L1"
        )

        multiplication_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "MUL"
            and instruction["result"] == "t5"
        )

        self.assertGreater(multiplication_index, label_index)

    def test_does_not_hoist_across_function_call(self):
        instructions = self.make_loop()

        instructions.insert(
            5,
            {
                "op": "CALL",
                "arg1": "update_values",
                "arg2": "0",
                "result": "t5",
            },
        )

        optimized = self.optimizer.loop_invariant_code_motion(
            instructions
        )

        label_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "LABEL"
            and instruction["result"] == "L1"
        )

        multiplication_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "MUL"
            and instruction["result"] == "t3"
        )

        self.assertGreater(multiplication_index, label_index)

    def test_original_instructions_are_not_modified(self):
        instructions = self.make_loop()
        original = [instruction.copy() for instruction in instructions]

        self.optimizer.loop_invariant_code_motion(instructions)

        self.assertEqual(instructions, original)

    def test_optimize_runs_loop_invariant_code_motion(self):
        instructions = self.make_loop()

        optimized = self.optimizer.optimize(instructions)

        label_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "LABEL"
            and instruction["result"] == "L1"
        )

        multiplication_index = next(
            index for index, instruction in enumerate(optimized)
            if instruction["op"] == "MUL"
            and instruction["result"] == "t3"
        )

        self.assertLess(multiplication_index, label_index)


if __name__ == "__main__":
    unittest.main()
