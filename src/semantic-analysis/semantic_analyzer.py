
"""
ZARA PROGRAMMING LANGUAGE
SEMANTIC ANALYSER

Responsibilities:
1. Type checking
2. Scope management
3. Variable declaration and usage validation
4. Assignment validation
5. Expression type checking
6. Function and return validation
7. Control-flow validation
8. Array and stack validation
"""

from dataclasses import dataclass
from typing import Any


class SemanticError(Exception):
    """Base exception for semantic analysis errors."""


class SemanticTypeError(SemanticError):
    """Raised when an expression or assignment has an invalid type."""


class SemanticScopeError(SemanticError):
    """Raised when a variable is declared or accessed incorrectly."""


class SemanticFunctionError(SemanticError):
    """Raised when a function is used incorrectly."""


@dataclass
class ExpressionInfo:
    """Stores the type and value information of an expression."""
    data_type: str
    value: Any = None
    element_type: str = None


@dataclass
class PendingStack:
    """Represents a stack whose element type is not yet known."""
    name: str
    data_type: str
    value: list
    scope: str
    element_type: str = None


class SemanticAnalyzer:

    ELEMENT_TYPES = {"Integer", "Float", "String"}
    NUMERIC_TYPES = {"Integer", "Float"}
    FUNCTION_TYPES = {"Integer", "Float", "String"}

    def __init__(self, symbol_table):
        self.symbol_table = symbol_table
        self.errors = []
        self.functions = {}
        self.current_function = None
        self.function_returns = {}

    def error(self, message):
        self.errors.append(message)

    def analyze(self, ast):
        """Start semantic analysis from the Program AST node."""
        self.errors.clear()
        self.functions.clear()
        self.function_returns.clear()
        self.current_function = None

        if ast is None:
            raise SemanticError("Cannot analyse an empty AST.")

        if not isinstance(ast, dict) or ast.get("type") != "Program":
            raise SemanticError("Expected a Program AST node.")

        for statement in ast.get("statements", []):
            self.analyze_statement(statement)

        return self.errors

    def analyze_statement(self, statement):
        """Analyse individual AST statements."""
        if not isinstance(statement, dict):
            self.error("Invalid statement in AST.")
            return

        statement_type = statement.get("type")

        if statement_type == "VariableDeclaration":
            self.analyze_declaration(statement)

        elif statement_type == "Assignment":
            self.analyze_assignment(statement)

        elif statement_type == "UpdateStatement":
            self.analyze_update(statement)

        elif statement_type == "Block":
            self.symbol_table.enter_scope("block")
            try:
                for item in statement.get("statements", []):
                    self.analyze_statement(item)
            finally:
                self.symbol_table.exit_scope()

        elif statement_type == "ExpressionStatement":
            self.analyze_expression(statement.get("expression"))

        elif statement_type == "PrintStatement":
            for argument in statement.get("arguments", []):
                self.analyze_expression(argument)

        elif statement_type == "IfStatement":
            self.analyze_if_statement(statement)

        elif statement_type == "ForStatement":
            self.analyze_for_statement(statement)

        elif statement_type == "DoWhileStatement":
            self.analyze_do_while_statement(statement)

        elif statement_type == "FunctionDeclaration":
            self.analyze_function_declaration(statement)

        elif statement_type == "ReturnStatement":
            self.analyze_return_statement(statement)

        else:
            self.error(
                f"Semantic analysis not yet implemented for: {statement_type}"
            )

    # --------------------------------------------------
    # DECLARATIONS
    # --------------------------------------------------

    def analyze_declaration(self, statement):
        """Validate and register scalar and collection declarations."""
        name = statement.get("name")
        data_type = statement.get("data_type")
        initializer = statement.get("initializer")

        if not name or not data_type:
            self.error("Invalid variable declaration.")
            return

        if name in self.symbol_table.scopes[-1]:
            self.error(f"Variable '{name}' is already declared.")
            return

        if data_type == "Array":
            self.analyze_array_declaration(name, initializer)
            return

        if data_type == "Stack":
            self.analyze_stack_declaration(name, initializer)
            return

        if data_type not in self.ELEMENT_TYPES:
            self.error(
                f"Declaration of type '{data_type}' is not yet supported."
            )
            return

        defaults = {
            "Integer": 0,
            "Float": 0.0,
            "String": ""
        }

        value = defaults[data_type]

        if initializer is not None:
            expression = self.analyze_expression(initializer)

            if expression is None:
                return

            if not self.is_compatible(data_type, expression.data_type):
                self.error(
                    f"Cannot initialize {data_type} variable '{name}' "
                    f"with {expression.data_type}."
                )
                return

            value = expression.value

            if data_type == "Float" and expression.data_type == "Integer":
                value = float(value)

        try:
            self.symbol_table.add(name, data_type, value)
        except Exception as error:
            self.error(str(error))

    def analyze_array_declaration(self, name, initializer):
        """Infer and validate an array's element type."""
        if initializer is None:
            self.error(
                f"Array '{name}' requires an initializer to infer its element type."
            )
            return

        if not isinstance(initializer, dict) or initializer.get("type") != "ArrayLiteral":
            self.error(
                f"Array '{name}' must be initialized with an array literal."
            )
            return

        elements = initializer.get("elements")

        if not isinstance(elements, list) or not elements:
            self.error(
                f"Array '{name}' must contain at least one element."
            )
            return

        element_infos = []

        for element in elements:
            info = self.analyze_expression(element)

            if info is None:
                return

            if info.data_type not in self.ELEMENT_TYPES:
                self.error(
                    f"Unsupported element type '{info.data_type}' "
                    f"in array '{name}'."
                )
                return

            element_infos.append(info)

        element_type = element_infos[0].data_type

        for info in element_infos[1:]:
            if not self.is_compatible(element_type, info.data_type):
                self.error(
                    f"Array '{name}' contains mixed element types: "
                    f"{element_type} and {info.data_type}."
                )
                return

        values = []

        for info in element_infos:
            value = info.value

            if element_type == "Float" and info.data_type == "Integer":
                value = float(value)

            values.append(value)

        try:
            self.symbol_table.add(
                name,
                "Array",
                values,
                element_type=element_type
            )
        except Exception as error:
            self.error(str(error))

    def analyze_stack_declaration(self, name, initializer):
        """Register a stack and infer its type on its first push."""
        if initializer is not None:
            self.error(
                f"Stack '{name}' must be declared without an initializer."
            )
            return

        pending = PendingStack(
            name=name,
            data_type="Stack",
            value=[],
            scope=self.symbol_table.current_scope()
        )

        self.symbol_table.scopes[-1][name] = pending

    # --------------------------------------------------
    # ASSIGNMENTS AND UPDATES
    # --------------------------------------------------

    def analyze_assignment(self, statement):
        """Validate scalar assignments and array element assignments."""
        target = statement.get("target")
        value_node = statement.get("value")

        if not isinstance(target, dict):
            self.error("Invalid assignment target.")
            return

        if target.get("type") == "IndexExpression":
            self.analyze_array_assignment(target, value_node)
            return

        if target.get("type") != "Identifier":
            self.error("Unsupported assignment target.")
            return

        name = target.get("name")

        try:
            symbol = self.symbol_table.search(name)

            if symbol.data_type in {"Array", "Stack"}:
                self.error(
                    f"Cannot assign directly to collection '{name}'."
                )
                return

            expression = self.analyze_expression(value_node)

            if expression is None:
                return

            if not self.is_compatible(symbol.data_type, expression.data_type):
                self.error(
                    f"Cannot assign {expression.data_type} to "
                    f"{symbol.data_type} variable '{name}'."
                )
                return

            new_value = expression.value

            if symbol.data_type == "Float" and expression.data_type == "Integer":
                new_value = float(new_value)

            self.symbol_table.update(name, new_value)

        except Exception as error:
            self.error(str(error))

    def analyze_array_assignment(self, target, value_node):
        """Validate and perform assignment to an array element."""
        array_node = target.get("array")
        index_node = target.get("index")

        if not isinstance(array_node, dict) or array_node.get("type") != "Identifier":
            self.error("Invalid array assignment target.")
            return

        name = array_node.get("name")

        try:
            symbol = self.symbol_table.search(name)

            if symbol.data_type != "Array":
                self.error(f"'{name}' is not an Array.")
                return

            index_info = self.analyze_expression(index_node)

            if index_info is None:
                return

            if index_info.data_type != "Integer":
                self.error("Array index must be an Integer.")
                return

            if index_info.value is None:
                self.error("Array index must have a known value.")
                return

            if index_info.value < 0 or index_info.value >= len(symbol.value):
                self.error(f"Array index out of range for '{name}'.")
                return

            value_info = self.analyze_expression(value_node)

            if value_info is None:
                return

            if not self.is_compatible(symbol.element_type, value_info.data_type):
                self.error(
                    f"Cannot assign {value_info.data_type} to "
                    f"{symbol.element_type} array '{name}'."
                )
                return

            new_value = value_info.value

            if symbol.element_type == "Float" and value_info.data_type == "Integer":
                new_value = float(new_value)

            updated = list(symbol.value)
            updated[index_info.value] = new_value
            self.symbol_table.update(name, updated)

        except Exception as error:
            self.error(str(error))

    def analyze_update(self, statement):
        """Validate increment operations such as i++."""
        target = statement.get("target")
        operator = statement.get("operator")

        if not isinstance(target, dict) or target.get("type") != "Identifier":
            self.error("Invalid update target.")
            return

        if operator != "++":
            self.error(f"Unsupported update operator: {operator}")
            return

        name = target.get("name")

        try:
            symbol = self.symbol_table.search(name)

            if symbol.data_type not in self.NUMERIC_TYPES:
                self.error(
                    f"Cannot apply {operator} to "
                    f"{symbol.data_type} variable '{name}'."
                )

        except Exception as error:
            self.error(str(error))

    # --------------------------------------------------
    # TYPE COMPATIBILITY
    # --------------------------------------------------

    def is_compatible(self, expected_type, actual_type):
        if expected_type == actual_type:
            return True

        return expected_type == "Float" and actual_type == "Integer"

    # --------------------------------------------------
    # EXPRESSIONS
    # --------------------------------------------------

    def analyze_expression(self, expression):
        """Determine the type and value of an expression."""
        if not isinstance(expression, dict):
            self.error("Invalid expression in AST.")
            return None

        expression_type = expression.get("type")

        if expression_type == "Literal":
            return self.analyze_literal(expression)

        if expression_type == "Identifier":
            return self.analyze_identifier(expression)

        if expression_type == "BinaryExpression":
            return self.analyze_binary_expression(expression)

        if expression_type == "UnaryExpression":
            return self.analyze_unary_expression(expression)

        if expression_type == "CallExpression":
            return self.analyze_call_expression(expression)

        if expression_type == "ArrayLiteral":
            return self.analyze_array_literal(expression)

        if expression_type == "IndexExpression":
            return self.analyze_index_expression(expression)

        self.error(
            f"Expression analysis not yet implemented for: {expression_type}"
        )
        return None

    def analyze_literal(self, expression):
        token_type = expression.get("data_type")
        value = expression.get("value")

        if token_type == "INTEGER_LITERAL":
            return ExpressionInfo("Integer", int(value))

        if token_type == "FLOAT_LITERAL":
            return ExpressionInfo("Float", float(value))

        if token_type == "STRING_LITERAL":
            return ExpressionInfo("String", value[1:-1])

        if token_type == "BOOLEAN_LITERAL":
            return ExpressionInfo("Boolean", value == "true")

        if token_type == "NULL_LITERAL":
            return ExpressionInfo("Null", None)

        self.error(f"Unknown literal type: {token_type}")
        return None

    def analyze_identifier(self, expression):
        name = expression.get("name")

        try:
            symbol = self.symbol_table.search(name)

            return ExpressionInfo(
                symbol.data_type,
                symbol.value,
                getattr(symbol, "element_type", None)
            )

        except Exception as error:
            self.error(str(error))
            return None

    def analyze_array_literal(self, expression):
        """Validate an array literal used as an expression."""
        elements = expression.get("elements")

        if not isinstance(elements, list) or not elements:
            self.error("Array literal must contain at least one element.")
            return None

        infos = []

        for element in elements:
            info = self.analyze_expression(element)

            if info is None:
                return None

            if info.data_type not in self.ELEMENT_TYPES:
                self.error(
                    f"Unsupported array element type: {info.data_type}."
                )
                return None

            infos.append(info)

        element_type = infos[0].data_type

        for info in infos[1:]:
            if not self.is_compatible(element_type, info.data_type):
                self.error("Array literal contains mixed element types.")
                return None

        values = []

        for info in infos:
            value = info.value

            if element_type == "Float" and info.data_type == "Integer":
                value = float(value)

            values.append(value)

        return ExpressionInfo("Array", values, element_type)

    def analyze_index_expression(self, expression):
        """Validate array indexing and return the indexed element."""
        array_node = expression.get("array")
        index_node = expression.get("index")

        if not isinstance(array_node, dict) or array_node.get("type") != "Identifier":
            self.error("Invalid array reference.")
            return None

        name = array_node.get("name")

        try:
            symbol = self.symbol_table.search(name)

            if symbol.data_type != "Array":
                self.error(f"'{name}' is not an Array.")
                return None

            index_info = self.analyze_expression(index_node)

            if index_info is None:
                return None

            if index_info.data_type != "Integer":
                self.error("Array index must be an Integer.")
                return None

            if index_info.value is None:
                return ExpressionInfo(symbol.element_type)

            if index_info.value < 0 or index_info.value >= len(symbol.value):
                self.error(f"Array index out of range for '{name}'.")
                return None

            return ExpressionInfo(
                symbol.element_type,
                symbol.value[index_info.value]
            )

        except Exception as error:
            self.error(str(error))
            return None

    # --------------------------------------------------
    # BINARY AND UNARY EXPRESSIONS
    # --------------------------------------------------

    def analyze_binary_expression(self, expression):
        left = self.analyze_expression(expression.get("left"))
        right = self.analyze_expression(expression.get("right"))

        if left is None or right is None:
            return None

        operator = expression.get("operator")

        if operator in {"+", "-", "*", "/", "%"}:
            if operator == "+" and left.data_type == right.data_type == "String":
                value = None

                if left.value is not None and right.value is not None:
                    value = left.value + right.value

                return ExpressionInfo("String", value)

            if left.data_type not in self.NUMERIC_TYPES or right.data_type not in self.NUMERIC_TYPES:
                self.error(
                    f"Operator '{operator}' requires numeric operands."
                )
                return None

            result_type = (
                "Float"
                if "Float" in {left.data_type, right.data_type} or operator == "/"
                else "Integer"
            )

            if left.value is not None and right.value is not None:
                try:
                    operations = {
                        "+": lambda: left.value + right.value,
                        "-": lambda: left.value - right.value,
                        "*": lambda: left.value * right.value,
                        "/": lambda: left.value / right.value,
                        "%": lambda: left.value % right.value
                    }

                    result = operations[operator]()

                    if result_type == "Integer":
                        result = int(result)

                    return ExpressionInfo(result_type, result)

                except ZeroDivisionError:
                    self.error("Division by zero.")
                    return None

            return ExpressionInfo(result_type)

        if operator in {"==", "!=", ">", "<", ">=", "<="}:
            if operator in {">", "<", ">=", "<="}:
                if left.data_type not in self.NUMERIC_TYPES or right.data_type not in self.NUMERIC_TYPES:
                    self.error(
                        f"Operator '{operator}' requires numeric operands."
                    )
                    return None

            elif left.data_type != right.data_type:
                self.error("Cannot compare values of different types.")
                return None

            return ExpressionInfo("Boolean")

        if operator in {"&&", "||"}:
            if left.data_type != "Boolean" or right.data_type != "Boolean":
                self.error(
                    f"Logical operator '{operator}' requires Boolean operands."
                )
                return None

            return ExpressionInfo("Boolean")

        self.error(f"Unsupported binary operator: {operator}")
        return None

    def analyze_unary_expression(self, expression):
        operand = self.analyze_expression(expression.get("operand"))

        if operand is None:
            return None

        operator = expression.get("operator")

        if operator == "-":
            if operand.data_type not in self.NUMERIC_TYPES:
                self.error("Unary '-' requires a numeric operand.")
                return None

            value = -operand.value if operand.value is not None else None
            return ExpressionInfo(operand.data_type, value)

        if operator == "!":
            if operand.data_type != "Boolean":
                self.error("Logical '!' requires a Boolean operand.")
                return None

            value = not operand.value if operand.value is not None else None
            return ExpressionInfo("Boolean", value)

        self.error(f"Unsupported unary operator: {operator}")
        return None

    # --------------------------------------------------
    # FUNCTION CALLS AND STACK OPERATIONS
    # --------------------------------------------------

    def analyze_call_expression(self, expression):
        callee = expression.get("callee")
        arguments = expression.get("arguments", [])

        if not isinstance(arguments, list):
            self.error("Invalid function call arguments.")
            return None

        if not isinstance(callee, dict):
            self.error("Invalid function call.")
            return None

        if callee.get("type") == "MemberAccess":
            return self.analyze_stack_call(callee, arguments)

        if callee.get("type") != "Identifier":
            self.error("Invalid function call.")
            return None

        function_name = callee.get("name")

        if function_name == "input":
            for argument in arguments:
                if self.analyze_expression(argument) is None:
                    return None

            return ExpressionInfo("String")

        if function_name not in self.functions:
            self.error(f"Function '{function_name}' is not declared.")
            return None

        function = self.functions[function_name]
        parameters = function["parameters"]

        if len(arguments) != len(parameters):
            self.error(
                f"Function '{function_name}' expects "
                f"{len(parameters)} arguments, but got {len(arguments)}."
            )
            return None

        for argument, parameter in zip(arguments, parameters):
            argument_info = self.analyze_expression(argument)

            if argument_info is None:
                return None

            expected_type = parameter["data_type"]

            if not self.is_compatible(expected_type, argument_info.data_type):
                self.error(
                    f"Argument for parameter '{parameter['name']}' "
                    f"in function '{function_name}' must be "
                    f"{expected_type}, but got {argument_info.data_type}."
                )
                return None

        return ExpressionInfo(function["return_type"])

    def analyze_stack_call(self, callee, arguments):
        """Validate push, pop and peek operations on a stack."""
        object_node = callee.get("object")
        member = callee.get("member")

        if not isinstance(object_node, dict) or object_node.get("type") != "Identifier":
            self.error("Invalid stack reference.")
            return None

        name = object_node.get("name")

        try:
            symbol = self.symbol_table.search(name)

            if symbol.data_type != "Stack":
                self.error(f"'{name}' is not a Stack.")
                return None

            if member == "push":
                if len(arguments) != 1:
                    self.error(
                        f"Stack push() expects 1 argument, but got {len(arguments)}."
                    )
                    return None

                value_info = self.analyze_expression(arguments[0])

                if value_info is None:
                    return None

                if value_info.data_type not in self.ELEMENT_TYPES:
                    self.error(
                        f"Unsupported stack element type: {value_info.data_type}."
                    )
                    return None

                if symbol.element_type is None:
                    symbol.element_type = value_info.data_type

                if not self.is_compatible(symbol.element_type, value_info.data_type):
                    self.error(
                        f"Cannot push {value_info.data_type} onto "
                        f"{symbol.element_type} stack '{name}'."
                    )
                    return None

                value = value_info.value

                if symbol.element_type == "Float" and value_info.data_type == "Integer":
                    value = float(value)

                self.symbol_table.push(name, value)
                return ExpressionInfo("Null")

            if member == "pop":
                if arguments:
                    self.error("Stack pop() does not accept arguments.")
                    return None

                if symbol.element_type is None:
                    self.error(f"Cannot pop from empty stack '{name}'.")
                    return None

                value = self.symbol_table.pop(name)
                return ExpressionInfo(symbol.element_type, value)

            if member == "peek":
                if arguments:
                    self.error("Stack peek() does not accept arguments.")
                    return None

                if symbol.element_type is None:
                    self.error(f"Cannot peek at empty stack '{name}'.")
                    return None

                value = self.symbol_table.peek(name)
                return ExpressionInfo(symbol.element_type, value)

            self.error(f"Unsupported stack operation: {member}.")
            return None

        except Exception as error:
            self.error(str(error))
            return None

    # --------------------------------------------------
    # FUNCTION DECLARATIONS AND RETURNS
    # --------------------------------------------------

    def analyze_function_declaration(self, statement):
        name = statement.get("name")
        return_type = statement.get("return_type")
        parameters = statement.get("parameters", [])
        body = statement.get("body")

        if not name or not return_type:
            self.error("Invalid function declaration.")
            return

        if name in self.functions:
            self.error(f"Function '{name}' is already declared.")
            return

        if return_type not in self.FUNCTION_TYPES:
            self.error(f"Unsupported function return type: {return_type}.")
            return

        if not isinstance(parameters, list):
            self.error(f"Invalid parameters in function '{name}'.")
            return

        parameter_names = set()

        for parameter in parameters:
            if not isinstance(parameter, dict):
                self.error(f"Invalid parameter in function '{name}'.")
                return

            parameter_name = parameter.get("name")
            parameter_type = parameter.get("data_type")

            if not parameter_name or parameter_type not in self.FUNCTION_TYPES:
                self.error(f"Invalid parameter in function '{name}'.")
                return

            if parameter_name in parameter_names:
                self.error(
                    f"Duplicate parameter '{parameter_name}' "
                    f"in function '{name}'."
                )
                return

            parameter_names.add(parameter_name)

        if not isinstance(body, dict):
            self.error(f"Invalid body in function '{name}'.")
            return

        self.functions[name] = {
            "return_type": return_type,
            "parameters": parameters
        }

        previous_function = self.current_function
        self.current_function = name
        self.function_returns[name] = False

        self.symbol_table.enter_scope(f"function_{name}")

        try:
            defaults = {
                "Integer": 0,
                "Float": 0.0,
                "String": ""
            }

            for parameter in parameters:
                self.symbol_table.add(
                    parameter["name"],
                    parameter["data_type"],
                    defaults[parameter["data_type"]]
                )

            self.analyze_statement(body)

            if not self.function_returns[name]:
                self.error(
                    f"Function '{name}' must contain a return statement."
                )

        except Exception as error:
            self.error(str(error))

        finally:
            self.symbol_table.exit_scope()
            self.current_function = previous_function

    def analyze_return_statement(self, statement):
        if self.current_function is None:
            self.error("Return statement outside a function.")
            return

        return_value = statement.get("value")

        if return_value is None:
            self.error("Return statement must have a value.")
            return

        result = self.analyze_expression(return_value)

        if result is None:
            return

        expected_type = self.functions[self.current_function]["return_type"]

        if not self.is_compatible(expected_type, result.data_type):
            self.error(
                f"Function '{self.current_function}' must return "
                f"{expected_type}, but got {result.data_type}."
            )
            return

        self.function_returns[self.current_function] = True

    # --------------------------------------------------
    # CONTROL FLOW
    # --------------------------------------------------

    def analyze_for_statement(self, statement):
        self.symbol_table.enter_scope("for_loop")

        try:
            initializer = statement.get("initializer")

            if initializer is not None:
                self.analyze_statement(initializer)

            condition = self.analyze_expression(statement.get("condition"))

            if condition is not None and condition.data_type != "Boolean":
                self.error(
                    "For loop condition must evaluate to Boolean, "
                    f"got {condition.data_type}."
                )

            update = statement.get("update")

            if update is not None:
                if update.get("type") == "UpdateStatement":
                    self.analyze_update(update)
                else:
                    self.analyze_statement(update)

            body = statement.get("body")

            if body is not None:
                self.analyze_statement(body)

        finally:
            self.symbol_table.exit_scope()

    def analyze_do_while_statement(self, statement):
        self.symbol_table.enter_scope("do_while_loop")

        try:
            body = statement.get("body")

            if body is not None:
                self.analyze_statement(body)
            else:
                self.error("Do-while loop is missing its body.")

            condition = self.analyze_expression(statement.get("condition"))

            if condition is not None and condition.data_type != "Boolean":
                self.error(
                    "Do-while condition must evaluate to Boolean, "
                    f"got {condition.data_type}."
                )

        finally:
            self.symbol_table.exit_scope()

    def analyze_if_statement(self, statement):
        condition = self.analyze_expression(statement.get("condition"))

        if condition is None:
            return

        if condition.data_type != "Boolean":
            self.error(
                "If condition must evaluate to Boolean, "
                f"got {condition.data_type}."
            )
            return

        then_branch = statement.get("then_branch")

        if then_branch is not None:
            self.analyze_statement(then_branch)

        else_branch = statement.get("else_branch")

        if else_branch is not None:
            self.analyze_statement(else_branch)
