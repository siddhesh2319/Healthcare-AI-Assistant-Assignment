from app.rag import build_vector_store


def main() -> None:
    summary = build_vector_store(reset=True)
    print("Documents loaded:", summary["documents"])
    print("Chunks created:", summary["chunks"])
    print("Collection:", summary["collection"])
    print("Vector store ready.")


if __name__ == "__main__":
    main()

