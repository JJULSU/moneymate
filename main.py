import telebot
from telebot import types
import google.generativeai as genai
from PIL import Image
import io
import json
import datetime
import os
import random

import config
import utils
import persona
import budget
import report
import threading
import pystray
from PIL import Image, ImageDraw
import sys

bot = telebot.TeleBot(config.TELEGRAM_TOKEN)
genai.configure(api_key=config.GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash')


# ==========================================
# [0] 유틸리티 및 헬퍼 함수
# ==========================================

def check_monthly_report():
    status = utils.load_status()
    last_sent = status.get("last_monthly_report", "")
    chat_id = status.get("chat_id")
    if not chat_id: return

    today = datetime.datetime.now()
    first = today.replace(day=1)
    last_month = first - datetime.timedelta(days=1)
    last_month_str = last_month.strftime("%Y-%m")

    if last_sent != last_month_str:
        msg = report.get_monthly_report(last_month_str)
        if msg:
            bot.send_message(chat_id, "📢 [월간 리포트 도착]\n지난달 결산 내역입니다.")
            bot.send_message(chat_id, msg)
            ai_comment = persona.get_nag("지난달 총지출", "월간 리포트 참고", "전체")
            bot.send_message(chat_id, f"🤖 {ai_comment}")
        status["last_monthly_report"] = last_month_str
        utils.save_status(status)


def analyze_data(user_input, image=None):
    today = datetime.datetime.now().strftime("%Y-%m-%d")

    prompt = f"""
    너는 스마트한 가계부 비서야. 입력된 정보를 분석해서 JSON으로 줘.

    [규칙]
    1. 단일 건이면 JSON 객체 `{{...}}` 하나만 반환.
    2. **여러 건(영수증, 내역서)이면 JSON 리스트 `[{{...}}, {{...}}]` 형태로 반환.**
    3. 카테고리: [{config.CATEGORIES_PROMPT}] 중 택1.
    4. 날짜: 없으면 '{today}'.

    [입력 데이터]
    {user_input}

    [응답 포맷 예시]
    단일: {{ "date": "2025-01-01", "item": "내용", "amount": 1000, "category": "식비", "method": "카드", "memo": "" }}
    다중: [ {{...}}, {{...}} ]
    """
    try:
        res = model.generate_content([prompt, image] if image else prompt)
        if not res.parts: return None
        text = res.text.replace('```json', '').replace('```', '').strip()
        return json.loads(text)
    except Exception as e:
        print(f"Error during analysis: {e}")
        return None


# --- 버튼 생성 함수들 ---
def get_main_menu():
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add(
        types.KeyboardButton("📘 사용법"),
        types.KeyboardButton("🗓 월결산 리포트"),  # 👈 변경됨!
        types.KeyboardButton("📊 중간 점검"),
        types.KeyboardButton("📝 메모 추가")
    )
    return markup


def get_yes_no_menu():
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add(types.KeyboardButton("네, 저장합니다"), types.KeyboardButton("취소"))
    return markup


def get_correction_markup(row_idx):
    markup = types.InlineKeyboardMarkup(row_width=3)
    buttons = []
    for i, cat in enumerate(config.CATEGORIES):
        btn = types.InlineKeyboardButton(f"{cat}", callback_data=f"fix_{row_idx}_{i}")
        buttons.append(btn)
    markup.add(*buttons)
    return markup


def get_detail_btn_markup(target_month=None):
    # 기본은 이번달
    if not target_month:
        target_month = datetime.datetime.now().strftime("%Y-%m")

    markup = types.InlineKeyboardMarkup(row_width=3)
    buttons = []
    for cat in config.CATEGORIES:
        # 버튼 콜백 데이터에 '월' 정보 포함 (detail_식비_2025-11)
        btn = types.InlineKeyboardButton(f"🔍 {cat}", callback_data=f"detail_{cat}_{target_month}")
        buttons.append(btn)
    markup.add(*buttons)
    return markup


# ==========================================
# [1] 핸들러 - 기본 메뉴
# ==========================================
@bot.message_handler(commands=['start', 'help'])
def handle_start(message):
    status = utils.load_status()
    status["chat_id"] = message.chat.id
    utils.save_status(status)
    bot.reply_to(message, "👋 이루길가계부 가동! (월결산 리포트 기능 추가됨)", reply_markup=get_main_menu())
    check_monthly_report()


@bot.message_handler(func=lambda msg: msg.text == "📘 사용법")
def handle_guide(message):
    text = """
📖 이루길가계부 핵심 가이드

⚡️ 3초 입력
"택시 5천원", 영수증 사진, 카드문자 복붙 OK!

🗓 리포트 조회
[📊 중간 점검]: 이번 달 실시간 현황
[🗓 월결산 리포트]: 지난달 및 최근 6개월 결산 조회

💰 예산 설정
채팅창에 **/예산설정** 이라고 입력하세요.
    """
    bot.reply_to(message, text, parse_mode="Markdown")


@bot.message_handler(func=lambda msg: msg.text == "📊 중간 점검")
def handle_interim_report(message):
    msg = report.get_interim_report()
    # 중간 점검은 이번 달 기준이므로 타겟 월 생략
    bot.reply_to(message, msg, reply_markup=get_detail_btn_markup())


# 🌟 [신규] 월결산 리포트 메뉴 핸들러
@bot.message_handler(func=lambda msg: msg.text == "🗓 월결산 리포트")
def handle_monthly_report_menu(message):
    # 최근 6개월 데이터 가져오기
    summary_list = report.get_past_6_months_summary()

    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    for item in summary_list:
        month = item['month']
        total = item['total']
        # 버튼명: "2025-11 (150만원)"
        btn_text = f"{month} ({int(total / 10000)}만원)"
        # 콜백: "monthly_report_2025-11"
        buttons.append(types.InlineKeyboardButton(btn_text, callback_data=f"monthly_report_{month}"))

    markup.add(*buttons)
    bot.reply_to(message, "📅 조회할 달을 선택하세요:", reply_markup=markup)


# ==========================================
# [2] 핸들러 - 버튼 클릭 (상세조회/수정/월결산)
# ==========================================

# 🌟 [신규] 월 선택 시 리포트 보여주기
@bot.callback_query_handler(func=lambda call: call.data.startswith("monthly_report_"))
def handle_monthly_report_view(call):
    try:
        # monthly_report_2025-11
        target_month = call.data.split("_")[2]

        msg = report.get_monthly_report(target_month)

        # 해당 월의 상세 내역 버튼 생성
        markup = get_detail_btn_markup(target_month)

        bot.send_message(call.message.chat.id, msg, reply_markup=markup)
        bot.answer_callback_query(call.id)
    except Exception as e:
        print(e)
        bot.answer_callback_query(call.id, "리포트 로딩 실패")


# 🌟 [수정] 상세 조회 핸들러 (특정 월 지원)
@bot.callback_query_handler(func=lambda call: call.data.startswith("detail_"))
def handle_detail_view(call):
    try:
        # 데이터 포맷: detail_식비_2025-11
        parts = call.data.split("_")
        target_cat = parts[1]

        # 월 정보가 있으면 사용, 없으면(예전 버튼) 이번 달
        target_month = parts[2] if len(parts) > 2 else None

        detail_msg = report.get_category_detail(target_cat, target_month)
        bot.send_message(call.message.chat.id, detail_msg)
        bot.answer_callback_query(call.id)
    except:
        bot.answer_callback_query(call.id, "에러")


@bot.callback_query_handler(func=lambda call: call.data.startswith("fix_"))
def handle_correction(call):
    try:
        _, row_str, cat_idx_str = call.data.split("_")
        row_idx = int(row_str)
        cat_idx = int(cat_idx_str)
        new_category = config.CATEGORIES[cat_idx]

        succ, item_name = utils.update_category(row_idx, new_category)

        if succ:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=f"{call.message.text}\n\n✅ [수정됨] 분류가 '{new_category}'(으)로 변경되었습니다."
            )
            bot.answer_callback_query(call.id, "수정 완료!")
        else:
            bot.answer_callback_query(call.id, "실패")
    except:
        bot.answer_callback_query(call.id, "에러")


# ==========================================
# [3] 핸들러 - 예산 설정 (명령어로 변경됨)
# ==========================================
@bot.message_handler(commands=['예산설정'])  # 👈 명령어로 변경!
def start_budget(message):
    ask_category_step(message, 0, {})


def ask_category_step(message, idx, data):
    if idx >= len(config.CATEGORIES):
        review_budget_step(message, data)
        return
    cat = config.CATEGORIES[idx]
    cur = budget.get_current_budget(cat)
    msg = bot.reply_to(message, f"📌 [{cat}] 예산은? (현재: {format(cur, ',')}원)\n숫자만 입력", reply_markup=types.ForceReply())
    bot.register_next_step_handler(msg, save_temp_step, idx, data)


def save_temp_step(message, idx, data):
    if message.text == "취소":
        bot.reply_to(message, "취소됨", reply_markup=get_main_menu())
        return
    try:
        val = int(message.text.replace(",", ""))
        data[config.CATEGORIES[idx]] = val
        ask_category_step(message, idx + 1, data)
    except:
        bot.reply_to(message, "숫자만 입력하세요.")
        ask_category_step(message, idx, data)


def review_budget_step(message, data):
    total = sum(data.values())
    text = "📋 [확인]\n"
    for k, v in data.items(): text += f"▫️ {k}: {format(v, ',')}원\n"
    text += f"\n💰 총: {format(total, ',')}원\n저장할까요?"
    msg = bot.reply_to(message, text, reply_markup=get_yes_no_menu())
    bot.register_next_step_handler(msg, save_budget_final, data, total)


def save_budget_final(message, data, total):
    if message.text == "네, 저장합니다":
        for k, v in data.items(): budget.set_budget(k, v)
        budget.set_budget("총목표", total)
        bot.reply_to(message, "✅ 저장 완료!", reply_markup=get_main_menu())
    else:
        bot.reply_to(message, "취소됨", reply_markup=get_main_menu())


# ==========================================
# [4] 핸들러 - 메모 및 초기화
# ==========================================
@bot.message_handler(func=lambda msg: msg.text == "📝 메모 추가")
def memo_start(message):
    msg = bot.reply_to(message, "메모 내용 입력:", reply_markup=types.ForceReply())
    bot.register_next_step_handler(msg, memo_process)


def memo_process(message):
    if message.text == "취소": return
    succ, info = utils.add_memo(message.text)
    bot.reply_to(message, f"✅ 메모 완료 ({info})", reply_markup=get_main_menu())


@bot.message_handler(commands=['초기화'])
def handle_reset_command(message):
    msg = bot.reply_to(message, "⚠️ 경고: 모든 데이터가 삭제됩니다.\n삭제하려면 '네' 입력", reply_markup=types.ForceReply())
    bot.register_next_step_handler(msg, process_reset)


def process_reset(message):
    if message.text == "네":
        if os.path.exists(config.EXCEL_FILE_NAME):
            os.remove(config.EXCEL_FILE_NAME)
            utils.init_excel()
            bot.reply_to(message, "♻️ 초기화 완료!", reply_markup=get_main_menu())
        else:
            bot.reply_to(message, "삭제할 데이터가 없습니다.", reply_markup=get_main_menu())
    else:
        bot.reply_to(message, "취소되었습니다.", reply_markup=get_main_menu())


# ==========================================
# [5] 핸들러 - 메인 입력
# ==========================================
@bot.message_handler(content_types=['text', 'photo'])
def handle_input(message):
    status = utils.load_status()
    if status.get("chat_id") != message.chat.id:
        status["chat_id"] = message.chat.id
        utils.save_status(status)

    bot.reply_to(message, "💬 분석 중...")

    image = None
    user_text = message.text
    if message.content_type == 'photo':
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded = bot.download_file(file_info.file_path)
        image = Image.open(io.BytesIO(downloaded))
        user_text = "이미지 분석"

    result = analyze_data(user_text, image)

    if result:
        if isinstance(result, list):
            saved_count = 0
            total_amount = 0
            for item in result:
                if item.get('amount', 0) > 0:
                    utils.save_data(item)
                    saved_count += 1
                    total_amount += item['amount']

            reply = f"✅ **총 {saved_count}건 저장 완료!**\n💰 합계: {format(total_amount, ',')}원"
            if saved_count > 0:
                nag = persona.get_nag("여러 건의 소비", total_amount, "쇼핑/생활 등")
                reply += f"\n\n👺 {nag}"
            bot.reply_to(message, reply)

        else:
            succ, msg, row_idx = utils.save_data(result)
            if succ:
                reply = f"✅ 기록 완료!\n📂 {result['category']} | 💰 {format(result['amount'], ',')}원\n({result['item']})"

                month_str = datetime.datetime.now().strftime("%Y-%m")
                budget_msg, percent = budget.get_simple_status(result['category'], month_str)
                if budget_msg: reply += f"\n{budget_msg}"

                nag = None
                if percent >= 80:
                    nag = persona.get_nag(result['item'], result['amount'], result['category'] + " (예산 위험!)")
                    reply += f"\n\n🚨 [경고] 예산 {percent}% 돌파!\n👺 {nag}"
                elif random.random() < 0.3:
                    nag = persona.get_nag(result['item'], result['amount'], result['category'])
                    reply += f"\n\n👺 {nag}"

                bot.reply_to(message, reply, reply_markup=get_correction_markup(row_idx))
            else:
                bot.reply_to(message, msg)
    else:
        bot.reply_to(message, "❌ 분석 실패. 다시 시도해주세요.", reply_markup=get_main_menu())


# ==========================================
# [6] 시스템 트레이 실행 설정
# ==========================================

def run_bot_thread():
    """봇을 별도 스레드에서 실행"""
    print("🤖 봇이 백그라운드에서 실행 중입니다...")
    check_monthly_report()
    try:
        bot.infinity_polling()
    except Exception as e:
        print(f"봇 중단됨: {e}")


def create_image():
    """트레이 아이콘용 이미지 생성 (파란색 네모)"""
    # 만약 예쁜 아이콘 파일(.ico/.png)이 있다면 Image.open("icon.png")로 대체 가능
    width = 64
    height = 64
    color1 = "#4285F4"  # 구글 블루
    color2 = "#ffffff"

    image = Image.new('RGB', (width, height), color1)
    d = ImageDraw.Draw(image)
    d.rectangle((width // 4, height // 4, width * 3 // 4, height * 3 // 4), fill=color2)
    return image


def on_quit(icon, item):
    """종료 버튼 클릭 시"""
    icon.stop()
    os._exit(0)  # 프로그램 강제 종료


if __name__ == "__main__":
    # 1. 봇을 별도 스레드로 실행 (그래야 아이콘이 안 멈춤)
    bot_thread = threading.Thread(target=run_bot_thread)
    bot_thread.daemon = True
    bot_thread.start()

    # 2. 트레이 아이콘 실행
    image = create_image()
    menu = pystray.Menu(pystray.MenuItem('종료 (Exit)', on_quit))
    icon = pystray.Icon("MoneyMate", image, "이루길 가계부 (실행 중)", menu)

    icon.run()