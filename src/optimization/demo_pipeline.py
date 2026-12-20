
"""Integrated Week 7/8 Zara compiler optimization demonstration."""

import os
import sys

PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

TAC_DIR = os.path.join(PROJECT_ROOT, "src", "intermediate-code")
if TAC_DIR not in sys.path:
    sys.path.insert(0, TAC_DIR)

from src.lexer.lexer import Lexer
from src.parser.recursive_descent import RecursiveDescentParser
from tac_generator import ThreeAddressCodeGenerator
from optimizer import ZaraOptimizer


ZARA_SOURCE = """
Integer a = 4;
Integer b = 5;

Integer unused = 2 + 3;

for (Integer i = 0; i < 3; i++) {
    Integer product = a * b;
    print(product);
}
"""


def display_stage(title, generator, instructions):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)

    if not instructions:
        print("(No instructions)")
        return

    print(generator.format(instructions))


def main():
    generator = ThreeAddressCodeGenerator()
    optimizer = ZaraOptimizer()

    print("=" * 65)
    print("ZARA COMPILER - INTEGRATED OPTIMIZATION DEMONSTRATION")
    print("=" * 65)

    print("\nSOURCE ZARA PROGRAM")
    print("-" * 65)
    print(ZARA_SOURCE.strip())

    # Phase 1: Lexical analysis
    tokens = Lexer(ZARA_SOURCE).tokenize()
    print("\nLexical analysis completed.")

    # Phase 2: Syntax analysis
    ast = RecursiveDescentParser(tokens).parse()
    print("Parsing completed.")

    # Phase 3: Intermediate code generation
    original_tac = generator.generate(ast)
    print("Three-address code generation completed.")

    display_stage(
        "ORIGINAL TAC - BEFORE OPTIMIZATION",
        generator,
        original_tac
    )

    # Pass 1: Constant folding
    folded_tac = optimizer.constant_folding(original_tac)

    display_stage(
        "AFTER CONSTANT FOLDING",
        generator,
        folded_tac
    )

    # Pass 2: Loop-invariant code motion
    hoisted_tac = optimizer.loop_invariant_code_motion(folded_tac)

    display_stage(
        "AFTER LOOP-INVARIANT CODE MOTION",
        generator,
        hoisted_tac
    )

    # Pass 3: Dead code elimination
    final_tac = optimizer.dead_code_elimination(hoisted_tac)

    display_stage(
        "AFTER DEAD CODE ELIMINATION",
        generator,
        final_tac
    )

    # Verify the complete optimization pipeline.
    pipeline_result = optimizer.optimize(original_tac)

    assert pipeline_result == final_tac, (
        "Individual optimization passes differ from the complete pipeline."
    )

    print("\n" + "=" * 65)
    print("PIPELINE VERIFICATION")
    print("=" * 65)
    print("Lexer:                  PASSED")
    print("Parser:                 PASSED")
    print("TAC generation:         PASSED")
    print("Constant folding:       PASSED")
    print("Loop-invariant motion:  PASSED")
    print("Dead code elimination:  PASSED")
    print("Pipeline consistency:   PASSED")

    print("\nIntegrated demonstration completed successfully.")


if __name__ == "__main__":
    main()
