from tree_sitter import Language, Parser

JAVA_TYPES = {
    "class_declaration": "class",
    "interface_declaration": "interface",
    "enum_declaration": "enum",
    "record_declaration": "record",
    "annotation_type_declaration": "annotation",
}
JAVA_NO_DESCEND = {"method_declaration", "constructor_declaration", "block", "lambda_expression"}

TS_TYPES = {
    "class_declaration": "class",
    "abstract_class_declaration": "class",
    "interface_declaration": "interface",
    "enum_declaration": "enum",
    "type_alias_declaration": "type",
}

INJECT_ANNOTATIONS = {"Autowired", "Inject", "Resource"}
TYPE_NODES = {"type_identifier", "generic_type", "scoped_type_identifier"}

_parsers: dict[str, Parser] = {}


def parser_for(lang: str) -> Parser:
    if lang not in _parsers:
        if lang == "java":
            import tree_sitter_java as grammar

            language = Language(grammar.language())
        else:
            import tree_sitter_typescript as grammar

            language = Language(grammar.language_tsx() if lang == "tsx" else grammar.language_typescript())
        _parsers[lang] = Parser(language)
    return _parsers[lang]


def parse_file(job: tuple[str, str, str]) -> tuple[str, dict]:
    rel, abspath, lang = job
    with open(abspath, "rb") as f:
        src = f.read()
    if lang == "java":
        return rel, parse_java(src)
    return rel, parse_ts(src, tsx=rel.endswith(".tsx"))


def _text(src: bytes, node) -> str:
    return src[node.start_byte:node.end_byte].decode("utf-8", errors="replace")


def _line(node) -> int:
    return node.start_point[0] + 1


def _span(node) -> tuple[int, int]:
    return node.start_point[0] + 1, node.end_point[0] + 1


def parse_java(src: bytes) -> dict:
    root = parser_for("java").parse(src).root_node
    package = ""
    imports = []
    for node in root.children:
        if node.type == "package_declaration":
            package = "".join(_text(src, node)[len("package"):].rstrip(";").split())
        elif node.type == "import_declaration":
            imports.append(_java_import(src, node))

    types: list[dict] = []
    _java_types(src, root, "", types)
    return {"package": package, "imports": imports, "types": types, "refs": _java_refs(src, root)}


def _java_import(src: bytes, node) -> dict:
    body = _text(src, node)[len("import"):].strip().rstrip(";").strip()
    kind = "import"
    if body.startswith("static"):
        kind = "static"
        body = body[len("static"):]
    return {"spec": "".join(body.split()), "line": _line(node), "kind": kind}


def _java_types(src: bytes, node, prefix: str, out: list) -> None:
    for child in node.children:
        if child.type in JAVA_TYPES:
            name_node = child.child_by_field_name("name")
            if name_node is None:
                continue
            name = prefix + _text(src, name_node)
            start, end = _span(child)
            out.append({
                "name": name, "kind": JAVA_TYPES[child.type], "start_line": start, "end_line": end,
                **_java_type_detail(src, child),
            })
            _java_types(src, child, name + ".", out)
        elif child.type not in JAVA_NO_DESCEND:
            _java_types(src, child, prefix, out)


def _java_type_detail(src: bytes, node) -> dict:
    extends, implements, injects, fields = [], [], [], []
    modifiers = _first_child(node, "modifiers")
    annotations = _annotations(src, modifiers)
    superclass = node.child_by_field_name("superclass")
    if superclass is not None:
        extends += _head_types(src, superclass)
    extends_interfaces = _first_child(node, "extends_interfaces")
    if extends_interfaces is not None:
        extends += _head_types(src, extends_interfaces)
    interfaces = node.child_by_field_name("interfaces")
    if interfaces is not None:
        implements += _head_types(src, interfaces)
    if node.type == "record_declaration" and node.child_by_field_name("parameters") is not None:
        fields += _all_types(src, node.child_by_field_name("parameters"))

    methods = public_methods = field_count = 0
    is_interface = node.type in ("interface_declaration", "annotation_type_declaration")
    body = node.child_by_field_name("body")
    members = list(body.named_children) if body is not None else []
    for member in list(members):
        if member.type == "enum_body_declarations":
            members.extend(member.named_children)
    for member in members:
        mods = _text(src, _first_child(member, "modifiers")) if _first_child(member, "modifiers") else ""
        if member.type == "field_declaration":
            field_count += 1
            types = _all_types(src, member.child_by_field_name("type"))
            fields += types
            if INJECT_ANNOTATIONS & set(_annotations(src, _first_child(member, "modifiers"))):
                injects += _head_types(src, member.child_by_field_name("type"))
        elif member.type == "method_declaration":
            methods += 1
            if "public" in mods.split() or (is_interface and "private" not in mods.split()):
                public_methods += 1
        elif member.type == "constructor_declaration":
            params = member.child_by_field_name("parameters")
            if params is not None:
                for param in params.named_children:
                    if param.child_by_field_name("type") is not None:
                        injects += _head_types(src, param.child_by_field_name("type"))
    return {
        "annotations": annotations,
        "extends": _unique(extends),
        "implements": _unique(implements),
        "injects": _unique(injects),
        "fields": _unique(fields),
        "methods": methods,
        "public_methods": public_methods,
        "field_count": field_count,
    }


def _first_child(node, type_: str):
    for child in node.children:
        if child.type == type_:
            return child
    return None


def _annotations(src: bytes, modifiers) -> list[str]:
    if modifiers is None:
        return []
    names = []
    for child in modifiers.named_children:
        if child.type in ("marker_annotation", "annotation"):
            name = child.child_by_field_name("name")
            if name is not None:
                names.append(_text(src, name).rsplit(".", 1)[-1])
    return names


def _head_types(src: bytes, node) -> list[str]:
    if node is None:
        return []
    found, stack = [], [node]
    while stack:
        current = stack.pop()
        if current.type in TYPE_NODES:
            found.append(_type_head(src, current))
        else:
            stack.extend(reversed(current.named_children))
    return found


def _type_head(src: bytes, node) -> str:
    if node.type == "generic_type":
        node = node.named_children[0]
    return _text(src, node).rsplit(".", 1)[-1]


def _all_types(src: bytes, node) -> list[str]:
    if node is None:
        return []
    found, stack = [], [node]
    while stack:
        current = stack.pop()
        if current.type == "type_identifier":
            found.append(_text(src, current))
        elif current.type == "scoped_type_identifier":
            found.append(_text(src, current).rsplit(".", 1)[-1])
        else:
            stack.extend(current.named_children)
    return found


def _unique(items: list[str]) -> list[str]:
    return sorted(set(items))


def _java_refs(src: bytes, root) -> dict[str, int]:
    refs: dict[str, int] = {}
    stack = [root]
    while stack:
        node = stack.pop()
        if node.type in ("type_identifier", "identifier"):
            name = _text(src, node)
            if name[:1].isupper():
                line = _line(node)
                if name not in refs or line < refs[name]:
                    refs[name] = line
        elif node.type not in ("package_declaration", "import_declaration"):
            stack.extend(node.children)
    return refs


def parse_ts(src: bytes, tsx: bool = False) -> dict:
    root = parser_for("tsx" if tsx else "ts").parse(src).root_node
    imports = []
    types = []
    stack = [root]
    while stack:
        node = stack.pop()
        if node.type == "import_statement":
            _add_ts_import(src, node.child_by_field_name("source"), "import", imports, node)
        elif node.type == "export_statement" and node.child_by_field_name("source"):
            _add_ts_import(src, node.child_by_field_name("source"), "reexport", imports)
        elif node.type == "call_expression":
            fn = node.child_by_field_name("function")
            args = node.child_by_field_name("arguments")
            if fn is not None and fn.type == "import" and args is not None and args.named_child_count:
                _add_ts_import(src, args.named_children[0], "dynamic", imports)
        if node.type in TS_TYPES and _is_top_level(node):
            name_node = node.child_by_field_name("name")
            if name_node is not None:
                start, end = _span(node)
                types.append({
                    "name": _text(src, name_node), "kind": TS_TYPES[node.type], "start_line": start, "end_line": end,
                    **_ts_type_detail(src, node),
                })
        stack.extend(node.children)
    imports.sort(key=lambda i: (i["line"], i["spec"], i["kind"]))
    types.sort(key=lambda t: (t["start_line"], t["name"]))
    return {"imports": imports, "types": types}


def _add_ts_import(src: bytes, source, kind: str, out: list, statement=None) -> None:
    if source is None or source.type not in ("string", "template_string"):
        return
    spec = _text(src, source)[1:-1]
    if "${" in spec:
        return
    entry = {"spec": spec, "line": _line(source), "kind": kind}
    if statement is not None:
        entry["names"] = _ts_import_names(src, statement)
        entry["type_only"] = any(child.type == "type" for child in statement.children)
    out.append(entry)


def _ts_import_names(src: bytes, statement) -> list[str]:
    clause = _first_child(statement, "import_clause")
    if clause is None:
        return []
    names = []
    for child in clause.named_children:
        if child.type == "identifier":
            names.append(_text(src, child))
        elif child.type == "named_imports":
            for spec in child.named_children:
                local = spec.child_by_field_name("alias") or spec.child_by_field_name("name")
                original = spec.child_by_field_name("name")
                if local is not None:
                    names.append(_text(src, local))
                if original is not None and original is not local:
                    names.append(_text(src, original))
    return _unique(names)


def _ts_type_detail(src: bytes, node) -> dict:
    if node.type == "type_alias_declaration":
        return {}
    decorators = [d for d in node.children if d.type == "decorator"]
    if node.parent is not None and node.parent.type == "export_statement":
        decorators += [d for d in node.parent.children if d.type == "decorator"]
    extends, implements, injects, fields = [], [], [], []
    for clause in _walk_types(node, ("extends_clause", "implements_clause", "extends_type_clause"), stop="class_body"):
        if clause.type == "extends_clause":
            value = clause.child_by_field_name("value")
            if value is not None:
                extends.append(_text(src, value).rsplit(".", 1)[-1])
        elif clause.type == "implements_clause":
            implements += _head_types(src, clause)
        else:
            extends += _head_types(src, clause)

    methods = public_methods = field_count = 0
    body = node.child_by_field_name("body")
    for member in body.named_children if body is not None else []:
        if member.type in ("public_field_definition", "property_signature"):
            field_count += 1
            fields += _all_types(src, member.child_by_field_name("type"))
            value = member.child_by_field_name("value")
            if value is not None and value.type == "call_expression":
                injects += _inject_call(src, value)
        elif member.type in ("method_definition", "method_signature"):
            name = member.child_by_field_name("name")
            if name is not None and _text(src, name) == "constructor":
                params = member.child_by_field_name("parameters")
                for param in params.named_children if params is not None else []:
                    injects += _head_types(src, param.child_by_field_name("type"))
                continue
            methods += 1
            access = _first_child(member, "accessibility_modifier")
            hidden = access is not None and _text(src, access) in ("private", "protected")
            if not hidden and not (name is not None and _text(src, name).startswith("#")):
                public_methods += 1
    return {
        "annotations": _unique([_decorator_name(src, d) for d in decorators]),
        "extends": _unique(extends),
        "implements": _unique(implements),
        "injects": _unique(injects),
        "fields": _unique(fields),
        "methods": methods,
        "public_methods": public_methods,
        "field_count": field_count,
    }


def _walk_types(node, types: tuple, stop: str):
    stack = list(node.children)
    while stack:
        current = stack.pop()
        if current.type in types:
            yield current
        elif current.type != stop:
            stack.extend(current.children)


def _inject_call(src: bytes, call) -> list[str]:
    fn = call.child_by_field_name("function")
    args = call.child_by_field_name("arguments")
    if fn is None or _text(src, fn) != "inject" or args is None or not args.named_children:
        return []
    return [_text(src, args.named_children[0]).rsplit(".", 1)[-1]]


def _decorator_name(src: bytes, decorator) -> str:
    target = decorator.named_children[0] if decorator.named_children else decorator
    if target.type == "call_expression":
        target = target.child_by_field_name("function") or target
    return _text(src, target).rsplit(".", 1)[-1]


def _is_top_level(node) -> bool:
    parent = node.parent
    if parent is not None and parent.type == "export_statement":
        parent = parent.parent
    return parent is not None and parent.type == "program"
