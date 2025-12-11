# 1) 패키지 설치
pip install -r requirements.txt

# 2) 환경변수 (선택)
export APPROVAL_REQUEST_GRPC_ADDR="localhost:50052"

# 3) FastAPI 서버 실행
uvicorn app.main:app --host 0.0.0.0 --port 8003

# 4) 브라우저 열기
# http://localhost:8003/docs
