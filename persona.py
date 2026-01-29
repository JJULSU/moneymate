import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
from config import GEMINI_API_KEY
import random

genai.configure(api_key=GEMINI_API_KEY)

# 창의적인 드립을 위해 온도 유지
generation_config = {
    "temperature": 1.0,
    "top_p": 0.95,
    "top_k": 40,
    "max_output_tokens": 100,
}

# 안전 필터는 유지 (혹시 모를 급발진 방지)
safety_settings = {
    HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
    HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
}

model = genai.GenerativeModel(
    model_name='gemini-2.0-flash-exp',  # (사용 중인 모델명 유지)
    generation_config=generation_config,
    safety_settings=safety_settings
)


def get_nag(item, amount, category):
    prompt = f"""
    너는 '절약방'의 유머러스한 짠돌이 친구다. 사용자가 '{item}'에 {amount}원을 썼다.

    [미션]
    1. 무례하거나 기분 나쁜 말(비속어, 인신공격) 절대 금지.
    2. 대신 **'웃기고 궁상맞은 대안'**을 제시해서 킹받게 만들어라.
    3. 반말을 쓰되, 친구처럼 장난스럽게 비꼬아라. (1~2문장)

    [톤앤매너 예시]
    - (X) 나쁜 예: "니 다리는 장식이냐? 걸어 다녀." (너무 공격적)
    - (O) 좋은 예: "우리 회장님, 도로 전세 내셨어? 다음부턴 옆구르기로 가자. 공짜야." (풍자)

    [상황별 드립 예시]
    - 커피: "물에 간장 타서 마셔. 색깔은 아메리카노랑 똑같아."
    - 옷: "패션의 완성은 자신감이야. 그냥 런닝구 바람으로 다녀도 넌 멋져."
    - 배달: "냉장고에 3일 된 반찬 있잖아. 그거 먹으면 면역력도 생기고 돈도 굳어."
    - 택시: "오늘 하체 운동 하는 날 아니었어? 뛰어갔으면 헬스장비 굳는데."
    """
    try:
        response = model.generate_content(prompt)
        if response.parts:
            return response.text.strip()
        else:
            return "그 돈이면... 국밥이 몇 그릇이냐..."

    except Exception as e:
        print(f"❌ 독설 실패: {e}")
        default_nags = [
            "그 돈이면 붕어빵을 사도 슈크림으로만 채울 수 있어.",
            "숨만 쉬어도 돈이 나가는구나... 숨 참자.",
            "지갑이 다이어트 중이네. 주인 닮아서."
        ]
        return random.choice(default_nags)


# 🌟 [신규] 리포트용 코멘트 생성 함수
def get_report_comment(total_spent, total_budget, top_category, is_monthly=False):
    situation = "중간 점검" if not is_monthly else "월말 결산"

    prompt = f"""
    너는 재치있는 가계부 비서야. 사용자의 {situation} 리포트를 보고 한마디 해줘.

    [현황]
    - 총 지출: {total_spent}원
    - 가장 많이 쓴 곳: {top_category}
    - 목표 예산: {total_budget}원 (0원이면 설정 안함)

    [미션]
    1. 친구처럼 친근하게 반말 사용.
    2. 돈을 많이 썼으면 걱정해주거나 가볍게 타박하고, 적게 썼으면 칭찬해줘.
    3. 가장 많이 쓴 카테고리({top_category})를 언급하면서 조언해줘.
    4. 길이는 2~3문장.
    """
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except:
        return "이번 달도 고생했어! 남은 기간도 파이팅하자."