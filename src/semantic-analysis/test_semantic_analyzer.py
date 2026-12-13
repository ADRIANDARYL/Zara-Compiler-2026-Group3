
import importlib.util
import sys
import unittest
from pathlib import Path


# Locate the existing symbol table and semantic analyzer.
SRC_DIR = Path(__file__).resolve().parents[1]
SYMBOL_TABLE_PATH = SRC_DIR / "symbol-table" / "symbol_table.py"
ANALYZER_PATH = Path(__file__).parent / "semantic_analyzer.py"


def load_module(module_name, file_path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


symbol_module = load_module("symbol_table", SYMBOL_TABLE_PATH)
analyzer_module = load_module("semantic_analyzer", ANALYZER_PATH)

SymbolTable = symbol_module.SymbolTable
SemanticAnalyzer = analyzer_module.SemanticAnalyzer


class TestSemanticAnalyzer(unittest.TestCase):

    def setUp(self):
        self.symbol_table = SymbolTable()
        self.analyzer = SemanticAnalyzer(self.symbol_table)

    def literal(self, data_type, value):
        return {
            "type": "Literal",
            "data_type": data_type,
            "value": value
        }

    def identifier(self, name):
        return {
            "type": "Identifier",
            "name": name
        }

    def make_function(self, name="calculate", return_type="Integer",
                      parameters=None, body_statements=None):
        if parameters is None:
            parameters = []

        if body_statements is None:
            body_statements = []

        return {
            "type": "FunctionDeclaration",
            "name": name,
            "return_type": return_type,
            "parameters": parameters,
            "body": {
                "type": "Block",
                "statements": body_statements
            }
        }

    # --------------------------------------------------
    # VARIABLE DECLARATION AND ASSIGNMENT
    # --------------------------------------------------

    def test_valid_integer_declaration(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "VariableDeclaration",
                    "data_type": "Integer",
                    "name": "age",
                    "initializer": self.literal("INTEGER_LITERAL", "19")
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertEqual(errors, [])
        self.assertEqual(self.symbol_table.search("age").value, 19)

    def test_incompatible_assignment(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "VariableDeclaration",
                    "data_type": "Integer",
                    "name": "age",
                    "initializer": None
                },
                {
                    "type": "Assignment",
                    "target": self.identifier("age"),
                    "value": self.literal("STRING_LITERAL", '"Hello"')
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertTrue(any("Cannot assign" in error for error in errors))

    def test_undeclared_variable(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "Assignment",
                    "target": self.identifier("unknown"),
                    "value": self.literal("INTEGER_LITERAL", "10")
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertTrue(any("unknown" in error for error in errors))

    def test_arithmetic_expression(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "VariableDeclaration",
                    "data_type": "Integer",
                    "name": "total",
                    "initializer": {
                        "type": "BinaryExpression",
                        "operator": "+",
                        "left": self.literal("INTEGER_LITERAL", "10"),
                        "right": self.literal("INTEGER_LITERAL", "5")
                    }
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertEqual(errors, [])
        self.assertEqual(self.symbol_table.search("total").value, 15)

    def test_duplicate_variable_declaration(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "VariableDeclaration",
                    "data_type": "Integer",
                    "name": "age",
                    "initializer": None
                },
                {
                    "type": "VariableDeclaration",
                    "data_type": "Integer",
                    "name": "age",
                    "initializer": None
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertTrue(
            any("already declared" in error for error in errors)
        )

    # --------------------------------------------------
    # SCOPE MANAGEMENT
    # --------------------------------------------------

    def test_block_variable_not_accessible_outside(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "Block",
                    "statements": [
                        {
                            "type": "VariableDeclaration",
                            "data_type": "Integer",
                            "name": "score",
                            "initializer": None
                        }
                    ]
                },
                {
                    "type": "PrintStatement",
                    "arguments": [self.identifier("score")]
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertTrue(any("score" in error for error in errors))

    def test_outer_variable_accessible_inside_block(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "VariableDeclaration",
                    "data_type": "Integer",
                    "name": "age",
                    "initializer": None
                },
                {
                    "type": "Block",
                    "statements": [
                        {
                            "type": "Assignment",
                            "target": self.identifier("age"),
                            "value": self.literal("INTEGER_LITERAL", "20")
                        }
                    ]
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertEqual(errors, [])
        self.assertEqual(self.symbol_table.search("age").value, 20)

    # --------------------------------------------------
    # IF-ELSE VALIDATION
    # --------------------------------------------------

    def test_valid_if_condition(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "IfStatement",
                    "condition": self.literal("BOOLEAN_LITERAL", "true"),
                    "then_branch": {
                        "type": "Block",
                        "statements": []
                    },
                    "else_branch": None
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertEqual(errors, [])

    def test_invalid_if_condition(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "IfStatement",
                    "condition": self.literal("INTEGER_LITERAL", "10"),
                    "then_branch": {
                        "type": "Block",
                        "statements": []
                    },
                    "else_branch": None
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertTrue(
            any("If condition must evaluate to Boolean" in error
                for error in errors)
        )

    # --------------------------------------------------
    # FOR LOOP VALIDATION
    # --------------------------------------------------

    def make_for_loop(self, condition):
        return {
            "type": "ForStatement",
            "initializer": {
                "type": "VariableDeclaration",
                "data_type": "Integer",
                "name": "i",
                "initializer": self.literal("INTEGER_LITERAL", "0")
            },
            "condition": condition,
            "update": {
                "type": "UpdateStatement",
                "operator": "++",
                "target": self.identifier("i")
            },
            "body": {
                "type": "Block",
                "statements": []
            }
        }

    def test_valid_for_loop(self):
        condition = {
            "type": "BinaryExpression",
            "operator": "<",
            "left": self.identifier("i"),
            "right": self.literal("INTEGER_LITERAL", "5")
        }

        ast = {
            "type": "Program",
            "statements": [self.make_for_loop(condition)]
        }

        errors = self.analyzer.analyze(ast)

        self.assertEqual(errors, [])

    def test_invalid_for_loop_condition(self):
        ast = {
            "type": "Program",
            "statements": [
                self.make_for_loop(
                    self.literal("INTEGER_LITERAL", "10")
                )
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertTrue(
            any("For loop condition must evaluate to Boolean" in error
                for error in errors)
        )

    def test_undeclared_variable_in_for_condition(self):
        ast = {
            "type": "Program",
            "statements": [
                self.make_for_loop(self.identifier("unknown"))
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertTrue(any("unknown" in error for error in errors))

    def test_for_loop_variable_scope(self):
        ast = {
            "type": "Program",
            "statements": [
                self.make_for_loop(
                    self.literal("BOOLEAN_LITERAL", "true")
                ),
                {
                    "type": "PrintStatement",
                    "arguments": [self.identifier("i")]
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertTrue(any("i" in error for error in errors))

    # --------------------------------------------------
    # DO-WHILE LOOP VALIDATION
    # --------------------------------------------------

    def make_do_while(self, condition):
        return {
            "type": "DoWhileStatement",
            "body": {
                "type": "Block",
                "statements": []
            },
            "condition": condition
        }

    def test_valid_do_while_condition(self):
        ast = {
            "type": "Program",
            "statements": [
                self.make_do_while(
                    self.literal("BOOLEAN_LITERAL", "true")
                )
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertEqual(errors, [])

    def test_invalid_do_while_condition(self):
        ast = {
            "type": "Program",
            "statements": [
                self.make_do_while(
                    self.literal("INTEGER_LITERAL", "10")
                )
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertTrue(
            any("Do-while condition must evaluate to Boolean" in error
                for error in errors)
        )

    # --------------------------------------------------
    # FUNCTION DECLARATION AND PARAMETER VALIDATION
    # --------------------------------------------------

    def test_function_parameter_scope(self):
        function = self.make_function(
            parameters=[
                {
                    "type": "Parameter",
                    "name": "value",
                    "data_type": "Integer"
                }
            ],
            body_statements=[
                {
                    "type": "ExpressionStatement",
                    "expression": self.identifier("value")
                }
            ]
        )

        ast = {
            "type": "Program",
            "statements": [
                function,
                {
                    "type": "ExpressionStatement",
                    "expression": self.identifier("value")
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertTrue(
            any("value" in error and "not declared" in error
                for error in errors)
        )

    def test_valid_function_return(self):
        function = self.make_function(
            body_statements=[
                {
                    "type": "ReturnStatement",
                    "value": self.literal("INTEGER_LITERAL", "10")
                }
            ]
        )

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [function]
        })

        self.assertEqual(errors, [])

    def test_invalid_function_return_type(self):
        function = self.make_function(
            body_statements=[
                {
                    "type": "ReturnStatement",
                    "value": self.literal("STRING_LITERAL", '"hello"')
                }
            ]
        )

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [function]
        })

        self.assertTrue(
            any("must return Integer" in error for error in errors)
        )

    def test_return_outside_function(self):
        ast = {
            "type": "Program",
            "statements": [
                {
                    "type": "ReturnStatement",
                    "value": self.literal("INTEGER_LITERAL", "10")
                }
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertTrue(
            any("outside a function" in error for error in errors)
        )

    def test_function_missing_return(self):
        function = self.make_function()

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [function]
        })

        self.assertTrue(
            any("must contain a return statement" in error
                for error in errors)
        )

    def test_valid_function_call(self):
        function = self.make_function(
            parameters=[
                {
                    "type": "Parameter",
                    "name": "value",
                    "data_type": "Integer"
                }
            ],
            body_statements=[
                {
                    "type": "ReturnStatement",
                    "value": self.identifier("value")
                }
            ]
        )

        call = {
            "type": "ExpressionStatement",
            "expression": {
                "type": "CallExpression",
                "callee": self.identifier("calculate"),
                "arguments": [
                    self.literal("INTEGER_LITERAL", "5")
                ]
            }
        }

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [function, call]
        })

        self.assertEqual(errors, [])

    def test_undeclared_function_call(self):
        call = {
            "type": "ExpressionStatement",
            "expression": {
                "type": "CallExpression",
                "callee": self.identifier("unknown_function"),
                "arguments": []
            }
        }

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [call]
        })

        self.assertTrue(
            any("not declared" in error for error in errors)
        )

    # --------------------------------------------------
    # ADDITIONAL FUNCTION VALIDATION
    # --------------------------------------------------

    def test_duplicate_function_declaration(self):
        first = self.make_function(
            body_statements=[
                {
                    "type": "ReturnStatement",
                    "value": self.literal("INTEGER_LITERAL", "1")
                }
            ]
        )

        second = self.make_function(
            body_statements=[
                {
                    "type": "ReturnStatement",
                    "value": self.literal("INTEGER_LITERAL", "2")
                }
            ]
        )

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [first, second]
        })

        self.assertTrue(
            any("already declared" in error for error in errors)
        )

    def test_duplicate_function_parameters(self):
        function = self.make_function(
            parameters=[
                {
                    "type": "Parameter",
                    "name": "value",
                    "data_type": "Integer"
                },
                {
                    "type": "Parameter",
                    "name": "value",
                    "data_type": "Float"
                }
            ],
            body_statements=[
                {
                    "type": "ReturnStatement",
                    "value": self.literal("INTEGER_LITERAL", "1")
                }
            ]
        )

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [function]
        })

        self.assertTrue(
            any("Duplicate parameter" in error for error in errors)
        )

    def test_function_call_wrong_argument_count(self):
        function = self.make_function(
            parameters=[
                {
                    "type": "Parameter",
                    "name": "value",
                    "data_type": "Integer"
                }
            ],
            body_statements=[
                {
                    "type": "ReturnStatement",
                    "value": self.identifier("value")
                }
            ]
        )

        call = {
            "type": "ExpressionStatement",
            "expression": {
                "type": "CallExpression",
                "callee": self.identifier("calculate"),
                "arguments": []
            }
        }

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [function, call]
        })

        self.assertTrue(
            any("expects 1 arguments, but got 0" in error
                for error in errors)
        )

    def test_function_call_wrong_argument_type(self):
        function = self.make_function(
            parameters=[
                {
                    "type": "Parameter",
                    "name": "value",
                    "data_type": "Integer"
                }
            ],
            body_statements=[
                {
                    "type": "ReturnStatement",
                    "value": self.identifier("value")
                }
            ]
        )

        call = {
            "type": "ExpressionStatement",
            "expression": {
                "type": "CallExpression",
                "callee": self.identifier("calculate"),
                "arguments": [
                    self.literal("STRING_LITERAL", '"hello"')
                ]
            }
        }

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [function, call]
        })

        self.assertTrue(
            any("must be Integer" in error for error in errors)
        )


if __name__ == "__main__":
    unittest.main()
