


from dataclasses import dataclass
from typing import List, Union, Dict

SSMLNode = Union["SSMLText", "SSMLTag"]


@dataclass
class SSMLTag:
    name: str
    attributes: dict[str, str]
    children: list[SSMLNode]

    def __init__(
        self, name: str, attributes: Dict[str, str] = {}, children: List[SSMLNode] = []
    ):
        self.name = name
        self.attributes = attributes
        self.children = children


@dataclass
class SSMLText:
    text: str

    def __init__(self, text: str):
        self.text = text


def parseSSML(ssml: str) -> SSMLNode:
    # Simple hand-rolled XML-like parser limited to the needs of the tests.
    i = 0
    s = ssml
    n = len(s)

    def skip_ws():
        nonlocal i
        while i < n and s[i].isspace():
            i += 1

    def parse_name():
        nonlocal i
        skip_ws()
        start = i
        while i < n and (s[i].isalnum() or s[i] in [':', '-']):
            i += 1
        if start == i:
            return None
        return s[start:i]

    def parse_attributes():
        nonlocal i
        attrs: Dict[str, str] = {}
        while True:
            skip_ws()
            if i >= n or s[i] in ['>', '/']:
                break
            # parse attribute name
            name_start = i
            while i < n and (s[i].isalnum() or s[i] in [':', '-']):
                i += 1
            name = s[name_start:i]
            if name == "":
                raise Exception("Invalid attribute name")
            skip_ws()
            if i >= n or s[i] != '=':
                raise Exception("Invalid attribute format")
            i += 1
            skip_ws()
            if i >= n or s[i] != '"':
                raise Exception("Attribute values must be double quoted")
            i += 1
            val_start = i
            while i < n and s[i] != '"':
                # do not allow bare & fragments here; keep raw
                i += 1
            if i >= n:
                raise Exception("Unterminated attribute value")
            val = s[val_start:i]
            i += 1
            attrs[name] = val
        return attrs

    def parse_tag():
        nonlocal i
        # assumes current char is '<'
        if s[i] != '<':
            raise Exception("Expected '<' at start of tag")
        i += 1
        skip_ws()
        # closing tag
        if i < n and s[i] == '/':
            i += 1
            name = parse_name()
            if not name:
                raise Exception("Invalid closing tag")
            skip_ws()
            if i >= n or s[i] != '>':
                raise Exception("Invalid closing tag format")
            i += 1
            return ('close', name)

        # opening tag
        name = parse_name()
        if not name:
            raise Exception("Invalid tag name")
        attrs = parse_attributes()
        skip_ws()
        # self-closing tags not used in tests, but support '/>'
        self_close = False
        if i < n and s[i] == '/':
            i += 1
            self_close = True
        if i >= n or s[i] != '>':
            raise Exception("Invalid tag termination")
        i += 1
        return ('open', name, attrs, self_close)

    def parse_nodes(expected_close: str | None = None):
        nonlocal i
        nodes: list[SSMLNode] = []
        while i < n:
            if s[i] == '<':
                # peek next
                if i + 1 < n and s[i + 1] == '/':
                    # closing tag
                    tag = parse_tag()
                    if tag[0] != 'close':
                        raise Exception("Expected closing tag")
                    close_name = tag[1]
                    if expected_close is None or close_name != expected_close:
                        raise Exception("Mismatched closing tag")
                    return nodes
                else:
                    # opening tag
                    tag = parse_tag()
                    if tag[0] != 'open':
                        raise Exception("Invalid tag")
                    (_, name, attrs, self_close) = tag
                    if self_close:
                        nodes.append(SSMLTag(name=name, attributes=attrs, children=[]))
                    else:
                        children = parse_nodes(expected_close=name)
                        nodes.append(SSMLTag(name=name, attributes=attrs, children=children))
            else:
                # text node until next '<'
                start = i
                while i < n and s[i] != '<':
                    i += 1
                raw = s[start:i]
                if raw:
                    # unescape xml entities in text
                    nodes.append(SSMLText(unescapeXMLChars(raw)))
        if expected_close is not None:
            raise Exception("Missing closing tag")
        return nodes

    # top-level parse
    skip_ws()
    nodes = parse_nodes()
    # remove top-level whitespace text nodes
    # check exactly one top-level element and it must be speak
    # nodes may contain text nodes with whitespace; treat those as errors per tests
    if len(nodes) != 1:
        raise Exception("Must have a single top-level element")
    top = nodes[0]
    if not isinstance(top, SSMLTag) or top.name != 'speak':
        raise Exception("Top-level element must be <speak>")
    return top


def ssmlNodeToText(node: SSMLNode) -> str:
    if isinstance(node, SSMLText):
        return escapeXMLChars(node.text)
    # SSMLTag
    attrs = ''
    if node.attributes:
        parts = []
        for k, v in node.attributes.items():
            parts.append(f'{k}="{escapeXMLChars(v)}"')
        attrs = ' ' + ' '.join(parts)
    inner = ''
    if node.children:
        inner = ''.join(ssmlNodeToText(c) for c in node.children)
    return f'<{node.name}{attrs}>{inner}</{node.name}>'


def unescapeXMLChars(text: str) -> str:
    return text.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def escapeXMLChars(text: str) -> str:
    return text.replace("<", "&lt;").replace(">", "&gt;").replace("&", "&amp;")

# Example usage:
# ssml_string = '<speak>Hello, <break time="500ms"/>world!</speak>'
# parsed_ssml = parseSSML(ssml_string)
# text = ssmlNodeToText(parsed_ssml)
# print(text)