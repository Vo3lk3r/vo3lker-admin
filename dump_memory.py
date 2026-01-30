import json

from src.memory.vector_store import VectorStore


def dump_memory():
    vs = VectorStore()
    results = vs.collection.get()

    output = {"total": len(results["ids"]), "entries": []}

    for i in range(len(results["ids"])):
        output["entries"].append(
            {"id": results["ids"][i], "document": results["documents"][i], "metadata": results["metadatas"][i]}
        )

    with open("memory_dump.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)
    print(f"Dumped {len(results['ids'])} entries to memory_dump.json")


if __name__ == "__main__":
    dump_memory()
