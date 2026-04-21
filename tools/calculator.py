"""Tool 2: Calculator — deterministic math, no LLM involvement."""
import ast
import math
import operator
from langchain_core.tools import tool

# Safe operators only
SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

SAFE_FUNCS = {
    "round": round,
    "abs": abs,
    "sqrt": math.sqrt,
    "ceil": math.ceil,
    "floor": math.floor,
}


def _safe_eval(node):
    """Recursively evaluate AST nodes safely."""
    if isinstance(node, ast.Constant):
        return node.value
    elif isinstance(node, ast.BinOp):
        op = SAFE_OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Unsupported operator: {type(node.op)}")
        return op(_safe_eval(node.left), _safe_eval(node.right))
    elif isinstance(node, ast.UnaryOp):
        op = SAFE_OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Unsupported operator: {type(node.op)}")
        return op(_safe_eval(node.operand))
    elif isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id in SAFE_FUNCS:
            args = [_safe_eval(a) for a in node.args]
            return SAFE_FUNCS[node.func.id](*args)
        raise ValueError(f"Unsupported function: {node.func.id if isinstance(node.func, ast.Name) else 'unknown'}")
    else:
        raise ValueError(f"Unsupported expression type: {type(node)}")


@tool
def calculator_tool(expression: str) -> str:
    """
    Perform precise mathematical calculations for trade operations.
    Use for: freight costs, profit margins, tariff calculations, unit conversions,
    total order values, weight calculations, percentage computations.
    
    Examples:
    - "500 * 25.50" → total cost of 500 units at £25.50 each
    - "1250000 * 0.175" → 17.5% tariff on £1,250,000 order
    - "45000 / 1000 * 18.50" → shipping cost per tonne for bulk cargo
    
    Input: a mathematical expression as a string.
    """
    try:
        expression = expression.strip()
        # Remove any trailing explanation text after the number expression
        tree = ast.parse(expression, mode='eval')
        result = _safe_eval(tree.body)
        # Format result nicely
        if isinstance(result, float):
            if result == int(result):
                return str(int(result))
            return f"{result:,.4f}".rstrip('0').rstrip('.')
        return f"{result:,}" if isinstance(result, int) else str(result)
    except ZeroDivisionError:
        return "Error: Division by zero"
    except Exception as e:
        return f"Calculation error: {str(e)}. Please provide a valid mathematical expression."
