# AI_Agentic
# Mini agent data (démo)

Agent Python qui interroge une base SQL par tool calling, avec garde-fous.

## Lancer
```bash
pip install anthropic
export ANTHROPIC_API_KEY="votre_clé"
python setup_db.py
python agent.py "Quel client a le plus de trades ?"
python eval.py
cat audit.jsonl     # journal d'audit
```

## Ce que ça démontre
| Notion | Où dans le code |
|---|---|
| Tool calling | `TOOLS`, `ask()` |
| Données gouvernées | `ALLOWED_TABLES`, `check_sql()`, connexion lecture seule |
| Guardrails | filtre SELECT, `MAX_ROWS`, `MAX_STEPS` |
| Audit / monitoring | `audit()` → `audit.jsonl` |
| Évaluation | `eval.py` (vérité SQL vs réponse de l'agent) |

SQLite sert de substitut à SQL Server : la logique est identique.

