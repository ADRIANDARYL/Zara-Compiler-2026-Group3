
"""Three-Address Code generation for the Zara compiler."""

import os
import sys

TRANSLATOR_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "syntax-directed-translation")
)

if TRANSLATOR_DIR not in sys.path:
    sys.path.insert(0, TRANSLATOR_DIR)

from translator import SyntaxDirectedTranslator


class ThreeAddressCodeGenerator:
    """Generate and format TAC from a Zara Abstract Syntax Tree."""

    OPERATOR_SYMBOLS = {
        "ADD": "+",
        "SUB": "-",
        "MUL": "*",
        "DIV": "/",
        "MOD": "%",
        "GT": ">",
        "LT": "<",
        "GTE": ">=",
        "LTE": "<=",
        "EQ": "==",
        "NEQ": "!=",
        "AND": "&&",
        "OR": "||",
    }

    def __init__(self):
        self.translator = SyntaxDirectedTranslator()

    def generate(self, ast):
        """Generate TAC instructions from a Zara AST."""
        instructions = self.translator.translate(ast)

        for index, instruction in enumerate(instructions):
            if not isinstance(instruction, dict):
                raise ValueError(
                    f"Invalid TAC instruction at position {index}."
                )

            if not isinstance(instruction.get("op"), str):
                raise ValueError(
                    f"Invalid TAC operation at position {index}."
                )

            for field in ("arg1", "arg2", "result"):
                if field not in instruction:
                    raise ValueError(
                        f"Missing '{field}' in TAC instruction {index}."
                    )

        return instructions

    def format_instruction(self, instruction):
        """Convert one TAC instruction into readable text."""
        op = instruction["op"]
        arg1 = instruction["arg1"]
        arg2 = instruction["arg2"]
        result = instruction["result"]

        if op in self.OPERATOR_SYMBOLS:
            return f"{result} = {arg1} {self.OPERATOR_SYMBOLS[op]} {arg2}"

        if op == "ASSIGN":
            return f"{result} = {arg1}"

        if op == "LABEL":
            return f"{result}:"

        if op == "GOTO":
            return f"goto {result}"

        if op == "IF_FALSE":
            return f"ifFalse {arg1} goto {result}"

        if op == "FUNCTION":
            return f"function {arg1} returns {arg2}"

        if op == "END_FUNCTION":
            return f"end function {arg1}"

        if op == "PARAM":
            return f"param {arg1}"

        if op == "ARG":
            return f"arg {arg1}"

        if op == "CALL":
            return f"{result} = call {arg1}, {arg2}"

        if op == "RETURN":
            return "return" if arg1 is None else f"return {arg1}"

        if op == "PRINT":
            return f"print {arg1}"

        if op == "INPUT":
            return f"{result} = input()"

        if op == "NEG":
            return f"{result} = -{arg1}"

        if op == "NOT":
            return f"{result} = !{arg1}"

        return (
            f"{op} {arg1}, {arg2}, {result}"
        )

    def format(self, instructions):
        """Format a complete TAC instruction list."""
        return "\n".join(
            self.format_instruction(instruction)
            for instruction in instructions
        )
