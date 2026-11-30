from agents import blocker_agent
import json

result = blocker_agent.run()
print(json.dumps(result, indent=2)[:3000])