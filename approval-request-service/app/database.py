from pymongo import MongoClient, ReturnDocument
import os

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "erp")

_client = MongoClient(MONGODB_URI)
_db = _client[MONGODB_DB_NAME]


def get_db():
    """FastAPI 의존성 주입용"""
    return _db


def get_next_request_id():
    """
    requestId 자동 증가용 카운터 컬렉션
    {
      _id: "approvalRequestId",
      seq: 1
    }
    """
    counters = _db["counters"]
    doc = counters.find_one_and_update(
        {"_id": "approvalRequestId"},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return int(doc["seq"])
