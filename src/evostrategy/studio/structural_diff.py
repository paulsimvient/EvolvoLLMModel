"""Read-only source comparison of historical standalone mathematical programs.

ASTs are syntactic evidence only, not semantic equivalence, fitness, or
execution. No generated code is imported, compiled for execution or run.
"""
from __future__ import annotations

import ast
import copy
import difflib
from collections import Counter
from typing import Any

MAX_SOURCE = 100_000
MAX_ROWS = 400
MAX_OUTLINE = 160


class _MaskNumbers(ast.NodeTransformer):
    def visit_Constant(self,node):
        if type(node.value) in (int,float,complex):
            return ast.copy_location(ast.Constant(value=0),node)
        return node


def _outline(tree: ast.AST) -> dict:
    nodes=[]
    pending=[(tree,0)]
    while pending and len(nodes)<MAX_OUTLINE:
        node,depth=pending.pop()
        label=type(node).__name__
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):
            label+=" "+node.name
        nodes.append({"depth":depth,"label":label,"line":getattr(node,"lineno",None)})
        pending.extend((child,depth+1) for child in reversed(list(ast.iter_child_nodes(node))))
    return {"nodes":nodes,"truncated":bool(pending)}


def compare_source(parent: str, child: str) -> dict[str, Any]:
    if len(parent)>MAX_SOURCE or len(child)>MAX_SOURCE:
        return {"status":"unavailable","reason":"source exceeds static comparison limit","source_executed":False}
    a,b=parent.splitlines(),child.splitlines()
    rows=[]
    truncated=False
    for kind,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        for offset in range(max(j-i,l-k)):
            if len(rows)>=MAX_ROWS:
                truncated=True
                break
            rows.append({"kind":kind,"parent_line":i+offset+1 if i+offset<j else None,
                         "child_line":k+offset+1 if k+offset<l else None,
                         "parent_text":a[i+offset] if i+offset<j else None,
                         "child_text":b[k+offset] if k+offset<l else None})
        if truncated: break
    result={"status":"available","source_executed":False,"rows":rows,"rows_truncated":truncated,
            "classification":"unavailable","note":"Static syntax only; no semantic equivalence, runtime behavior or improvement inferred."}
    try:
        ta,tb=ast.parse(parent),ast.parse(child)
        da,db=ast.dump(ta,include_attributes=False),ast.dump(tb,include_attributes=False)
        if parent==child: kind="identical_source"
        elif da==db: kind="same_parsed_ast"
        elif ast.dump(_MaskNumbers().visit(copy.deepcopy(ta)))==ast.dump(_MaskNumbers().visit(copy.deepcopy(tb))):
            kind="numeric_literal_only_ast_difference"
        else: kind="other_ast_difference"
        ca,cb=Counter(type(n).__name__ for n in ast.walk(ta)),Counter(type(n).__name__ for n in ast.walk(tb))
        result.update({"classification":kind,"parent_outline":_outline(ta),"child_outline":_outline(tb),
                       "node_type_changes":[{"node_type":k,"parent_count":ca[k],"child_count":cb[k]}
                                            for k in sorted(set(ca)|set(cb)) if ca[k]!=cb[k]]})
    except (SyntaxError,ValueError,RecursionError,OverflowError):
        result["classification"]="parse_unavailable"
    return result
