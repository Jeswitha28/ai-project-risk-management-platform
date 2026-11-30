import json

from agents import doc_agent

docs = doc_agent.run()
print("User stories:", len(docs["user_stories"]))
print("Risk register rows:", len(docs["risk_register"]))
print("Action items:", len(docs["action_items"]))
print("Warnings:", docs["warnings"])
print(json.dumps(docs["user_stories"][:2], indent=2))
print(json.dumps(docs["risk_register"][:2], indent=2))
print(json.dumps(docs["action_items"][:2], indent=2))
print("Saved to outputs/documents.json")
