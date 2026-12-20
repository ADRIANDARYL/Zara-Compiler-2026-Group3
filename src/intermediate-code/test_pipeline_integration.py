
"""Integration tests for the Zara compiler's Week 7/8 pipeline."""

import os
import sys
import unittest

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.lexer.lexer import Lexer
from src.parser.recursive_descent import RecursiveDescentParser

from tac_generator import ThreeAddressCodeGenerator

OPTIMIZATION_DIR = os.path.join(
    PROJECT_ROOT, "src", "optimization"
)

if OPTIMIZATION_DIR not in sys.path:
    sys.path.insert(0, OPTIMIZATION_DIR)

from optimizer import ZaraOptimizer


class TestZaraPipelineIntegration(unittest.TestCase):

    def setUp(self):
        self.generator = ThreeAddressCodeGenerator()
        self.optimizer = ZaraOptimizer()

    def compile_source(self, source):
        """Compile Zara source into AST, TAC and optimized TAC."""

        tokens = Lexer(source).tokenize()
        ast = RecursiveDescentParser(tokens).parse()

        tac = self.generator.generate(ast)
        optimized_tac = self.optimizer.optimize(tac)

        return ast, tac, optimized_tac

    def test_complete_pipeline_with_optimizations(self):
        source = """
        Integer unused = 2 + 3;
        Integer total = 10 + 5;
        print(total);
        """

        ast, tac, optimized_tac = self.compile_source(source)

        # Confirm that the parser produced a program AST.
        self.assertEqual(ast["type"], "Program")

        # Confirm that the original TAC contains arithmetic.
        original_operations = [
            instruction["op"] for instruction in tac
        ]

        self.assertIn("ADD", original_operations)

        # Confirm that constant folding removed arithmetic operations.
        optimized_operations = [
            instruction["op"] for instruction in optimized_tac
        ]

        self.assertNotIn("ADD", optimized_operations)

        # Confirm that dead code elimination removed the unused variable.
        optimized_text = self.generator.format(optimized_tac)

        self.assertNotIn("unused", optimized_text)

        # Confirm that the calculated result is preserved and printed.
        self.assertIn("15", optimized_text)
        self.assertIn("print total", optimized_text)

    def test_pipeline_preserves_original_tac(self):
        source = """
        Integer result = 10 + 20;
        print(result);
        """

        _, tac, _ = self.compile_source(source)

        original_tac = [
            instruction.copy() for instruction in tac
        ]

        self.optimizer.optimize(tac)

        self.assertEqual(tac, original_tac)

    def test_pipeline_generates_formatted_tac(self):
        source = """
        Integer result = 4 * 5;
        print(result);
        """

        _, tac, optimized_tac = self.compile_source(source)

        original_text = self.generator.format(tac)
        optimized_text = self.generator.format(optimized_tac)

        self.assertTrue(original_text)
        self.assertTrue(optimized_text)

        self.assertIn("print result", optimized_text)
        self.assertIn("20", optimized_text)


if __name__ == "__main__":
    unittest.main()
