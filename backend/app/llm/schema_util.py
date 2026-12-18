"""Converte o JSON Schema do Pydantic em um schema autocontido (sem $ref) para o Gemini."""
import copy


def inline_schema(schema: dict) -> dict:
    schema = copy.deepcopy(schema)
    defs = schema.pop("$defs", {})

    def resolve(node, is_properties_map: bool = False):
        if isinstance(node, dict):
            if is_properties_map:
                # aqui as chaves são NOMES de campos (ex.: um campo chamado "title"): não remover nada
                return {k: resolve(v) for k, v in node.items()}
            if "$ref" in node:
                name = node["$ref"].split("/")[-1]
                target = resolve(copy.deepcopy(defs[name]))
                extra = {k: v for k, v in node.items() if k != "$ref"}
                return {**target, **extra}
            return {
                k: resolve(v, is_properties_map=(k == "properties"))
                for k, v in node.items()
                if k not in ("title", "default")  # "title"/"default" como palavras-chave do schema
            }
        if isinstance(node, list):
            return [resolve(x) for x in node]
        return node

    return resolve(schema)
