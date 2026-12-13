
import importlib.util
import sys
import unittest
from pathlib import Path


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

    def array_literal(self, elements):
        return {
            "type": "ArrayLiteral",
            "elements": elements
        }

    def index_expression(self, name, index):
        return {
            "type": "IndexExpression",
            "array": self.identifier(name),
            "index": index
        }

    def call(self, name, member=None, arguments=None):
        if arguments is None:
            arguments = []

        if member is None:
            callee = self.identifier(name)
        else:
            callee = {
                "type": "MemberAccess",
                "object": self.identifier(name),
                "member": member
            }

        return {
            "type": "CallExpression",
            "callee": callee,
            "arguments": arguments
        }

    def declaration(self, data_type, name, initializer=None):
        return {
            "type": "VariableDeclaration",
            "data_type": data_type,
            "name": name,
            "initializer": initializer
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
                self.declaration(
                    "Integer", "age",
                    self.literal("INTEGER_LITERAL", "19")
                )
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertEqual(errors, [])
        self.assertEqual(self.symbol_table.search("age").value, 19)

    def test_incompatible_assignment(self):
        ast = {
            "type": "Program",
            "statements": [
                self.declaration("Integer", "age"),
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
                self.declaration(
                    "Integer", "total",
                    {
                        "type": "BinaryExpression",
                        "operator": "+",
                        "left": self.literal("INTEGER_LITERAL", "10"),
                        "right": self.literal("INTEGER_LITERAL", "5")
                    }
                )
            ]
        }

        errors = self.analyzer.analyze(ast)

        self.assertEqual(errors, [])
        self.assertEqual(self.symbol_table.search("total").value, 15)

    def test_duplicate_variable_declaration(self):
        ast = {
            "type": "Program",
            "statements": [
                self.declaration("Integer", "age"),
                self.declaration("Integer", "age")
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
                        self.declaration("Integer", "score")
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
                self.declaration("Integer", "age"),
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

        self.assertEqual(self.analyzer.analyze(ast), [])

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
            "initializer": self.declaration(
                "Integer", "i",
                self.literal("INTEGER_LITERAL", "0")
            ),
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

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [self.make_for_loop(condition)]
        })

        self.assertEqual(errors, [])

    def test_invalid_for_loop_condition(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.make_for_loop(
                    self.literal("INTEGER_LITERAL", "10")
                )
            ]
        })

        self.assertTrue(
            any("For loop condition must evaluate to Boolean" in error
                for error in errors)
        )

    def test_undeclared_variable_in_for_condition(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.make_for_loop(self.identifier("unknown"))
            ]
        })

        self.assertTrue(any("unknown" in error for error in errors))

    def test_for_loop_variable_scope(self):
        errors = self.analyzer.analyze({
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
        })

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
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.make_do_while(
                    self.literal("BOOLEAN_LITERAL", "true")
                )
            ]
        })

        self.assertEqual(errors, [])

    def test_invalid_do_while_condition(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.make_do_while(
                    self.literal("INTEGER_LITERAL", "10")
                )
            ]
        })

        self.assertTrue(
            any("Do-while condition must evaluate to Boolean" in error
                for error in errors)
        )

    # --------------------------------------------------
    # FUNCTION DECLARATION AND VALIDATION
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

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                function,
                {
                    "type": "ExpressionStatement",
                    "expression": self.identifier("value")
                }
            ]
        })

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

        self.assertEqual(
            self.analyzer.analyze({
                "type": "Program",
                "statements": [function]
            }),
            []
        )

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
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                {
                    "type": "ReturnStatement",
                    "value": self.literal("INTEGER_LITERAL", "10")
                }
            ]
        })

        self.assertTrue(
            any("outside a function" in error for error in errors)
        )

    def test_function_missing_return(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [self.make_function()]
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
            "expression": self.call(
                "calculate",
                arguments=[self.literal("INTEGER_LITERAL", "5")]
            )
        }

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [function, call]
        })

        self.assertEqual(errors, [])

    def test_undeclared_function_call(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                {
                    "type": "ExpressionStatement",
                    "expression": self.call("unknown_function")
                }
            ]
        })

        self.assertTrue(
            any("not declared" in error for error in errors)
        )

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
                {"type": "Parameter", "name": "value", "data_type": "Integer"},
                {"type": "Parameter", "name": "value", "data_type": "Float"}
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
                {"type": "Parameter", "name": "value", "data_type": "Integer"}
            ],
            body_statements=[
                {
                    "type": "ReturnStatement",
                    "value": self.identifier("value")
                }
            ]
        )

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                function,
                {
                    "type": "ExpressionStatement",
                    "expression": self.call("calculate")
                }
            ]
        })

        self.assertTrue(
            any("expects 1 arguments, but got 0" in error
                for error in errors)
        )

    def test_function_call_wrong_argument_type(self):
        function = self.make_function(
            parameters=[
                {"type": "Parameter", "name": "value", "data_type": "Integer"}
            ],
            body_statements=[
                {
                    "type": "ReturnStatement",
                    "value": self.identifier("value")
                }
            ]
        )

        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                function,
                {
                    "type": "ExpressionStatement",
                    "expression": self.call(
                        "calculate",
                        arguments=[
                            self.literal("STRING_LITERAL", '"hello"')
                        ]
                    )
                }
            ]
        })

        self.assertTrue(
            any("must be Integer" in error for error in errors)
        )

    # --------------------------------------------------
    # ARRAY TESTS
    # --------------------------------------------------

    def test_valid_integer_array_declaration(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration(
                    "Array", "numbers",
                    self.array_literal([
                        self.literal("INTEGER_LITERAL", "10"),
                        self.literal("INTEGER_LITERAL", "20"),
                        self.literal("INTEGER_LITERAL", "30")
                    ])
                )
            ]
        })

        symbol = self.symbol_table.search("numbers")

        self.assertEqual(errors, [])
        self.assertEqual(symbol.element_type, "Integer")
        self.assertEqual(symbol.value, [10, 20, 30])

    def test_valid_float_array_accepts_integer_values(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration(
                    "Array", "numbers",
                    self.array_literal([
                        self.literal("FLOAT_LITERAL", "1.5"),
                        self.literal("INTEGER_LITERAL", "2")
                    ])
                )
            ]
        })

        symbol = self.symbol_table.search("numbers")

        self.assertEqual(errors, [])
        self.assertEqual(symbol.element_type, "Float")
        self.assertEqual(symbol.value, [1.5, 2.0])

    def test_mixed_array_types_are_rejected(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration(
                    "Array", "mixed",
                    self.array_literal([
                        self.literal("INTEGER_LITERAL", "10"),
                        self.literal("STRING_LITERAL", '"hello"')
                    ])
                )
            ]
        })

        self.assertTrue(
            any("mixed element types" in error for error in errors)
        )

    def test_empty_array_is_rejected(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration("Array", "empty", self.array_literal([]))
            ]
        })

        self.assertTrue(any("at least one element" in error for error in errors))

    def test_array_index_returns_element(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration(
                    "Array", "numbers",
                    self.array_literal([
                        self.literal("INTEGER_LITERAL", "10"),
                        self.literal("INTEGER_LITERAL", "20")
                    ])
                ),
                self.declaration(
                    "Integer", "first",
                    self.index_expression(
                        "numbers",
                        self.literal("INTEGER_LITERAL", "0")
                    )
                )
            ]
        })

        self.assertEqual(errors, [])
        self.assertEqual(self.symbol_table.search("first").value, 10)

    def test_array_index_must_be_integer(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration(
                    "Array", "numbers",
                    self.array_literal([
                        self.literal("INTEGER_LITERAL", "10")
                    ])
                ),
                {
                    "type": "ExpressionStatement",
                    "expression": self.index_expression(
                        "numbers",
                        self.literal("STRING_LITERAL", '"zero"')
                    )
                }
            ]
        })

        self.assertTrue(
            any("Array index must be an Integer" in error for error in errors)
        )

    def test_array_index_out_of_range(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration(
                    "Array", "numbers",
                    self.array_literal([
                        self.literal("INTEGER_LITERAL", "10")
                    ])
                ),
                {
                    "type": "ExpressionStatement",
                    "expression": self.index_expression(
                        "numbers",
                        self.literal("INTEGER_LITERAL", "5")
                    )
                }
            ]
        })

        self.assertTrue(
            any("out of range" in error for error in errors)
        )

    def test_array_element_assignment(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration(
                    "Array", "numbers",
                    self.array_literal([
                        self.literal("INTEGER_LITERAL", "10"),
                        self.literal("INTEGER_LITERAL", "20")
                    ])
                ),
                {
                    "type": "Assignment",
                    "target": self.index_expression(
                        "numbers",
                        self.literal("INTEGER_LITERAL", "1")
                    ),
                    "value": self.literal("INTEGER_LITERAL", "99")
                }
            ]
        })

        self.assertEqual(errors, [])
        self.assertEqual(
            self.symbol_table.search("numbers").value,
            [10, 99]
        )

    def test_array_element_assignment_wrong_type(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration(
                    "Array", "numbers",
                    self.array_literal([
                        self.literal("INTEGER_LITERAL", "10")
                    ])
                ),
                {
                    "type": "Assignment",
                    "target": self.index_expression(
                        "numbers",
                        self.literal("INTEGER_LITERAL", "0")
                    ),
                    "value": self.literal("STRING_LITERAL", '"wrong"')
                }
            ]
        })

        self.assertTrue(
            any("Cannot assign" in error for error in errors)
        )

    # --------------------------------------------------
    # STACK TESTS
    # --------------------------------------------------

    def test_stack_first_push_infers_element_type(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration("Stack", "items"),
                {
                    "type": "ExpressionStatement",
                    "expression": self.call(
                        "items", "push",
                        [self.literal("INTEGER_LITERAL", "10")]
                    )
                }
            ]
        })

        symbol = self.symbol_table.search("items")

        self.assertEqual(errors, [])
        self.assertEqual(symbol.element_type, "Integer")
        self.assertEqual(symbol.value, [10])

    def test_stack_accepts_matching_push(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration("Stack", "items"),
                {
                    "type": "ExpressionStatement",
                    "expression": self.call(
                        "items", "push",
                        [self.literal("INTEGER_LITERAL", "10")]
                    )
                },
                {
                    "type": "ExpressionStatement",
                    "expression": self.call(
                        "items", "push",
                        [self.literal("INTEGER_LITERAL", "20")]
                    )
                }
            ]
        })

        self.assertEqual(errors, [])
        self.assertEqual(self.symbol_table.search("items").value, [10, 20])

    def test_stack_rejects_wrong_push_type(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration("Stack", "items"),
                {
                    "type": "ExpressionStatement",
                    "expression": self.call(
                        "items", "push",
                        [self.literal("INTEGER_LITERAL", "10")]
                    )
                },
                {
                    "type": "ExpressionStatement",
                    "expression": self.call(
                        "items", "push",
                        [self.literal("STRING_LITERAL", '"wrong"')]
                    )
                }
            ]
        })

        self.assertTrue(
            any("Cannot push" in error for error in errors)
        )

    def test_stack_pop_returns_element(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration("Stack", "items"),
                {
                    "type": "ExpressionStatement",
                    "expression": self.call(
                        "items", "push",
                        [self.literal("INTEGER_LITERAL", "10")]
                    )
                },
                self.declaration(
                    "Integer", "removed",
                    self.call("items", "pop")
                )
            ]
        })

        self.assertEqual(errors, [])
        self.assertEqual(self.symbol_table.search("removed").value, 10)
        self.assertEqual(self.symbol_table.search("items").value, [])

    def test_stack_peek_returns_top_element(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration("Stack", "items"),
                {
                    "type": "ExpressionStatement",
                    "expression": self.call(
                        "items", "push",
                        [self.literal("INTEGER_LITERAL", "25")]
                    )
                },
                self.declaration(
                    "Integer", "top",
                    self.call("items", "peek")
                )
            ]
        })

        self.assertEqual(errors, [])
        self.assertEqual(self.symbol_table.search("top").value, 25)
        self.assertEqual(self.symbol_table.search("items").value, [25])

    def test_stack_pop_empty_is_rejected(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration("Stack", "items"),
                {
                    "type": "ExpressionStatement",
                    "expression": self.call("items", "pop")
                }
            ]
        })

        self.assertTrue(
            any("empty stack" in error.lower() for error in errors)
        )

    def test_stack_peek_empty_is_rejected(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration("Stack", "items"),
                {
                    "type": "ExpressionStatement",
                    "expression": self.call("items", "peek")
                }
            ]
        })

        self.assertTrue(
            any("empty stack" in error.lower() for error in errors)
        )

    def test_stack_push_requires_one_argument(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration("Stack", "items"),
                {
                    "type": "ExpressionStatement",
                    "expression": self.call("items", "push")
                }
            ]
        })

        self.assertTrue(
            any("expects 1 argument" in error for error in errors)
        )

    def test_stack_operation_on_non_stack_is_rejected(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                self.declaration(
                    "Integer", "number",
                    self.literal("INTEGER_LITERAL", "10")
                ),
                {
                    "type": "ExpressionStatement",
                    "expression": self.call(
                        "number", "push",
                        [self.literal("INTEGER_LITERAL", "5")]
                    )
                }
            ]
        })

        self.assertTrue(
            any("is not a Stack" in error for error in errors)
        )

    def test_undeclared_stack_is_rejected(self):
        errors = self.analyzer.analyze({
            "type": "Program",
            "statements": [
                {
                    "type": "ExpressionStatement",
                    "expression": self.call(
                        "missing", "push",
                        [self.literal("INTEGER_LITERAL", "5")]
                    )
                }
            ]
        })

        self.assertTrue(any("missing" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
