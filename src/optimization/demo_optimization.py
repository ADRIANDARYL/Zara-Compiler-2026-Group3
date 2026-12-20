from optimizer import ZaraOptimizer


def format_instruction(instruction):
    """Format a TAC instruction for demonstration output."""
    op = instruction["op"]
    arg1 = instruction.get("arg1")
    arg2 = instruction.get("arg2")
    result = instruction.get("result")

    operators = {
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
    }

    if op in operators:
        return f"{result} = {arg1} {operators[op]} {arg2}"

    if op == "ASSIGN":
        return f"{result} = {arg1}"

    if op == "LABEL":
        return f"{result}:"

    if op == "GOTO":
        return f"goto {result}"

    if op == "IF_FALSE":
        return f"ifFalse {arg1} goto {result}"

    if op == "PRINT":
        return f"print {arg1}"

    return f"{op} {arg1 or ''} {arg2 or ''} {result or ''}".strip()


def display_stage(title, instructions):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

    if not instructions:
        print("(No instructions)")
        return

    for instruction in instructions:
        print(format_instruction(instruction))


def main():
    optimizer = ZaraOptimizer()

    # Example TAC containing:
    # 1. Constant expressions.
    # 2. An unused assignment.
    # 3. A loop containing an invariant multiplication.
    original_tac = [
        {"op": "ADD", "arg1": "2", "arg2": "3", "result": "t1"},
        {"op": "MUL", "arg1": "4", "arg2": "5", "result": "t2"},
        {"op": "ASSIGN", "arg1": "99", "arg2": None, "result": "unused"},

        {"op": "LABEL", "arg1": None, "arg2": None, "result": "L1"},
        {"op": "MUL", "arg1": "a", "arg2": "b", "result": "t3"},
        {"op": "ADD", "arg1": "i", "arg2": "1", "result": "t4"},
        {"op": "ASSIGN", "arg1": "t4", "arg2": None, "result": "i"},
        {"op": "IF_FALSE", "arg1": "condition", "arg2": None, "result": "L2"},
        {"op": "GOTO", "arg1": None, "arg2": None, "result": "L1"},
        {"op": "LABEL", "arg1": None, "arg2": None, "result": "L2"},

        {"op": "PRINT", "arg1": "t2", "arg2": None, "result": None},
        {"op": "PRINT", "arg1": "t3", "arg2": None, "result": None},
    ]

    display_stage("ORIGINAL THREE-ADDRESS CODE", original_tac)

    # Pass 1: Constant Folding
    folded_tac = optimizer.constant_folding(original_tac)
    display_stage("AFTER CONSTANT FOLDING", folded_tac)

    # Pass 2: Loop-Invariant Code Motion
    hoisted_tac = optimizer.loop_invariant_code_motion(folded_tac)
    display_stage("AFTER LOOP-INVARIANT CODE MOTION", hoisted_tac)

    # Pass 3: Dead Code Elimination
    final_tac = optimizer.dead_code_elimination(hoisted_tac)
    display_stage("AFTER DEAD CODE ELIMINATION", final_tac)

    # Verify that the complete optimizer pipeline produces the same result.
    pipeline_result = optimizer.optimize(original_tac)

    assert pipeline_result == final_tac, (
        "The individual optimization passes do not match the complete pipeline."
    )

    print("\n" + "=" * 60)
    print("OPTIMIZATION DEMONSTRATION COMPLETED SUCCESSFULLY")
    print("=" * 60)


if __name__ == "__main__":
    main()
