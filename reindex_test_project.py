
from main import scan_project_files
from rag_engine import ingest_project_files

PROJECT_PATH = r"C:\placement_project\test_project"

source_files = scan_project_files(PROJECT_PATH)

result = ingest_project_files(
    source_files,
    project_id="default"
)

print("\n========== RE-INDEXING RESULT ==========")
print(result)
