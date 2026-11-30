"""See and clean what is stored in the vector index.

Run from the risk_advisor folder (stop Streamlit first if it is running):
    python manage_index.py list                      show the indexed files
    python manage_index.py delete file1 file2        remove those files from the index
    python manage_index.py clear                     remove everything for the project
Add  --project name  to use a project other than "default".
"""
import sys
from pathlib import Path

from rag.vector_store import VectorStore

args = sys.argv[1:]
project = "default"
if "--project" in args:
    i = args.index("--project")
    project = args[i + 1]
    del args[i:i + 2]

store = VectorStore()
cmd = args[0] if args else "list"


def show():
    docs = store.list_documents(project)
    if not docs:
        print(f"Nothing is indexed for project '{project}'.")
    for d in docs:
        print(f"  {d['File']}  ({d['Type']}, {d['Chunks']} chunks)")


if cmd == "list":
    print(f"Indexed files for project '{project}':")
    show()
    folder = Path("data/uploads") / project
    on_disk = sorted(p.name for p in folder.glob("*") if p.is_file()) if folder.exists() else []
    indexed = {d["File"] for d in store.list_documents(project)}
    print(f"\nFiles in {folder}: {', '.join(on_disk) or '(none)'}")
    stale = sorted(indexed - set(on_disk))
    if stale:
        print(f"\nIndexed but not in the folder (probably old uploads): {', '.join(stale)}")
elif cmd == "delete":
    for name in args[1:]:
        store.collection.delete(where={"$and": [{"filename": name}, {"project_id": project}]})
        print(f"Removed {name}")
    print("\nNow indexed:")
    show()
elif cmd == "clear":
    store.collection.delete(where={"project_id": project})
    print(f"Cleared project '{project}'.")
else:
    print(__doc__)
