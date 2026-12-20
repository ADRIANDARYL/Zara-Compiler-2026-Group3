
import unittest

from tac_generator import ThreeAddressCodeGenerator


class TestThreeAddressCodeGenerator(unittest.TestCase):

    def setUp(self):
        self.generator = ThreeAddressCodeGenerator()

    def test_arithmetic_tac_generation(self):
        ast = {
            "type": "VariableDeclaration",
            "data_type": "Integer",
            "name": "x",
            "initializer": {
                "type": "BinaryExpression",
                "operator": "+",
                "left": {"type": "Literal", "value": "10"},
                "right": {"type": "Literal", "value": "5"}
            }
        }

        instructions = self.generator.generate(ast)

        self.assertEqual(instructions, [
            {
                "op": "ADD",
                "arg1": "10",
                "arg2": "5",
                "result": "t1"
            },
            {
                "op": "ASSIGN",
                "arg1": "t1",
                "arg2": None,
                "result": "x"
            }
        ])

    def test_tac_formatting(self):
        instructions = [
            {
                "op": "ADD",
                "arg1": "10",
                "arg2": "5",
                "result": "t1"
            },
            {
                "op": "ASSIGN",
                "arg1": "t1",
                "arg2": None,
                "result": "x"
            }
        ]

        self.assertEqual(
            self.generator.format(instructions),
            "t1 = 10 + 5\nx = t1"
        )

    def test_invalid_ast(self):
        with self.assertRaises(ValueError):
            self.generator.generate(None)

    def test_if_else_tac_generation(self):
        ast = {
            "type": "IfStatement",
            "condition": {
                "type": "BinaryExpression",
                "operator": ">",
                "left": {"type": "Identifier", "name": "x"},
                "right": {"type": "Literal", "value": "5"}
            },
            "then_branch": {
                "type": "Assignment",
                "target": {"type": "Identifier", "name": "y"},
                "value": {"type": "Literal", "value": "1"}
            },
            "else_branch": {
                "type": "Assignment",
                "target": {"type": "Identifier", "name": "y"},
                "value": {"type": "Literal", "value": "0"}
            }
        }

        instructions = self.generator.generate(ast)

        self.assertEqual(
            [instruction["op"] for instruction in instructions],
            ["GT", "IF_FALSE", "ASSIGN", "GOTO", "LABEL", "ASSIGN", "LABEL"]
        )

    def test_for_loop_tac_generation(self):
        ast = {
            "type": "ForStatement",
            "initializer": {
                "type": "Assignment",
                "target": {"type": "Identifier", "name": "i"},
                "value": {"type": "Literal", "value": "0"}
            },
            "condition": {
                "type": "BinaryExpression",
                "operator": "<",
                "left": {"type": "Identifier", "name": "i"},
                "right": {"type": "Literal", "value": "5"}
            },
            "update": {
                "type": "UpdateStatement",
                "operator": "++",
                "target": {"type": "Identifier", "name": "i"}
            },
            "body": {
                "type": "Block",
                "statements": []
            }
        }

        instructions = self.generator.generate(ast)

        self.assertEqual(
            [instruction["op"] for instruction in instructions],
            ["ASSIGN", "LABEL", "LT", "IF_FALSE", "ADD",
             "ASSIGN", "GOTO", "LABEL"]
        )

    def test_stack_method_call_tac_generation(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "VariableDeclaration",
                    "data_type": "Stack",
                    "name": "items",
                    "initializer": None
                },
                {
                    "type": "ExpressionStatement",
                    "expression": {
                        "type": "CallExpression",
                        "callee": {
                            "type": "MemberAccess",
                            "object": {"type": "Identifier", "name": "items"},
                            "member": "push"
                        },
                        "arguments": [
                            {"type": "Literal", "value": "10"}
                        ]
                    }
                }
            ]
        }

        instructions = self.generator.generate(ast)

        self.assertEqual(
            [instruction["op"] for instruction in instructions],
            ["STACK_CREATE", "STACK_PUSH"]
        )

    def test_function_call_tac_generation(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "FunctionDeclaration",
                    "return_type": "Integer",
                    "name": "multiply",
                    "parameters": [
                        {"type": "Parameter", "name": "a", "data_type": "Integer"},
                        {"type": "Parameter", "name": "b", "data_type": "Integer"}
                    ],
                    "body": {
                        "type": "Block",
                        "statements": [
                            {
                                "type": "ReturnStatement",
                                "value": {
                                    "type": "BinaryExpression",
                                    "operator": "*",
                                    "left": {"type": "Identifier", "name": "a"},
                                    "right": {"type": "Identifier", "name": "b"}
                                }
                            }
                        ]
                    }
                },
                {
                    "type": "VariableDeclaration",
                    "data_type": "Integer",
                    "name": "result",
                    "initializer": {
                        "type": "CallExpression",
                        "callee": {"type": "Identifier", "name": "multiply"},
                        "arguments": [
                            {"type": "Literal", "value": "4"},
                            {"type": "Literal", "value": "5"}
                        ]
                    }
                }
            ]
        }

        instructions = self.generator.generate(ast)

        self.assertEqual(
            [instruction["op"] for instruction in instructions],
            [
                "FUNCTION", "PARAM", "PARAM", "MUL", "RETURN",
                "END_FUNCTION", "ARG", "ARG", "CALL", "ASSIGN"
            ]
        )


if __name__ == "__main__":
    unittest.main()
