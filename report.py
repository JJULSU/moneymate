import datetime
from utils import load_wb
import budget
import persona  # AI 한마디 생성을 위해


# 헬퍼 함수: 특정 기간의 데이터를 분석해서 통계 리턴
def analyze_period_data(start_date, end_date):
    wb = load_wb()
    ws = wb["data"]

    total_spent = 0
    cat_spent = {}  # 카테고리별 합계
    cat_max_item = {}  # 카테고리별 가장 큰 지출 (내역, 금액, 날짜)

    for row in ws.iter_rows(min_row=2, values_only=True):
        try:
            row_date = datetime.datetime.strptime(str(row[0]), "%Y-%m-%d")
            if start_date <= row_date <= end_date:
                amount = int(row[2])
                # 카테고리 괄호 제거 (생활(마트) -> 생활)
                cat = row[3].split("(")[0]
                item = row[1]

                total_spent += amount
                cat_spent[cat] = cat_spent.get(cat, 0) + amount

                # 해당 카테고리의 최대 지출 갱신
                if cat not in cat_max_item or amount > cat_max_item[cat]['amount']:
                    cat_max_item[cat] = {'item': item, 'amount': amount, 'date': row_date.strftime("%m/%d")}
        except:
            continue

    return total_spent, cat_spent, cat_max_item


# 📊 중간 점검 리포트 (매월 1일 ~ 오늘)
def get_interim_report():
    today = datetime.datetime.now()
    start_date = today.replace(day=1, hour=0, minute=0, second=0)  # 이번 달 1일

    # 데이터 분석
    total_spent, cat_spent, cat_max_item = analyze_period_data(start_date, today)

    if total_spent == 0:
        return "📉 **[중간 점검]**\n이번 달은 아직 지출이 없습니다. (무지출 챌린지? 👍)"

    # 예산 정보 가져오기
    total_budget = budget.get_current_budget("총목표")

    # 1. 헤더
    text = f"📊 **[{today.month}월 중간 점검 리포트]**\n"
    text += f"({start_date.strftime('%Y.%m.%d')} ~ {today.strftime('%m.%d')} 기준)\n\n"

    # 2. 총 지출
    text += f"💰 **현재까지 총 지출**\n: ₩{format(total_spent, ',')}원\n\n"

    # 3. 예산 소진율 (게이지)
    if total_budget > 0:
        percent = int((total_spent / total_budget) * 100)
        bar_len = min(10, int(percent / 10))
        bar = "■" * bar_len + "□" * (10 - bar_len)
        remain = total_budget - total_spent
        text += f"📉 **예산 소진율 (목표 {int(total_budget / 10000)}만원)**\n"
        text += f"[{bar}] {percent}% 사용\n(남은 돈: ₩{format(remain, ',')}원)\n\n"
    else:
        text += "📉 **예산 소진율**\n(총 목표 예산을 설정하면 보입니다)\n\n"

    # 4. 카테고리별 상세 (순위)
    text += "🗂 **카테고리별 상세**\n"
    sorted_cat = sorted(cat_spent.items(), key=lambda x: x[1], reverse=True)

    rank_icons = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"]

    for i, (cat, amt) in enumerate(sorted_cat):
        icon = rank_icons[i] if i < 5 else "▫️"
        share = int((amt / total_spent) * 100)
        text += f"{icon} {cat}: {format(amt, ',')}원 ({share}%)\n"

        # 상세 내역 (가장 큰 지출 or 경고)
        max_info = cat_max_item.get(cat)
        if max_info:
            if share >= 30:
                text += f"   └ ⚠️ 이 카테고리 비중이 높아요!\n"
            elif max_info['amount'] >= 50000:
                text += f"   └ {max_info['date']} {max_info['item']} ({int(max_info['amount'] / 10000)}만)\n"

    # 5. AI 비서의 한마디 (페르소나 연동)
    ai_advice = persona.get_report_comment(total_spent, total_budget, sorted_cat[0][0] if sorted_cat else "없음")
    text += f"\n💡 **AI 비서의 한마디**\n\"{ai_advice}\""

    return text


# 🗓 월간 결산 리포트 (특정 달 전체)
def get_monthly_report(target_month_str):
    # target_month_str 예: "2025-11"

    # 타겟 달 계산
    target_date = datetime.datetime.strptime(target_month_str, "%Y-%m")
    start_date = target_date.replace(day=1)
    # 다음 달 1일 - 1일 = 말일
    next_month = start_date + datetime.timedelta(days=32)
    end_date = next_month.replace(day=1) - datetime.timedelta(days=1)

    # 비교 대상(전월) 계산
    prev_month_date = start_date - datetime.timedelta(days=1)
    prev_start = prev_month_date.replace(day=1)
    prev_end = start_date - datetime.timedelta(days=1)

    # 데이터 분석
    curr_total, curr_cats, curr_max = analyze_period_data(start_date, end_date)
    prev_total, _, _ = analyze_period_data(prev_start, prev_end)

    if curr_total == 0:
        return f"📉 **[{target_month_str} 월간 결산]**\n데이터가 없습니다."

    # 리포트 작성
    text = f"🗓 **[{target_month_str} 월간 결산 리포트]**\n"
    text += f"({start_date.strftime('%Y.%m.%d')} ~ {end_date.strftime('%m.%d')} 마감)\n\n"

    # 1. 총 지출 비교 (증감 표시)
    diff = curr_total - prev_total
    diff_icon = "🔺" if diff > 0 else "🔻"
    if prev_total == 0:
        diff_str = "(전월 데이터 없음)"
    else:
        diff_str = f"(전월 대비 {format(abs(diff), ',')}원 {diff_icon})"

    text += f"💰 **총 지출: ₩{format(curr_total, ',')}원**\n{diff_str}\n\n"

    # 2. 카테고리별 상세 (Top 5)
    text += "🏆 **지출 내역 상세**\n"
    sorted_cat = sorted(curr_cats.items(), key=lambda x: x[1], reverse=True)

    rank_icons = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"]
    for i, (cat, amt) in enumerate(sorted_cat):
        if i >= 5: break  # 상위 5개만 텍스트로 표시 (나머지는 상세 버튼으로 유도)
        icon = rank_icons[i]
        share = int((amt / curr_total) * 100)
        text += f"{icon} {cat}: {format(amt, ',')}원 ({share}%)\n"

    # 3. AI 총평
    ai_advice = persona.get_report_comment(curr_total, 0, sorted_cat[0][0], is_monthly=True)
    text += f"\n🤖 **AI 총평**\n\"{ai_advice}\""

    return text


# 📂 최근 6개월 데이터 요약 (버튼 생성용)
def get_past_6_months_summary():
    wb = load_wb()
    ws = wb["data"]

    today = datetime.datetime.now()
    summary = {}  # {'2025-11': 150000, '2025-10': 200000}

    # 최근 6개월 리스트 생성
    target_months = []
    for i in range(6):
        d = today - datetime.timedelta(days=i * 30)
        target_months.append(d.strftime("%Y-%m"))

    for row in ws.iter_rows(min_row=2, values_only=True):
        try:
            row_date = str(row[0])[:7]  # YYYY-MM
            if row_date in target_months:
                amount = int(row[2])
                summary[row_date] = summary.get(row_date, 0) + amount
        except:
            continue

    # 리스트 순서대로 정렬해서 반환 (최신순)
    result = []
    for m in target_months:
        result.append({'month': m, 'total': summary.get(m, 0)})
    return result


# 상세 내역 조회 (특정 달 조회 기능 추가)
def get_category_detail(target_category, target_month_str=None):
    wb = load_wb()
    ws = wb["data"]

    if not target_month_str:
        target_month_str = datetime.datetime.now().strftime("%Y-%m")

    details = []
    total_amount = 0

    for row in ws.iter_rows(min_row=2, values_only=True):
        try:
            row_date_str = str(row[0])  # YYYY-MM-DD
            amount = int(row[2])
            cat = row[3].split("(")[0]
            item = row[1]

            # 해당 월의 데이터만 필터링
            if row_date_str.startswith(target_month_str) and cat == target_category:
                details.append(f"▫️ {row_date_str[5:]} | {item}: {format(amount, ',')}원")
                total_amount += amount
        except:
            continue

    if not details: return f"🤷‍♂️ **[{target_month_str}]**에는 **[{target_category}]** 지출이 없습니다."

    text = f"📂 **[{target_category} 상세 내역] ({target_month_str})**\n"
    text += "\n".join(details)
    text += f"\n\n💰 **총 합계: {format(total_amount, ',')}원**"
    return text