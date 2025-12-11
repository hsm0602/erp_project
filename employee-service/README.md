# 1) 가상환경 생성 & 활성화 (선택)
python3 -m venv venv
source venv/bin/activate

# 2) 패키지 설치
pip install -r requirements.txt

# 3) MySQL에 erp DB 생성 & employees 테이블 생성
#    (scripts/init_mysql.sql 실행)
mysql -u root -p
> CREATE DATABASE erp CHARACTER SET utf8mb4;
> USE erp;
> SOURCE scripts/init_mysql.sql;

# 4) 환경 변수 설정 (선택, 기본값 쓰면 안해도 됨)
export MYSQL_USER=root
export MYSQL_PASSWORD=password
export MYSQL_DB=erp

# 5) 서버 실행
uvicorn app.main:app --host 0.0.0.0 --port 8001

# 6) 브라우저에서 확인
# http://localhost:8001/docs
