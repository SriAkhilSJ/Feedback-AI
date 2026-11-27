import io
import re
import logging
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
from datetime import datetime

from app.services.preprocessing import TextPreprocessor
from app.services.sentiment import SentimentAnalyzer
from app.services.categorization import CategoryClassifier
from app.services.topic_extraction import TopicExtractor
from app.services.priority_engine import PriorityEngine
from app.services.issue_detection import IssueDetector
from app.services.recommendation_engine import RecommendationEngine

logger = logging.getLogger(__name__)

# Column Detection Patterns
FEEDBACK_PATTERNS = [
    r"feedback", r"review", r"comment", r"text", r"message", r"description", 
    r"opinion", r"complaint", r"content", r"response", r"remarks"
]
DATE_PATTERNS = [r"date", r"time", r"created_at", r"submitted_at", r"timestamp"]
RATING_PATTERNS = [r"rating", r"score", r"stars", r"grade", r"rate"]
CATEGORY_PATTERNS = [r"category", r"type", r"department", r"domain", r"tag", r"topic"]
CUSTOMER_PATTERNS = [r"customer_id", r"user_id", r"student_id", r"email", r"id", r"author"]

class FileProcessor:
    @staticmethod
    def detect_columns(df: pd.DataFrame) -> Dict[str, Optional[str]]:
        """
        Automatically identifies semantic columns from DataFrame headers.
        """
        cols = [str(c) for c in df.columns]
        mapping = {
            "feedback_column": None,
            "date_column": None,
            "rating_column": None,
            "category_column": None,
            "customer_id_column": None
        }

        # 1. Detect feedback text column (mandatory)
        for c in cols:
            lower_c = c.lower().strip()
            if any(re.search(pat, lower_c) for pat in FEEDBACK_PATTERNS):
                mapping["feedback_column"] = c
                break

        # Fallback: Pick first column with string/object dtype and highest average length
        if not mapping["feedback_column"]:
            str_cols = [c for c in cols if df[c].dtype == 'object']
            if str_cols:
                longest_col = max(str_cols, key=lambda c: df[c].astype(str).str.len().mean())
                mapping["feedback_column"] = longest_col

        # 2. Detect optional columns
        for c in cols:
            lower_c = c.lower().strip()
            if not mapping["date_column"] and any(re.search(pat, lower_c) for pat in DATE_PATTERNS):
                mapping["date_column"] = c
            elif not mapping["rating_column"] and any(re.search(pat, lower_c) for pat in RATING_PATTERNS):
                mapping["rating_column"] = c
            elif not mapping["category_column"] and any(re.search(pat, lower_c) for pat in CATEGORY_PATTERNS) and c != mapping["feedback_column"]:
                mapping["category_column"] = c
            elif not mapping["customer_id_column"] and any(re.search(pat, lower_c) for pat in CUSTOMER_PATTERNS):
                mapping["customer_id_column"] = c

        return mapping

    @staticmethod
    def read_dataframe(file_bytes: bytes, filename: str) -> pd.DataFrame:
        """
        Parses CSV, XLSX, or XLS into a pandas DataFrame.
        """
        ext = filename.rsplit('.', 1)[-1].lower()
        if ext == 'csv':
            try:
                return pd.read_csv(io.BytesIO(file_bytes), encoding='utf-8')
            except UnicodeDecodeError:
                return pd.read_csv(io.BytesIO(file_bytes), encoding='latin1')
        elif ext in ['xlsx', 'xls']:
            return pd.read_excel(io.BytesIO(file_bytes), engine='openpyxl' if ext == 'xlsx' else None)
        else:
            raise ValueError(f"Unsupported file format: .{ext}")

    @classmethod
    def process_dataset(
        cls,
        file_bytes: bytes,
        filename: str,
        workspace_id: str,
        time_period: Optional[str] = None,
        custom_mapping: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Full ingestion workflow: reading, column mapping, validation, duplicate filtering,
        NLP sentiment analysis, categorization, topic extraction, issue clustering, and recommendations.
        """
        start_time = datetime.utcnow()
        df = cls.read_dataframe(file_bytes, filename)
        total_rows = len(df)

        # Detect columns
        detected_mapping = cls.detect_columns(df)
        if custom_mapping:
            detected_mapping.update(custom_mapping)

        feedback_col = detected_mapping.get("feedback_column")
        if not feedback_col or feedback_col not in df.columns:
            raise ValueError(f"Could not automatically identify feedback text column in '{filename}'. Please provide manual column mapping.")

        date_col = detected_mapping.get("date_column")
        rating_col = detected_mapping.get("rating_column")
        cat_col = detected_mapping.get("category_column")
        cust_col = detected_mapping.get("customer_id_column")

        dataset_id = f"ds-{int(start_time.timestamp())}-{filename.replace('.', '_')}"
        seen_texts = set()
        duplicate_count = 0
        failed_count = 0
        processed_records = []

        for idx, row in df.iterrows():
            raw_val = row.get(feedback_col)
            if pd.isna(raw_val) or not str(raw_val).strip():
                failed_count += 1
                continue

            cleaned_text = TextPreprocessor.clean_text(str(raw_val))
            if not TextPreprocessor.is_valid_feedback(cleaned_text):
                failed_count += 1
                continue

            # Duplicate detection
            norm_key = cleaned_text.lower()
            if norm_key in seen_texts:
                duplicate_count += 1
                continue
            seen_texts.add(norm_key)

            # Rating parsing
            rating_val = None
            if rating_col and not pd.isna(row.get(rating_col)):
                try:
                    parsed_r = int(float(row.get(rating_col)))
                    if 1 <= parsed_r <= 5:
                        rating_val = parsed_r
                except Exception:
                    pass

            # Date parsing
            sub_date = datetime.utcnow().isoformat()
            if date_col and not pd.isna(row.get(date_col)):
                try:
                    sub_date = pd.to_datetime(row.get(date_col)).isoformat()
                except Exception:
                    pass

            # Category
            override_cat = str(row.get(cat_col)).strip() if cat_col and not pd.isna(row.get(cat_col)) else None
            final_cat = CategoryClassifier.classify(cleaned_text, override_category=override_cat)

            # NLP Sentiment
            sent_res = SentimentAnalyzer.analyze(cleaned_text, rating=rating_val)
            sentiment = sent_res["sentiment"]
            sentiment_score = sent_res["score"]

            # Topics
            topics = TopicExtractor.extract_topics(cleaned_text)

            # Priority
            priority, priority_score, priority_reasoning = PriorityEngine.calculate_priority(
                cleaned_text, sentiment, sentiment_score
            )

            record_id = f"fb-{dataset_id}-{idx}"
            processed_records.append({
                "id": record_id,
                "workspace_id": workspace_id,
                "dataset_id": dataset_id,
                "original_text": str(raw_val),
                "cleaned_text": cleaned_text,
                "submission_date": sub_date,
                "rating": rating_val,
                "customer_identifier": str(row.get(cust_col)) if cust_col and not pd.isna(row.get(cust_col)) else None,
                "source_type": "upload",
                "sentiment": sentiment,
                "sentiment_score": sentiment_score,
                "category": final_cat,
                "extracted_topics": topics,
                "priority": priority,
                "priority_score": priority_score,
                "priority_reasoning": priority_reasoning,
                "created_at": datetime.utcnow().isoformat()
            })

        # Cluster into issues
        detected_issues = IssueDetector.cluster_issues(processed_records, workspace_id)
        # Generate recommendations
        recommendations = RecommendationEngine.generate_recommendations(detected_issues, workspace_id)

        duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

        dataset_meta = {
            "id": dataset_id,
            "workspace_id": workspace_id,
            "name": filename.rsplit('.', 1)[0].replace('_', ' ').title(),
            "file_name": filename,
            "file_type": filename.rsplit('.', 1)[-1].lower(),
            "total_records": total_rows,
            "processed_records": len(processed_records),
            "failed_records": failed_count,
            "duplicate_records": duplicate_count,
            "time_period": time_period or "Cohort Period",
            "detected_columns": detected_mapping,
            "duration_ms": duration_ms,
            "created_at": start_time.isoformat()
        }

        return {
            "dataset": dataset_meta,
            "records": processed_records,
            "issues": detected_issues,
            "recommendations": recommendations,
            "summary": {
                "positive_count": sum(1 for r in processed_records if r["sentiment"] == "positive"),
                "negative_count": sum(1 for r in processed_records if r["sentiment"] == "negative"),
                "neutral_count": sum(1 for r in processed_records if r["sentiment"] == "neutral"),
                "critical_issues": sum(1 for i in detected_issues if i["priority"] == "critical"),
            }
        }
