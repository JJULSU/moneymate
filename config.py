# config.py
import os
from dotenv import load_dotenv

load_dotenv()

# [API 키 설정]
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# [파일 설정]
EXCEL_FILE_NAME = "my_moneybook.xlsx"
STATUS_FILE_NAME = "bot_status.json" # 봇 상태(지난달 리포트 발송 여부 등) 저장

# [카테고리 설정]
CATEGORIES = ["식비", "생활", "쇼핑&문화&여가", "이동", "공과금", "기타"]
CATEGORIES_PROMPT = "식비(배달/식당), 생활(장보기/마트/편의점), 쇼핑&문화&여가(옷/물품/놀기), 이동(주유/교통), 공과금(전기/수도/가스/관리비), 기타(경조사 등)"

# [시스템 설정]
ADMIN_ID = None # 봇이 실행될 때 자동으로 사용자 ID를 저장함