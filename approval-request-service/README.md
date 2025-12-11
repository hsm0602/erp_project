# 1) 패키지 설치
pip install -r requirements.txt

# 2) MongoDB 실행 (로컬 27017 기준)
#    DB 이름은 기본 erp, 컬렉션은 자동 생성

# 3) 환경변수 (선택)
export MONGODB_URI="mongodb://localhost:27017"
export MONGODB_DB_NAME="erp"
export EMPLOYEE_SERVICE_URL="http://localhost:8001"
export APPROVAL_PROCESSING_GRPC_ADDR="localhost:50051"
export NOTIFICATION_SERVICE_URL="http://localhost:8004"

# 4) FastAPI 서버 실행
uvicorn app.main:app --host 0.0.0.0 --port 8002

# 5) 브라우저 열기
# http://localhost:8002/docs
