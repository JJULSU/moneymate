from utils import load_wb, EXCEL_FILE_NAME
import openpyxl


def get_current_budget(category_name):
    try:
        wb = load_wb()
        if "budget" not in wb.sheetnames: return 0
        ws = wb["budget"]
        for row in ws.iter_rows(min_row=2, values_only=True):
            if row[0] == category_name:
                return int(row[1])
        return 0
    except:
        return 0


def set_budget(category, amount):
    wb = load_wb()
    if "budget" not in wb.sheetnames: wb.create_sheet("budget")
    ws = wb["budget"]

    found = False
    for row in ws.iter_rows(min_row=2, max_col=2):
        if row[0].value == category:
            row[1].value = int(amount)
            found = True
            break
    if not found: ws.append([category, int(amount)])
    wb.save(EXCEL_FILE_NAME)


def get_simple_status(category, current_month):
    # 입력 시 "식비 50% 사용" 정보와 퍼센트(숫자)를 같이 반환
    try:
        wb = load_wb()
        if "budget" not in wb.sheetnames: return None, 0

        limit = get_current_budget(category)
        if limit == 0: return None, 0

        ws_data = wb["data"]
        cat_sum = 0
        for row in ws_data.iter_rows(min_row=2, values_only=True):
            if row[0] and str(row[0]).startswith(current_month) and row[3] == category:
                cat_sum += int(row[2])

        percent = int((cat_sum / limit) * 100)
        return f"(📊 {category}: {percent}% 사용 중)", percent
    except:
        return None, 0