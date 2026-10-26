"""Mechanical test-codec generation for the reviewed pure-strategy Save closure."""

import re

ROOTS = (
    "AZStrategyCheckpoint",
    "AZH1Checkpoint",
    "AZLiquidityCheckpoint",
    "AZIfvgCheckpoint",
    "AZOBCheckpoint",
)


def save_closure(source, roots=ROOTS):
    source = re.sub(r"//[^\n]*", "", source)
    structs = {}
    for match in re.finditer(r"struct (AZ\w+)\s*\{", source):
        kind = match[1]
        end = source.index("};", match.end())
        body = source[match.end() : end]
        body = body.split(kind + "()", 1)[0]
        fields = []
        for declaration in body.split(";"):
            declaration = declaration.strip()
            if not declaration:
                continue
            primitive, members = declaration.split(None, 1)
            if primitive not in {
                "bool",
                "int",
                "long",
                "double",
                "string",
            } and not primitive.startswith("AZ"):
                raise ValueError("unsupported codec member declaration: " + declaration)
            for member in members.split(","):
                name = re.fullmatch(r"(\w+)(?:\[(\d*)\])?", member.strip())
                if not name:
                    raise ValueError("unsupported codec member: " + member)
                fields.append((primitive, name[1], name[2]))
        structs[kind] = fields
    result = {}

    def visit(kind):
        if kind in result:
            return
        for child, _, _ in structs[kind]:
            if child.startswith("AZ"):
                visit(child)
        result[kind] = structs[kind]

    for kind in roots:
        visit(kind)
    return result


def codec_source(types):
    closure = save_closure(types)
    lines = [
        "// Generated test-only pure-strategy codec. Not production durability/migration.",
        "// Every reviewed Save member is encoded, including absent optional payloads.",
        "#ifndef AZ03_REPLAY_CODEC_MQH",
        "#define AZ03_REPLAY_CODEC_MQH",
        '#include "ReplayIO.mqh"',
    ]
    methods = {"bool": "Bool", "int": "Int", "long": "Long", "double": "Double", "string": "Text"}
    for kind, fields in closure.items():
        lines += [f"bool AZReplayCode{kind}(CAZReplayIO &io,{kind} &v)", "{"]
        for primitive, name, size in fields:
            target = "v." + name
            call = (
                (lambda value, primitive=primitive: f"io.{methods[primitive]}({value})")
                if primitive in methods
                else (lambda value, child=primitive: f"AZReplayCode{child}(io,{value})")
            )
            if size is None:
                lines.append(f"   if(!{call(target)}) return false;")
            else:
                if size == "":
                    lines += [
                        f"   int n_{name}=ArraySize({target});",
                        f"   if(!io.Length(n_{name})) return false;",
                        f"   if(io.Reading() && ArrayResize({target},n_{name})!=n_{name})"
                        " return false;",
                    ]
                    bound = f"n_{name}"
                else:
                    bound = size
                lines += [
                    f"   for(int i=0;i<{bound};i++) if(!{call(target + '[i]')}) return false;"
                ]
        lines += [
            "   return io.Good();",
            "}",
            f"bool AZReplayEqual{kind}(const {kind} &a,const {kind} &b)",
            "{",
        ]
        for primitive, name, size in fields:
            expression = (
                (lambda x, y: f"{x}!={y}")
                if primitive in methods
                else (lambda x, y, child=primitive: f"!AZReplayEqual{child}({x},{y})")
            )
            a, b = "a." + name, "b." + name
            if size is None:
                lines += [f"   if({expression(a, b)}) return false;"]
            else:
                if size == "":
                    lines += [f"   if(ArraySize({a})!=ArraySize({b})) return false;"]
                bound = f"ArraySize({a})" if size == "" else size
                lines += [
                    f"   for(int i=0;i<{bound};i++) if({expression(a + '[i]', b + '[i]')})"
                    " return false;"
                ]
        lines += ["   return true;", "}"]
    lines += ["bool AZReplayCodeState(CAZReplayIO &io,AZState &v)", "{"]
    for kind, member in zip(
        ROOTS, ("strategy", "h1", "liquidity", "ifvg", "order_block"), strict=True
    ):
        lines += [f"   if(!AZReplayCode{kind}(io,v.{member})) return false;"]
    lines += [
        "   return io.Good();",
        "}",
        "bool AZReplayEqualState(const AZState &a,const AZState &b)",
        "{",
    ]
    for kind, member in zip(
        ROOTS, ("strategy", "h1", "liquidity", "ifvg", "order_block"), strict=True
    ):
        lines += [f"   if(!AZReplayEqual{kind}(a.{member},b.{member})) return false;"]
    lines += ["   return true;", "}", "#endif", ""]
    return "\n".join(lines)
