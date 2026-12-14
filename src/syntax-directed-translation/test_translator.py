import unittest
import sys
import os
from src.lexer.lexer import Lexer
from src.parser.recursive_descent import RecursiveDescentParser

sys.path.insert(0, os.path.dirname(__file__))

from translator import SyntaxDirectedTranslator


class TestSyntaxDirectedTranslator(unittest.TestCase):

    def setUp(self):
        self.translator = SyntaxDirectedTranslator()

    def test_arithmetic_expression(self):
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

        self.assertEqual(self.translator.translate(ast), [
            {"op": "ADD", "arg1": "10", "arg2": "5", "result": "t1"},
            {"op": "ASSIGN", "arg1": "t1", "arg2": None, "result": "x"}
        ])

    def test_simple_assignment(self):
        ast = {
            "type": "Assignment",
            "target": {"type": "Identifier", "name": "x"},
            "value": {"type": "Literal", "value": "20"}
        }

        self.assertEqual(self.translator.translate(ast), [
            {"op": "ASSIGN", "arg1": "20", "arg2": None, "result": "x"}
        ])

    def test_array_creation_and_access(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "VariableDeclaration",
                    "data_type": "Array",
                    "name": "numbers",
                    "initializer": {
                        "type": "ArrayLiteral",
                        "elements": [
                            {"type": "Literal", "value": "10"},
                            {"type": "Literal", "value": "20"}
                        ]
                    }
                },
                {
                    "type": "VariableDeclaration",
                    "data_type": "Integer",
                    "name": "first",
                    "initializer": {
                        "type": "IndexExpression",
                        "array": {"type": "Identifier", "name": "numbers"},
                        "index": {"type": "Literal", "value": "0"}
                    }
                }
            ]
        }

        self.assertEqual(self.translator.translate(ast), [
            {"op": "ARRAY_CREATE", "arg1": ["10", "20"], "arg2": 2, "result": "numbers"},
            {"op": "ARRAY_LOAD", "arg1": "numbers", "arg2": "0", "result": "t1"},
            {"op": "ASSIGN", "arg1": "t1", "arg2": None, "result": "first"}
        ])

    def test_stack_operations(self):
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
                        "arguments": [{"type": "Literal", "value": "10"}]
                    }
                }
            ]
        }

        self.assertEqual(self.translator.translate(ast), [
            {"op": "STACK_CREATE", "arg1": "items", "arg2": None, "result": "items"},
            {"op": "STACK_PUSH", "arg1": "items", "arg2": "10", "result": None}
        ])

    def test_if_statement(self):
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

        result = self.translator.translate(ast)

        self.assertEqual(
            [instruction["op"] for instruction in result],
            ["GT", "IF_FALSE", "ASSIGN", "GOTO", "LABEL", "ASSIGN", "LABEL"]
        )

    def test_do_while_loop(self):
        ast = {
            "type": "DoWhileStatement",
            "body": {
                "type": "Assignment",
                "target": {"type": "Identifier", "name": "x"},
                "value": {
                    "type": "BinaryExpression",
                    "operator": "-",
                    "left": {"type": "Identifier", "name": "x"},
                    "right": {"type": "Literal", "value": "1"}
                }
            },
            "condition": {
                "type": "BinaryExpression",
                "operator": ">",
                "left": {"type": "Identifier", "name": "x"},
                "right": {"type": "Literal", "value": "0"}
            }
        }

        result = self.translator.translate(ast)

        self.assertEqual(
            [instruction["op"] for instruction in result],
            ["LABEL", "SUB", "ASSIGN", "GT", "IF_FALSE", "GOTO", "LABEL"]
        )

    def test_for_loop(self):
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

        result = self.translator.translate(ast)

        self.assertEqual(
            [instruction["op"] for instruction in result],
            ["ASSIGN", "LABEL", "LT", "IF_FALSE", "ADD",
             "ASSIGN", "GOTO", "LABEL"]
        )

    def test_function_call(self):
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

        result = self.translator.translate(ast)

        self.assertEqual(
            [instruction["op"] for instruction in result],
            ["FUNCTION", "PARAM", "PARAM", "MUL", "RETURN",
             "END_FUNCTION", "ARG", "ARG", "CALL", "ASSIGN"]
        )
    def test_full_lexer_parser_translator_pipeline(self):
        source = """
        Integer x = 10 + 5;
        print(x);
        """

        tokens = Lexer(source).tokenize()
        ast = RecursiveDescentParser(tokens).parse()
        result = self.translator.translate(ast)

        self.assertEqual(result, [
            {"op": "ADD", "arg1": "10", "arg2": "5", "result": "t1"},
            {"op": "ASSIGN", "arg1": "t1", "arg2": None, "result": "x"},
            {"op": "PRINT", "arg1": "x", "arg2": None, "result": None}
        ])
    def test_array_and_stack_integration(self):
        source = """
        Array numbers = [10, 20, 30];
        Stack items;
        items.push(10);
        Integer first = numbers[0];
        """

        tokens = Lexer(source).tokenize()
        ast = RecursiveDescentParser(tokens).parse()
        result = self.translator.translate(ast)

        self.assertEqual(
            [instruction["op"] for instruction in result],
            [
                "ARRAY_CREATE",
                "STACK_CREATE",
                "STACK_PUSH",
                "ARRAY_LOAD",
                "ASSIGN"
            ]
        )
    def test_function_integration(self):
        source = """
        function Integer multiply(Integer a, Integer b) {
            return a * b;
        }

        Integer answer = multiply(4, 5);
        print(answer);
        """

        tokens = Lexer(source).tokenize()
        ast = RecursiveDescentParser(tokens).parse()
        result = self.translator.translate(ast)

        self.assertEqual(
            [instruction["op"] for instruction in result],
            [
                "FUNCTION",
                "PARAM",
                "PARAM",
                "MUL",
                "RETURN",
                "END_FUNCTION",
                "ARG",
                "ARG",
                "CALL",
                "ASSIGN",
                "PRINT"
            ]
        )
    def test_array_element_updates(self):
        source = """
        Array numbers = [10, 20, 30];
        numbers[0]++;
        numbers[1]--;
        """

        ast = RecursiveDescentParser(
            Lexer(source).tokenize()
        ).parse()

        instructions = SyntaxDirectedTranslator().translate(ast)
        operations = [item["op"] for item in instructions]

        self.assertEqual(
            operations,
            [
                "ARRAY_CREATE",
                "ARRAY_LOAD",
                "ADD",
                "ARRAY_STORE",
                "ARRAY_LOAD",
                "SUB",
                "ARRAY_STORE"
            ]
        )
    def test_member_updates(self):
        source = """
        items.size++;
        items.size--;
        """

        ast = RecursiveDescentParser(
            Lexer(source).tokenize()
        ).parse()

        instructions = SyntaxDirectedTranslator().translate(ast)
        operations = [item["op"] for item in instructions]

        self.assertEqual(
            operations,
            [
                "MEMBER_LOAD",
                "ADD",
                "MEMBER_STORE",
                "MEMBER_LOAD",
                "SUB",
                "MEMBER_STORE"
            ]
        )
    def test_logical_expressions(self):
        source = """
        print(true && false);
        print(true || false);
        """

        ast = RecursiveDescentParser(
            Lexer(source).tokenize()
        ).parse()

        instructions = SyntaxDirectedTranslator().translate(ast)
        operations = [item["op"] for item in instructions]

        self.assertEqual(
            operations,
            ["AND", "PRINT", "OR", "PRINT"]
        )

    def test_input_function(self):
        source = """
        Integer age = input();
        """

        ast = RecursiveDescentParser(
            Lexer(source).tokenize()
        ).parse()

        instructions = SyntaxDirectedTranslator().translate(ast)

        self.assertEqual(instructions[0]["op"], "INPUT")
        self.assertEqual(instructions[0]["result"], "t1")
        self.assertEqual(instructions[1]["op"], "ASSIGN")
        self.assertEqual(instructions[1]["arg1"], "t1")
        self.assertEqual(instructions[1]["result"], "age")

    def test_input_rejects_arguments(self):
        source = """
        Integer age = input(10);
        """

        ast = RecursiveDescentParser(
            Lexer(source).tokenize()
        ).parse()

        with self.assertRaises(ValueError):
            SyntaxDirectedTranslator().translate(ast)

if __name__ == "__main__":
    unittest.main()
