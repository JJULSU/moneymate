import google.generativeai as genai

# 여기에 네 API 키를 넣어줘
GOOGLE_API_KEY = "여기에_네_GEMINI_API_키_입력"
genai.configure(api_key=GOOGLE_API_KEY)

print("---------------------------------------")
try:
    print(f"📦 현재 설치된 AI 라이브러리 버전: {genai.__version__}")
except:
    print("📦 버전을 확인할 수 없음 (너무 구버전일 수 있음)")

print("\n📋 사용 가능한 모델 목록:")
try:
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(f" - {m.name}")
except Exception as e:
    print(f"❌ 목록 불러오기 실패: {e}")
print("---------------------------------------")