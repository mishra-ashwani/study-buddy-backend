#!/usr/bin/env python3
"""
Simple script to view ChromaDB data
"""
import chromadb
from chromadb.config import Settings
import json

def view_chromadb():
    print("=" * 80)
    print("ChromaDB Viewer")
    print("=" * 80)

    try:
        # Connect to ChromaDB
        client = chromadb.PersistentClient(path="./chroma_db")

        # Get all collections
        collections = client.list_collections()
        print(f"\n📊 Collections: {len(collections)}\n")

        if not collections:
            print("⚠️  No collections found")
            return

        for idx, collection in enumerate(collections, 1):
            print(f"{idx}. {collection.name}")
            coll = client.get_collection(collection.name)
            count = coll.count()
            print(f"   Documents: {count}")

            if count > 0:
                # Get all documents
                results = coll.get(include=['documents', 'metadatas'])

                print(f"\n   📝 Documents:")
                for i, (doc_id, doc, meta) in enumerate(zip(
                    results['ids'],
                    results['documents'],
                    results['metadatas']
                ), 1):
                    print(f"\n   [{i}] {doc_id}")
                    print(f"       Subject: {meta.get('subject', 'N/A')}, Grade: {meta.get('grade', 'N/A')}")
                    print(f"       Question: {meta.get('question', 'N/A')[:80]}...")
                    print(f"       Answer: {doc[:100]}...")
                    print()

            print("-" * 80)

        # Summary
        total_docs = sum(client.get_collection(c.name).count() for c in collections)
        print(f"\n✅ Total Documents: {total_docs}")
        print("=" * 80)

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    view_chromadb()
