# Syntax-Directed Translation

## Overview

The Syntax-Directed Translation module converts Zara Abstract Syntax Tree (AST) nodes into structured intermediate instructions.

It uses synthesized values to generate temporary variables and labels while translating expressions and control structures.

## Implementation

The main implementation is in `translator.py`.

The module provides the `SyntaxDirectedTranslator` class, which exposes the following methods:

- `translate(ast)` - Translates a complete Program AST or an individual statement.
- `translate_statement(node)` - Translates statements and declarations.
- `translate_expression(node)` - Translates expressions and returns their resulting value.
- `new_temp()` - Generates temporary variable names.
- `new_label()` - Generates labels for control flow.
- `emit()` - Adds an intermediate instruction to the instruction list.

## Intermediate Instruction Format

Each generated instruction is represented as a dictionary containing four fields:

```python
{
    "op": "ADD",
    "arg1": "10",
    "arg2": "5",
    "result": "t1"
}
```

The fields represent:

- `op`: Operation to perform.
- `arg1`: First operand.
- `arg2`: Second operand.
- `result`: Destination or result value.

## Supported Translation Features

### 1. Variable declarations and assignments

- Scalar variable initialization.
- Variable assignment.
- Array creation.
- Stack creation.

### 2. Arithmetic and logical expressions

Arithmetic operators:
- Addition (`+`)
- Subtraction (`-`)
- Multiplication (`*`)
- Division (`/`)
- Modulus (`%`)

Relational operators:
- Greater than (`>`)
- Less than (`<`)
- Greater than or equal (`>=`)
- Less than or equal (`<=`)
- Equal (`==`)
- Not equal (`!=`)

Logical operators:
- AND (`&&`)
- OR (`||`)

Unary operators:
- Negation (`-`)
- Logical NOT (`!`)

### 3. Control structures

- If statements.
- If-else statements.
- For loops.
- Do-while loops.

Labels and conditional jumps are generated to represent program control flow.

### 4. Functions

- Function declarations.
- Parameter declarations.
- Function calls.
- Argument passing.
- Return statements.
- Built-in input function (input()).

### 5. Arrays

- Array creation.
- Array element access.
- Array element assignment.
- Increment and decrement of array elements.

### 6. Stacks and member access

- Stack creation.
- Push operations.
- Pop operations.
- Peek operations.
- Generic member access and assignment.
- Increment and decrement of member values.

### 7. Output

Print statements are translated into `PRINT` instructions.

## Instruction Operations

The translator generates operations including:

| Category | Operations |
|---|---|
| Arithmetic | `ADD`, `SUB`, `MUL`, `DIV`, `MOD` |
| Comparison | `GT`, `LT`, `GTE`, `LTE`, `EQ`, `NEQ` |
| Logical | `AND`, `OR`, `NOT`, `NEG` |
| Assignment | `ASSIGN` |
| Control flow | `IF_FALSE`, `GOTO`, `LABEL` |
| Functions | `FUNCTION`, `PARAM`, `ARG`, `CALL`, `RETURN`, `END_FUNCTION` |
| Arrays | `ARRAY_CREATE`, `ARRAY_LOAD`, `ARRAY_STORE` |
| Stacks | `STACK_CREATE`, `STACK_PUSH`, `STACK_POP`, `STACK_PEEK` |
| Members | `MEMBER_LOAD`, `MEMBER_STORE` |
| Output | `PRINT` |
| Input | INPUT |

## Example

Zara source code:

```zara
Integer x = 10 + 5;
print(x);
```

Generated intermediate instructions:

```python
[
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
    },
    {
        "op": "PRINT",
        "arg1": "x",
        "arg2": None,
        "result": None
    }
]
```

## Running Tests

From the project root, run:

```powershell
python -m unittest discover -s src/syntax-directed-translation -v
```

The test suite checks expression translation, assignments, arrays, stacks, functions, loops, conditional statements, logical expressions, and integration with the lexer and parser.

## Dependencies

The translator uses the Zara AST produced by the parser.

The integration pipeline uses:

- `src/lexer/lexer.py`
- `src/parser/recursive_descent.py`
- `src/syntax-directed-translation/translator.py`
