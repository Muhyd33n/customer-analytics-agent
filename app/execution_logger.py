
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

def save_execution_record(question, answer, metrics, file_path="logs/executions.jsonl"):
    record = {
        "execution_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "question": question,
        "answer": answer,
        "metrics": metrics.summary(),
    }

    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")

    return record
