import openpyxl
import os
import json
from config import EXCEL_FILE_NAME, STATUS_FILE_NAME


def init_excel():
    if not os.path.exists(EXCEL_FILE_NAME):
        wb = openpyxl.Workbook()
        ws_data = wb.active
        ws_data.title = "data"
        ws_data.append(["날짜", "내역", "금액", "카테고리", "결제수단", "메모"])
        ws_budget = wb.create_sheet("budget")
        ws_budget.append(["항목", "금액"])
        wb.save(EXCEL_FILE_NAME)


def load_wb():
    init_excel()
    return openpyxl.load_workbook(EXCEL_FILE_NAME)


def save_data(data):
    try:
        wb = load_wb()
        ws = wb["data"]
        row = [data['date'], data['item'], data['amount'], data['category'], data['method'], data['memo']]
        ws.append(row)

        # 방금 저장된 행 번호(max_row)를 같이 반환! (수정 버튼용)
        saved_row_idx = ws.max_row

        wb.save(EXCEL_FILE_NAME)
        return True, "저장 성공", saved_row_idx
    except Exception as e:
        return False, f"엑셀 저장 실패: {e}", 0


def add_memo(text):
    try:
        wb = load_wb()
        ws = wb["data"]
        if ws.max_row < 2: return False, "데이터 없음"
        ws.cell(row=ws.max_row, column=6).value = text
        wb.save(EXCEL_FILE_NAME)
        return True, ws.cell(row=ws.max_row, column=2).value
    except Exception as e:
        return False, str(e)


# 카테고리 수정 함수 (새로 추가됨)
def update_category(row_idx, new_category):
    try:
        wb = load_wb()
        ws = wb["data"]

        # 행 번호 유효성 체크
        if row_idx > ws.max_row or row_idx < 2:
            return False, "존재하지 않는 데이터입니다."

        # 4번째 열(D열)이 카테고리
        ws.cell(row=int(row_idx), column=4).value = new_category

        # 수정된 항목의 이름(B열) 가져오기 (확인용)
        item_name = ws.cell(row=int(row_idx), column=2).value

        wb.save(EXCEL_FILE_NAME)
        return True, item_name
    except Exception as e:
        return False, str(e)


def load_status():
    if not os.path.exists(STATUS_FILE_NAME):
        return {}
    with open(STATUS_FILE_NAME, 'r') as f:
        return json.load(f)


def save_status(data):
    with open(STATUS_FILE_NAME, 'w') as f:
        json.dump(data, f)