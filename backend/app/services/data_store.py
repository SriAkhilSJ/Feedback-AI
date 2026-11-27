import os
from typing import Dict, Any, List
from app.services.file_processor import FileProcessor

# Central in-memory registry for local development & demonstration cohorts
DATASETS_STORE: Dict[str, Dict[str, Any]] = {}
RECORDS_STORE: List[Dict[str, Any]] = []
ISSUES_STORE: List[Dict[str, Any]] = []
RECOMMENDATIONS_STORE: List[Dict[str, Any]] = []

def init_default_samples_if_empty(workspace_id: str = "ws-enterprise-01"):
    """
    Automatically loads September, October, and November sample data if the store is empty.
    """
    if RECORDS_STORE:
        return

    sample_files = [
        ("September_Feedback.csv", "September 2024"),
        ("October_Feedback.xlsx", "October 2024"),
        ("November_Feedback.csv", "November 2024"),
    ]

    for fname, period in sample_files:
        fpath = os.path.join("sample_data", fname)
        if not os.path.exists(fpath):
            fpath = os.path.join("backend", "sample_data", fname)

        if os.path.exists(fpath):
            try:
                with open(fpath, "rb") as f:
                    content = f.read()
                    processed = FileProcessor.process_dataset(
                        file_bytes=content,
                        filename=fname,
                        workspace_id=workspace_id,
                        time_period=period
                    )
                    ds_meta = processed["dataset"]
                    DATASETS_STORE[ds_meta["id"]] = ds_meta
                    RECORDS_STORE.extend(processed["records"])
                    ISSUES_STORE.extend(processed["issues"])
                    RECOMMENDATIONS_STORE.extend(processed["recommendations"])
            except Exception as e:
                print(f"Sample data auto-load note for {fname}: {e}")

# Load default samples immediately on server start
init_default_samples_if_empty()
