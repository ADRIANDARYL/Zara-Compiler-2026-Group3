class SyntaxDirectedTranslator:
    """Translate Zara AST nodes into structured intermediate instructions."""

    def __init__(self):
        self.instructions = []
        self.temp_count = 0
        self.label_count = 0

    def new_temp(self):
        self.temp_count += 1
        return f"t{self.temp_count}"

    def new_label(self):
        self.label_count += 1
        return f"L{self.label_count}"

    def emit(self, op, arg1=None, arg2=None, result=None):
        self.instructions.append({
            "op": op,
            "arg1": arg1,
            "arg2": arg2,
            "result": result
        })

    def translate(self, ast):
        self.instructions = []
        self.temp_count = 0
        self.label_count = 0

        if not isinstance(ast, dict):
            raise ValueError("Invalid AST.")

        if ast.get("type") == "Program":
            for statement in ast.get("statements", []):
                self.translate_statement(statement)
        else:
            self.translate_statement(ast)

        return self.instructions

    def translate_statement(self, node):
        if not isinstance(node, dict):
            raise ValueError("Invalid statement in AST.")

        node_type = node.get("type")

        if node_type == "VariableDeclaration":
            name = node["name"]
            data_type = node["data_type"]
            initializer = node.get("initializer")

            if data_type == "Stack":
                self.emit("STACK_CREATE", name, None, name)

            elif data_type == "Array":
                if initializer is not None:
                    if initializer.get("type") != "ArrayLiteral":
                        raise ValueError("Array initializer must be an ArrayLiteral.")

                    values = [
                        self.translate_expression(element)
                        for element in initializer.get("elements", [])
                    ]

                    self.emit("ARRAY_CREATE", values, len(values), name)
                else:
                    self.emit("ARRAY_CREATE", [], 0, name)

            elif initializer is not None:
                value = self.translate_expression(initializer)
                self.emit("ASSIGN", value, None, name)

        elif node_type == "Assignment":
            target = node["target"]
            value = self.translate_expression(node["value"])

            if target["type"] == "Identifier":
                self.emit("ASSIGN", value, None, target["name"])

            elif target["type"] == "IndexExpression":
                array = self.translate_expression(target["array"])
                index = self.translate_expression(target["index"])
                self.emit("ARRAY_STORE", array, index, value)

            elif target["type"] == "MemberAccess":
                obj = self.translate_expression(target["object"])
                self.emit("MEMBER_STORE", obj, target["member"], value)

            else:
                raise NotImplementedError(
                    f"Assignment target not supported: {target['type']}"
                )

        elif node_type == "UpdateStatement":
            target = node["target"]
            operator = node["operator"]

            if operator not in ("++", "--"):
                raise ValueError(
                    f"Unsupported update operator: {operator}"
                )

            if target["type"] == "Identifier":
                name = target["name"]
                current_value = name

            elif target["type"] == "IndexExpression":
                array = self.translate_expression(target["array"])
                index = self.translate_expression(target["index"])

                current_value = self.new_temp()
                self.emit("ARRAY_LOAD", array, index, current_value)

            elif target["type"] == "MemberAccess":
                obj = self.translate_expression(target["object"])
                member = target["member"]

                current_value = self.new_temp()
                self.emit("MEMBER_LOAD", obj, member, current_value)

            else:
                raise NotImplementedError(
                    f"Update target not supported: {target['type']}"
                )

            result = self.new_temp()
            operation = "ADD" if operator == "++" else "SUB"

            self.emit(operation, current_value, "1", result)

            if target["type"] == "Identifier":
                self.emit("ASSIGN", result, None, target["name"])

            elif target["type"] == "IndexExpression":
                self.emit("ARRAY_STORE", array, index, result)

            elif target["type"] == "MemberAccess":
                self.emit("MEMBER_STORE", obj, member, result)

        elif node_type == "ExpressionStatement":
            self.translate_expression(node["expression"])

        elif node_type == "Block":
            for statement in node.get("statements", []):
                self.translate_statement(statement)

        elif node_type == "IfStatement":
            else_label = self.new_label()
            end_label = self.new_label()

            condition = self.translate_expression(node["condition"])
            self.emit("IF_FALSE", condition, None, else_label)

            self.translate_statement(node["then_branch"])

            if node.get("else_branch") is not None:
                self.emit("GOTO", None, None, end_label)
                self.emit("LABEL", None, None, else_label)
                self.translate_statement(node["else_branch"])
                self.emit("LABEL", None, None, end_label)
            else:
                self.emit("LABEL", None, None, else_label)

        elif node_type == "ForStatement":
            if node.get("initializer") is not None:
                self.translate_statement(node["initializer"])

            start_label = self.new_label()
            end_label = self.new_label()

            self.emit("LABEL", None, None, start_label)

            if node.get("condition") is not None:
                condition = self.translate_expression(node["condition"])
                self.emit("IF_FALSE", condition, None, end_label)

            self.translate_statement(node["body"])

            if node.get("update") is not None:
                self.translate_statement(node["update"])

            self.emit("GOTO", None, None, start_label)
            self.emit("LABEL", None, None, end_label)

        elif node_type == "DoWhileStatement":
            start_label = self.new_label()
            end_label = self.new_label()

            self.emit("LABEL", None, None, start_label)
            self.translate_statement(node["body"])

            condition = self.translate_expression(node["condition"])
            self.emit("IF_FALSE", condition, None, end_label)
            self.emit("GOTO", None, None, start_label)
            self.emit("LABEL", None, None, end_label)

        elif node_type == "PrintStatement":
            for argument in node.get("arguments", []):
                value = self.translate_expression(argument)
                self.emit("PRINT", value)

        elif node_type == "ReturnStatement":
            value = node.get("value")

            if value is not None:
                value = self.translate_expression(value)

            self.emit("RETURN", value)

        elif node_type == "FunctionDeclaration":
            self.emit("FUNCTION", node["name"], node["return_type"])

            for parameter in node.get("parameters", []):
                self.emit("PARAM", parameter["name"], parameter["data_type"])

            self.translate_statement(node["body"])
            self.emit("END_FUNCTION", node["name"])

        else:
            raise NotImplementedError(
                f"Statement translation not yet supported: {node_type}"
            )

    def translate_expression(self, node):
        if not isinstance(node, dict):
            raise ValueError("Invalid expression in AST.")

        node_type = node.get("type")

        if node_type == "Literal":
            return node["value"]

        if node_type == "Identifier":
            return node["name"]

        if node_type == "ArrayLiteral":
            values = [
                self.translate_expression(element)
                for element in node.get("elements", [])
            ]
            result = self.new_temp()
            self.emit("ARRAY_CREATE", values, len(values), result)
            return result

        if node_type == "IndexExpression":
            array = self.translate_expression(node["array"])
            index = self.translate_expression(node["index"])
            result = self.new_temp()
            self.emit("ARRAY_LOAD", array, index, result)
            return result

        if node_type == "MemberAccess":
            obj = self.translate_expression(node["object"])
            result = self.new_temp()
            self.emit("MEMBER_LOAD", obj, node["member"], result)
            return result

        if node_type == "BinaryExpression":
            left = self.translate_expression(node["left"])
            right = self.translate_expression(node["right"])

            operators = {
                "+": "ADD",
                "-": "SUB",
                "*": "MUL",
                "/": "DIV",
                "%": "MOD",
                ">": "GT",
                "<": "LT",
                ">=": "GTE",
                "<=": "LTE",
                "==": "EQ",
                "!=": "NEQ",
                "&&": "AND",
                "||": "OR"
            }

            operator = node["operator"]

            if operator not in operators:
                raise ValueError(f"Unsupported operator: {operator}")

            result = self.new_temp()
            self.emit(operators[operator], left, right, result)
            return result

        if node_type == "UnaryExpression":
            operand = self.translate_expression(node["operand"])
            operator = node["operator"]

            operators = {"-": "NEG", "!": "NOT"}

            if operator not in operators:
                raise ValueError(f"Unsupported unary operator: {operator}")

            result = self.new_temp()
            self.emit(operators[operator], operand, None, result)
            return result

        if node_type == "CallExpression":
            callee = node["callee"]
            arguments = node.get("arguments", [])

            if callee.get("type") == "MemberAccess":
                obj = self.translate_expression(callee["object"])
                method = callee["member"]

                if method == "push":
                    if len(arguments) != 1:
                        raise ValueError("push() requires exactly one argument.")

                    value = self.translate_expression(arguments[0])
                    self.emit("STACK_PUSH", obj, value)
                    return None

                if method in ("pop", "peek"):
                    if arguments:
                        raise ValueError(f"{method}() does not accept arguments.")

                    result = self.new_temp()
                    operation = "STACK_POP" if method == "pop" else "STACK_PEEK"
                    self.emit(operation, obj, None, result)
                    return result

                raise NotImplementedError(
                    f"Stack or object method not supported: {method}"
                )

            if callee.get("type") != "Identifier":
                raise NotImplementedError("Unsupported function call target.")

            if callee["name"] == "input":
                if arguments:
                    raise ValueError("input() does not accept arguments.")

                result = self.new_temp()
                self.emit("INPUT", None, None, result)
                return result
            for argument in arguments:
                value = self.translate_expression(argument)
                self.emit("ARG", value)

            result = self.new_temp()
            self.emit("CALL", callee["name"], len(arguments), result)
            return result

        raise NotImplementedError(
            f"Expression translation not yet supported: {node_type}"
        )
