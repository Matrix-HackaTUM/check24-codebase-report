import re
from functools import lru_cache

PRECISE = {"Java": "java", "TypeScript": "ts"}
GRAMMARS = {
    "Python": "python", "Go": "go", "Kotlin": "kotlin", "Rust": "rust", "C#": "csharp", "PHP": "php",
    "Ruby": "ruby", "JavaScript": "javascript", "JSX": "javascript", "Scala": "scala", "Swift": "swift",
    "C++": "cpp", "C++ Header": "cpp", "C": "c", "C Header": "c", "Dart": "dart", "Elixir": "elixir",
    "Lua": "lua", "Haskell": "haskell", "Objective-C": "objc", "Clojure": "clojure", "Erlang": "erlang",
    "OCaml": "ocaml", "Julia": "julia", "R": "r", "Perl": "perl", "Zig": "zig", "Groovy": "groovy",
    "Elm": "elm", "F#": "fsharp", "Solidity": "solidity",
}
NOT_CODE = {
    "HTML", "CSS", "Sass", "SCSS", "LESS", "Stylus", "Freemarker Template", "Shell", "BASH", "Zsh", "Fish",
    "Batch", "PowerShell", "Makefile", "CMake", "Dockerfile", "Gradle", "Autoconf", "SQL", "Protocol Buffers",
    "Document Type Definition", "Jinja", "Handlebars", "Mustache", "Twig", "Velocity Template Language",
    "Thrift", "Nix", "Terraform", "HCL", "MDX", "TypeScript Typings", "CloudFormation (YAML)",
    "CloudFormation (JSON)", "Smarty Template", "Razor", "XAML", "Bazel", "Starlark", "Meson", "Puppet",
    "Systemd", "Cypher", "MSBuild", "nuspec", "Mako", "Visual Studio Solution", "Visual Studio Project", "Nginx", "Ansible", "Jenkins Buildfile", "Gherkin Specification", "GraphQL",
}

CLASS_TYPES = {
    "class_definition", "class_declaration", "class_specifier", "struct_specifier", "struct_item", "enum_item",
    "trait_item", "interface_declaration", "enum_declaration", "object_declaration", "type_spec",
    "protocol_declaration", "record_declaration", "struct_declaration", "trait_declaration", "trait_definition",
    "object_definition", "class", "module",
}
FUNCTION_TYPES = {
    "function_definition", "function_declaration", "method_declaration", "method_definition", "function_item",
    "method", "singleton_method", "constructor_declaration", "function_signature_item",
}
BRANCH_TYPES = {
    "if_statement", "if_expression", "elif_clause", "else_if_clause", "for_statement", "for_in_statement",
    "for_expression", "while_statement", "while_expression", "do_statement", "case_clause", "switch_case",
    "match_arm", "when_entry", "catch_clause", "except_clause", "rescue", "conditional_expression",
    "ternary_expression", "loop_expression", "if", "unless", "while", "until", "for", "when", "elsif",
    "expression_case", "type_case", "communication_case", "case_statement", "switch_section",
}
SHORT_CIRCUIT = {"&&", "||", "and", "or", "?:", "??"}
IDENT_TYPES = {
    "identifier", "type_identifier", "constant", "simple_identifier", "name", "property_identifier",
    "field_identifier", "namespace_identifier",
}
MARKER_TYPES = {"decorator", "attribute", "annotation", "marker_annotation", "attribute_item", "attribute_list"}
BASE_FIELDS = ("superclasses", "superclass", "base_list", "base_clause", "bases", "delegation_specifiers",
               "class_heritage", "extends_clause", "supertype")
BODY_TYPES = {"block", "class_body", "declaration_list", "body_statement", "enum_body", "field_declaration_list",
              "compound_statement", "statement_block", "function_body"}
MEMBER_FIELDS = {"member_access_expression": "name", "selector_expression": "field", "member_expression": "property",
                 "attribute": "attribute", "field_expression": "field", "conditional_access_expression": "name"}
HIDDEN_SUBTREES = {"package_clause", "package_header", "package_declaration", "using_directive"}
NAME_TYPES = ("identifier", "type_identifier", "constant", "simple_identifier", "name", "property_identifier",
              "field_identifier", "word")
MAX_NAME = 80


def grammar_for(scc_language: str) -> str | None:
    grammar = GRAMMARS.get(scc_language)
    return grammar if grammar and _loads(grammar) else None


def language_key(scc_language: str) -> str | None:
    if scc_language in NOT_CODE:
        return None
    if scc_language in PRECISE:
        return PRECISE[scc_language]
    return grammar_for(scc_language) or re.sub(r"[^a-z0-9]+", "_", scc_language.lower()).strip("_") or None


@lru_cache(maxsize=None)
def _loads(grammar: str) -> bool:
    try:
        from tree_sitter_language_pack import get_parser

        get_parser(grammar)
        return True
    except (ImportError, LookupError):
        return False


@lru_cache(maxsize=None)
def _parser(grammar: str):
    from tree_sitter_language_pack import get_parser

    return get_parser(grammar)


def syntax_tree(src: bytes, grammar: str):
    return _parser(grammar).parse(src)


def parse(src: bytes, grammar: str) -> dict:
    root = _parser(grammar).parse(src).root_node
    types: list[dict] = []
    functions: list[dict] = []
    refs: dict[str, list[int]] = {}
    markers: set[str] = set()
    declared: set[int] = set()
    stack = [(root, None)]
    while stack:
        node, owner = stack.pop()
        kind = node.type
        if node.id in declared or kind in HIDDEN_SUBTREES:
            continue
        if _declares(kind):
            named = node.child_by_field_name("name")
            if named is not None:
                declared.add(named.id)
        if kind in MEMBER_FIELDS:
            member = node.child_by_field_name(MEMBER_FIELDS[kind])
            if member is not None:
                declared.add(member.id)
        if kind in IDENT_TYPES and node.child_count == 0:
            name = _text(src, node)
            if 1 < len(name) <= MAX_NAME:
                entry = refs.setdefault(name, [0, node.start_point[0] + 1])
                entry[0] += 1
                entry[1] = min(entry[1], node.start_point[0] + 1)
            continue
        child_owner = owner
        if kind in CLASS_TYPES and node.named_child_count:
            name = _name(src, node)
            if name:
                t = _type(src, node, name, grammar)
                t["annotations"] = _markers(src, node)
                t["extends"] = _bases(src, node)
                markers.update(t["annotations"])
                types.append(t)
                child_owner = len(types) - 1
        elif kind in FUNCTION_TYPES or _is_named_lambda(node):
            name = _name(src, node)
            if name:
                markers.update(_markers(src, node))
                fn = _function(src, node, name, grammar)
                if owner is None:
                    functions.append(fn)
                else:
                    t = types[owner]
                    t["functions"].append(fn)
                    t["methods"] += 1
                    if fn["public"]:
                        t["public_methods"] += 1
                        t["documentable_methods"] += 1
                        t["documented_methods"] += _documented(src, node, grammar)
        for child in reversed(node.children):
            stack.append((child, child_owner))
    types.sort(key=lambda t: (t["start_line"], t["name"]))
    functions.sort(key=lambda f: (f["start_line"], f["name"]))
    return {"imports": [], "types": types, "functions": functions, "refs": refs, "markers": sorted(markers)}


def _markers(src: bytes, node) -> list[str]:
    heads = [c for c in node.children if c.type not in BODY_TYPES and c.type not in CLASS_TYPES | FUNCTION_TYPES]
    if node.parent is not None and node.parent.type == "decorated_definition":
        heads += [c for c in node.parent.children if c.type == "decorator"]
    prev = node.prev_named_sibling
    while prev is not None and prev.type in MARKER_TYPES:
        heads.append(prev)
        prev = prev.prev_named_sibling
    found, stack = set(), heads
    while stack:
        n = stack.pop()
        if n.type in MARKER_TYPES and (n.type != "attribute" or n.parent.type in ("attribute_list", "attribute_item")):
            name = _marker_name(src, n)
            if name:
                found.add(name)
            continue
        if n.type not in BODY_TYPES:
            stack.extend(n.children)
    return sorted(found)


def _marker_name(src: bytes, node) -> str | None:
    text = _text(src, node).lstrip("@#[ \n\t").split("(", 1)[0].split("]", 1)[0].strip()
    text = text.split(":", 1)[-1].strip() if text.startswith(("get:", "field:", "param:")) else text
    return text if text and len(text) <= MAX_NAME and " " not in text else None


def _bases(src: bytes, node) -> list[str]:
    found = []
    for field in BASE_FIELDS:
        base = node.child_by_field_name(field)
        if base is None:
            base = next((c for c in node.children if c.type == field), None)
        if base is None:
            continue
        stack = [base]
        while stack:
            n = stack.pop()
            if n.type in ("attribute", "scoped_identifier", "qualified_name", "user_type", "member_expression",
                          "scoped_type_identifier", "qualified_identifier"):
                found.append(_text(src, n))
                continue
            if n.type in NAME_TYPES and n.child_count == 0:
                found.append(_text(src, n))
                continue
            stack.extend(reversed(n.children))
    return sorted(set(found))


def _type(src: bytes, node, name: str, grammar: str) -> dict:
    kind = node.type
    shape = ("interface" if any(k in kind for k in ("interface", "trait", "protocol")) else
             "enum" if "enum" in kind else "class")
    return {
        "name": name, "kind": shape, "start_line": node.start_point[0] + 1, "end_line": node.end_point[0] + 1,
        "annotations": [], "extends": [], "implements": [], "injects": [], "fields": [],
        "methods": 0, "public_methods": 0, "field_count": 0,
        "doc": bool(_documented(src, node, grammar)), "documentable_methods": 0, "documented_methods": 0,
        "functions": [],
    }


def _function(src: bytes, node, name: str, grammar: str) -> dict:
    public = not name.startswith("_") and (grammar != "go" or name[:1].isupper())
    return {
        "name": name, "start_line": node.start_point[0] + 1, "end_line": node.end_point[0] + 1,
        "complexity": 1 + _branches(src, node), "public": public, "static": False, "fields": [], "calls": [],
    }


def _branches(src: bytes, node) -> int:
    count, stack = 0, list(node.children)
    while stack:
        n = stack.pop()
        if n.is_named and n.type in BRANCH_TYPES:
            count += 1
        elif n.child_count == 0 and n.type in SHORT_CIRCUIT and n.parent is not None and n.parent.type != "string":
            count += 1
        stack.extend(n.children)
    return count


def _name(src: bytes, node) -> str | None:
    if node.type in ("variable_declarator", "pair"):
        named = node.child_by_field_name("name") or node.child_by_field_name("key")
        return _text(src, named) if named is not None else None
    named = node.child_by_field_name("name")
    if named is not None and named.child_count == 0:
        return _text(src, named)
    declarator = node.child_by_field_name("declarator")
    while declarator is not None:
        inner = declarator.child_by_field_name("declarator")
        if inner is None:
            break
        declarator = inner
    if declarator is not None and declarator.type in NAME_TYPES:
        return _text(src, declarator)
    if declarator is not None and declarator.type in ("qualified_identifier", "scoped_identifier"):
        return _text(src, declarator).rsplit("::", 1)[-1]
    for child in node.named_children:
        if child.type in NAME_TYPES:
            return _text(src, child)
    return None


def _declares(kind: str) -> bool:
    return ("declar" in kind or "definition" in kind or "parameter" in kind or kind == "keyword_argument"
            or kind.endswith("_item") or kind in ("class", "module", "method", "singleton_method"))


def _is_named_lambda(node) -> bool:
    if node.type != "variable_declarator":
        return False
    value = node.child_by_field_name("value")
    return value is not None and value.type in ("arrow_function", "function_expression", "function")


def _documented(src: bytes, node, grammar: str) -> int:
    prev = node.prev_named_sibling
    while prev is not None and prev.type in ("decorator", "attribute_item", "attribute", "annotation"):
        prev = prev.prev_named_sibling
    if prev is not None and "comment" in prev.type and prev.end_point[0] >= node.start_point[0] - 1:
        return 1
    if grammar == "python":
        body = node.child_by_field_name("body")
        first = body.named_children[0] if body is not None and body.named_child_count else None
        if first is not None and first.type == "expression_statement" and first.named_child_count:
            first = first.named_children[0]
        return int(first is not None and first.type == "string")
    return 0


def _text(src: bytes, node) -> str:
    return src[node.start_byte:node.end_byte].decode("utf-8", errors="replace")


MIN_FUNCTION_NAME = 6


def precision(lang: str) -> str:
    if lang in PRECISE.values():
        return "precise"
    return "names" if _loads(lang) else "files"


def files_only() -> dict:
    return {"imports": [], "types": [], "functions": [], "refs": {}}


def reference_edges(parsed: dict[str, dict], lang_of: dict[str, str]) -> dict[str, list[dict]]:
    owners: dict[tuple[str, str], set[str]] = {}
    for f, info in parsed.items():
        lang = lang_of[f]
        names = {t["name"] for t in info["types"] if "." not in t["name"]}
        names |= {fn["name"] for fn in info.get("functions", [])
                  if fn["public"] and len(fn["name"]) >= MIN_FUNCTION_NAME}
        for name in names:
            owners.setdefault((lang, name), set()).add(f)
    unique = {key: next(iter(files)) for key, files in owners.items() if len(files) == 1}
    edges = {}
    for f, info in parsed.items():
        lang = lang_of[f]
        found = []
        for name, (count, line) in sorted(info.get("refs", {}).items()):
            target = unique.get((lang, name))
            if target and target != f:
                found.append({"spec": name, "kind": "reference", "line": line, "status": "internal",
                              "target": target, "names": [name], "uses": count})
        edges[f] = sorted(found, key=lambda e: (e["line"], e["target"], e["spec"]))
    return edges
