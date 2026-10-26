"""Mechanical production full-state binary codec; Journal supplies durability."""

from az03_native.replay_codec import save_closure


def state_codec_source(types):
    closure = save_closure(types, roots=("AZState",))
    lines = ["// Generated full AZState codec. Regenerate with state_codec_source.",
             "// Binary decoding alone never grants ownership or trading authority.",
             "#ifndef AZ03_STATE_CODEC_MQH", "#define AZ03_STATE_CODEC_MQH",
             '#include "Types.mqh"', '#include "BinaryIO.mqh"']
    methods = {"bool": "Bool", "int": "Int", "long": "Long", "double": "Double",
               "string": "Text"}
    def minimum_width(kind):
        if kind in methods:
            return 8 if kind in ("long", "double") else 4
        return sum(4 if size == "" else minimum_width(child) * (1 if size is None else int(size))
                   for child, _, size in closure[kind])
    for kind, fields in closure.items():
        lines += [f"bool AZStateCode{kind}(CAZBinaryIO &io,{kind} &v)", "{"]
        for primitive, name, size in fields:
            def call(value, primitive=primitive):
                return (f"io.{methods[primitive]}({value})" if primitive in methods
                        else f"AZStateCode{primitive}(io,{value})")
            target = "v." + name
            if size is None:
                lines.append(f"   if(!{call(target)}) return false;")
            else:
                if size == "":
                    lines += [f"   int n_{name}=ArraySize({target});",
                              f"   if(!io.Length(n_{name},{minimum_width(primitive)}))"
                              " return false;",
                              f"   if(io.Reading() && ArrayResize({target},n_{name})!=n_{name})"
                              " return false;"]
                bound = "n_" + name if size == "" else size
                lines.append(f"   for(int i=0;i<{bound};i++) if(!{call(target + '[i]')})"
                             " return false;")
        lines += ["   return io.Good();", "}"]
    lines += ["#endif", ""]
    return "\n".join(lines)
