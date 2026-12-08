"""Mini agent data : interroge une base SQL via tool calling, avec garde-fous.

Garde-fous : lecture seule (SELECT), tables autorisées, limite de lignes,
limite d'étapes, journal d'audit (audit.jsonl).
"""
import json
import re
import sqlite3
import sys
from datetime import datetime

import anthropic

MODEL = "claude-sonnet-5-5"
DB = "pts_demo.db"
AUDIT_LOG = "audit.jsonl"
MAX_STEPS = 6
MAX_ROWS = 50
ALLOWED_TABLES = {"clients", "trades"}
FORBIDDEN = r"\b(insert|update|delete|drop|alter|create|attach|pragma|replace)\b"

SYSTEM = (
    "Tu es un assistant data pour une salle de marchés. Réponds uniquement "
    "à partir des résultats des outils. Commence par décrire le schéma si "
    "nécessaire. Indique la requête SQL utilisée. Si tu ne peux pas répondre "
    "avec les données disponibles, dis-le clairement."
)

TOOLS = [
    {"name": "describe_schema",
     "description": "Liste les tables autorisées et leurs colonnes.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "run_query",
     "description": "Exécute une requête SQL SELECT (lecture seule).",
     "input_schema": {"type": "object",
                      "properties": {"sql": {"type": "string"}},
                      "required": ["sql"]}},
]


def audit(event, **data):
    """Journal d'audit : une ligne JSON par événement."""
    entry = {"ts": datetime.now().isoformat(timespec="seconds"),
             "event": event, **data}
    with open(AUDIT_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def check_sql(sql):
    """Retourne (ok, raison). Garde-fou n°1 : seulement des SELECT autorisés."""
    s = sql.strip().rstrip(";")
    if ";" in s:
        return False, "une seule requête à la fois"
    if not re.match(r"(?is)^select\b", s):
        return False, "seules les requêtes SELECT sont autorisées"
    if re.search(FORBIDDEN, s, re.I):
        return False, "mot-clé interdit"
    tables = {t.lower() for t in re.findall(r"(?i)\b(?:from|join)\s+(\w+)", s)}
    if not tables <= ALLOWED_TABLES:
        return False, f"table non autorisée : {tables - ALLOWED_TABLES}"
    return True, ""


def describe_schema():
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    out = {}
    for t in sorted(ALLOWED_TABLES):
        out[t] = [r[1] for r in conn.execute(f"PRAGMA table_info({t})")]
    conn.close()
    return json.dumps(out)


def run_query(sql):
    ok, reason = check_sql(sql)
    if not ok:
        audit("refused", sql=sql, reason=reason)
        return f"REFUSÉ : {reason}"
    # Garde-fou n°2 : connexion en lecture seule, même si le filtre échouait
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        cur = conn.execute(sql)
        cols = [c[0] for c in cur.description]
        rows = cur.fetchmany(MAX_ROWS)
        audit("query", sql=sql, rows=len(rows))
        return json.dumps({"columns": cols, "rows": rows})
    except sqlite3.Error as e:
        audit("error", sql=sql, error=str(e))
        return f"ERREUR SQL : {e}"
    finally:
        conn.close()


def call_tool(name, args):
    if name == "describe_schema":
        return describe_schema()
    if name == "run_query":
        return run_query(args.get("sql", ""))
    return "outil inconnu"


def ask(question):
    """Boucle de l'agent : le modèle demande un outil, on l'exécute, on répond."""
    client = anthropic.Anthropic()
    messages = [{"role": "user", "content": question}]
    audit("question", text=question)
    for _ in range(MAX_STEPS):  # Garde-fou n°3 : nombre d'étapes limité
        r = client.messages.create(model=MODEL, max_tokens=1000,
                                   system=SYSTEM, tools=TOOLS,
                                   messages=messages)
        messages.append({"role": "assistant", "content": r.content})
        if r.stop_reason != "tool_use":
            answer = "".join(b.text for b in r.content if b.type == "text")
            audit("answer", text=answer)
            return answer
        results = [{"type": "tool_result", "tool_use_id": b.id,
                    "content": call_tool(b.name, b.input)}
                   for b in r.content if b.type == "tool_use"]
        messages.append({"role": "user", "content": results})
    return "Limite d'étapes atteinte."


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "Combien de trades FX y a-t-il ?"
    print(ask(q))
