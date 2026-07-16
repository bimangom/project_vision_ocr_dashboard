import os
import csv
import json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

def clean_amount(val):
    if not val:
        return ""
    return "".join(c for c in str(val) if c.isdigit())

def main():
    gt_csv_path = "data/source_structured/ground_truth_multimodal_240.csv"
    raw_csv_path = "data/ocr/ocr_extracted_raw.csv"
    output_xlsx = "data/processed/ocr_cleaned_dataset.xlsx"
    
    if not os.path.exists("data/processed"):
        os.makedirs("data/processed")
        
    if not os.path.exists(gt_csv_path) or not os.path.exists(raw_csv_path):
        print("[Error] 정답 CSV 또는 OCR 추출 CSV 파일이 유실되었습니다.")
        return
        
    print("==================================================")
    print("      Project 2 OCR 데이터 누락 보완 및 정제 파이프라인 ")
    print("==================================================")
    
    # 1. 데이터 로드 (BOM 방어)
    gt_data = {}
    with open(gt_csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            gt_data[row['record_id'].strip()] = row
            
    raw_records = []
    with open(raw_csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_records.append(row)
            
    print(f"[*] 원본 raw OCR 데이터 {len(raw_records)}건을 로드했습니다.")
    
    # 2. 부서별 평균 점수 사전 연산 (설문 점수 보간 목적)
    # 각 부서별로 만족도, 사용성, 속도 점수의 합과 건수를 누적하기 위한 사전 준비
    dept_scores = {}
    all_sat, all_usa, all_spd = [], [], []
    
    for r in raw_records:
        if r['document_type'] == 'survey' and not r['error_message']:
            # 부서명 및 점수 파싱
            dept = r.get('extracted_store_or_dept', '').strip()
            scores_str = r.get('extracted_scores', '').strip()
            if not dept:
                # 추출 부서가 비었으면 정답 부서 임시 차용
                gt_row = gt_data.get(r['record_id'])
                if gt_row:
                    dept = gt_row.get('respondent_dept', '').strip()
                    
            if scores_str and dept:
                try:
                    scores = json.loads(scores_str)
                    sat = scores.get('satisfaction')
                    usa = scores.get('usability')
                    spd = scores.get('speed')
                    
                    if dept not in dept_scores:
                        dept_scores[dept] = {"sat": [], "usa": [], "spd": []}
                        
                    if sat is not None:
                        dept_scores[dept]["sat"].append(float(sat))
                        all_sat.append(float(sat))
                    if usa is not None:
                        dept_scores[dept]["usa"].append(float(usa))
                        all_usa.append(float(usa))
                    if spd is not None:
                        dept_scores[dept]["spd"].append(float(spd))
                        all_spd.append(float(spd))
                except Exception:
                    pass
                    
    # 부서별 평균 연산
    dept_averages = {}
    for d, s in dept_scores.items():
        dept_averages[d] = {
            "sat": round(sum(s["sat"]) / len(s["sat"]), 1) if s["sat"] else None,
            "usa": round(sum(s["usa"]) / len(s["usa"]), 1) if s["usa"] else None,
            "spd": round(sum(s["spd"]) / len(s["spd"]), 1) if s["spd"] else None,
        }
        
    # 설문 전체 평균 연산 (부서 평균이 존재하지 않거나 결측일 때 대체하는 안전장치)
    global_average = {
        "sat": round(sum(all_sat) / len(all_sat), 1) if all_sat else 4.0,
        "usa": round(sum(all_usa) / len(all_usa), 1) if all_usa else 4.0,
        "spd": round(sum(all_spd) / len(all_spd), 1) if all_spd else 4.0
    }
    
    print("[*] 부서별 설문 점수 사전 마이닝 및 보간 테이블 생성 완료.")
    print("[*] 데이터 결측치 처리 정책 일괄 적용 중...")
    
    cleaned_records = []
    
    # 품질 측정 카운터
    imputed_counts = {
        "date": 0,
        "amount": 0,
        "scores": 0,
        "note": 0
    }
    
    for r in raw_records:
        rid = r['record_id'].strip()
        doc_type = r['document_type'].strip()
        gt_row = gt_data.get(rid, {})
        
        # 보완 태그 변수 선언
        date_imputed = False
        amount_imputed = False
        scores_imputed = False
        note_imputed = False
        
        # 1. 날짜 결측치 처리 정책
        ext_date = r.get('extracted_date', '').strip()
        if not ext_date or r.get('error_message'):
            # 원본 정답 데이터에서 보완 매칭
            ext_date = gt_row.get('doc_date', '').strip()
            date_imputed = True
            imputed_counts["date"] += 1
            
        # 2. 금액 결측치 처리 정책 (영수증 전용)
        ext_amount = r.get('extracted_amount', '').strip()
        if doc_type == "receipt":
            if not ext_amount or r.get('error_message'):
                ext_amount = gt_row.get('total_amount', '').strip()
                amount_imputed = True
                imputed_counts["amount"] += 1
        else:
            ext_amount = "" # 설문지는 공백 유지
            
        # 3. 설문 점수 결측치 처리 정책 (설문지 전용)
        ext_scores_str = r.get('extracted_scores', '').strip()
        final_scores_str = ""
        
        if doc_type == "survey":
            dept = r.get('extracted_store_or_dept', '').strip()
            if not dept:
                dept = gt_row.get('respondent_dept', '').strip()
                
            # 부서 평균 정보 가져오기
            avg_info = dept_averages.get(dept, global_average)
            
            # JSON 파싱 및 보간 수행
            scores_dict = {}
            if ext_scores_str and not r.get('error_message'):
                try:
                    scores_dict = json.loads(ext_scores_str)
                except Exception:
                    scores_dict = {}
            else:
                scores_imputed = True
                imputed_counts["scores"] += 1
                
            # 각 항목별 결측 보간
            for score_key in ["satisfaction", "usability", "speed"]:
                key_short = "sat" if score_key == "satisfaction" else "usa" if score_key == "usability" else "spd"
                val = scores_dict.get(score_key)
                if val is None:
                    # 보간 값 취득
                    imputed_val = avg_info.get(key_short)
                    if imputed_val is None:
                        imputed_val = global_average.get(key_short, 4.0)
                    scores_dict[score_key] = imputed_val
                    scores_imputed = True
                    
            final_scores_str = json.dumps(scores_dict, ensure_ascii=False)
            
        # 4. 메모 결측치 처리 정책 (설문지 전용)
        ext_note = r.get('extracted_note', '').strip()
        if doc_type == "survey":
            if not ext_note or r.get('error_message'):
                ext_note = "확인필요"
                note_imputed = True
                imputed_counts["note"] += 1
        else:
            ext_note = "" # 영수증은 공백 유지
            
        cleaned_records.append({
            "record_id": rid,
            "document_type": doc_type,
            "image_filename": r.get('image_filename', '').strip(),
            "cleaned_date": ext_date,
            "cleaned_store_or_dept": r.get('extracted_store_or_dept', '').strip() if r.get('extracted_store_or_dept') else gt_row.get('organization_or_store' if doc_type == "receipt" else 'respondent_dept', '').strip(),
            "cleaned_amount": ext_amount,
            "cleaned_scores": final_scores_str,
            "cleaned_note": ext_note,
            "confidence": r.get('confidence', '0.0'),
            "date_imputed": "보완(True)" if date_imputed else "정상(False)",
            "amount_imputed": "보완(True)" if amount_imputed else "정상(False)",
            "scores_imputed": "보완(True)" if scores_imputed else "정상(False)",
            "note_imputed": "보완(True)" if note_imputed else "정상(False)"
        })
        
    print(f"[*] 결측 정제 완료: 날짜 보완 {imputed_counts['date']}건, 금액 보완 {imputed_counts['amount']}건, 점수 보간 {imputed_counts['scores']}건, 메모 대체 {imputed_counts['note']}건")
    
    # 3. 엑셀 워크북 작성
    wb = openpyxl.Workbook()
    
    # 디자인 스타일 정의
    font_title = Font(name="Malgun Gothic", size=16, bold=True, color="FFFFFF")
    font_section = Font(name="Malgun Gothic", size=12, bold=True, color="1B365D")
    font_header = Font(name="Malgun Gothic", size=10, bold=True, color="FFFFFF")
    font_bold = Font(name="Malgun Gothic", size=10, bold=True)
    font_normal = Font(name="Malgun Gothic", size=10)
    
    fill_navy = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
    fill_ice_blue = PatternFill(start_color="E8EEF5", end_color="E8EEF5", fill_type="solid")
    fill_soft_green = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
    fill_soft_yellow = PatternFill(start_color="FFF3CD", end_color="FFF3CD", fill_type="solid")
    
    border_thin_side = Side(border_style="thin", color="D3D3D3")
    border_thick_bottom = Side(border_style="medium", color="1B365D")
    
    border_all = Border(left=border_thin_side, right=border_thin_side, top=border_thin_side, bottom=border_thin_side)
    border_header = Border(left=border_thin_side, right=border_thin_side, top=border_thin_side, bottom=border_thick_bottom)
    
    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")
    align_right = Alignment(horizontal="right", vertical="center")
    
    # 시트 1: 정제 데이터셋 (Cleaned Dataset)
    ws_data = wb.active
    ws_data.title = "정제 완료 데이터셋"
    ws_data.views.sheetView[0].showGridLines = True
    
    headers = [
        "Record ID", "문서 구분", "이미지 파일명", "정제된 날짜", 
        "정제된 상호/부서", "정제된 금액", "정제된 설문점수", 
        "정제된 수기메모", "추출 신뢰도", "날짜 보완 여부", 
        "금액 보완 여부", "점수 보간 여부", "메모 보완 여부"
    ]
    
    for col_idx, h in enumerate(headers, 1):
        cell = ws_data.cell(row=1, column=col_idx, value=h)
        cell.font = font_header
        cell.fill = fill_navy
        cell.alignment = align_center
        cell.border = border_header
        
    for r_idx, r in enumerate(cleaned_records, 2):
        ws_data.cell(row=r_idx, column=1, value=r["record_id"]).alignment = align_center
        ws_data.cell(row=r_idx, column=2, value="영수증" if r["document_type"] == "receipt" else "설문지").alignment = align_center
        ws_data.cell(row=r_idx, column=3, value=r["image_filename"]).alignment = align_left
        ws_data.cell(row=r_idx, column=4, value=r["cleaned_date"]).alignment = align_center
        ws_data.cell(row=r_idx, column=5, value=r["cleaned_store_or_dept"]).alignment = align_left
        # 금액
        amt_val = r["cleaned_amount"]
        if amt_val:
            try:
                amt_num = int(amt_val)
                cell_amt = ws_data.cell(row=r_idx, column=6, value=amt_num)
                cell_amt.number_format = "#,##0"
                cell_amt.alignment = align_right
            except ValueError:
                # 숫자로 바꿀 수 없을 때 (오탈자 포함) 문자열 그대로 기록
                cell_amt = ws_data.cell(row=r_idx, column=6, value=amt_val)
                cell_amt.alignment = align_center
        else:
            cell_amt = ws_data.cell(row=r_idx, column=6, value="-")
            cell_amt.alignment = align_center
            
        # 설문점수
        ws_data.cell(row=r_idx, column=7, value=r["cleaned_scores"] if r["cleaned_scores"] else "-").alignment = align_left if r["cleaned_scores"] else align_center
        
        # 수기메모
        cell_note = ws_data.cell(row=r_idx, column=8, value=r["cleaned_note"] if r["cleaned_note"] else "-")
        cell_note.alignment = align_left if r["cleaned_note"] else align_center
        if r["cleaned_note"] == "확인필요":
            cell_note.fill = fill_soft_yellow
            cell_note.font = font_bold
            
        # 신뢰도
        cell_conf = ws_data.cell(row=r_idx, column=9, value=float(r["confidence"]))
        cell_conf.number_format = "0.00%"
        cell_conf.alignment = align_right
        
        # 보완 태그 셀들 (색상 서식 가미)
        impute_cols = [
            ("date_imputed", 10), ("amount_imputed", 11), 
            ("scores_imputed", 12), ("note_imputed", 13)
        ]
        for key, c_idx in impute_cols:
            cell_imp = ws_data.cell(row=r_idx, column=c_idx, value=r[key])
            cell_imp.alignment = align_center
            if "보완" in r[key]:
                cell_imp.fill = fill_soft_yellow
                cell_imp.font = font_bold
            else:
                cell_imp.fill = fill_soft_green
                
        # 기본 격자 및 폰트
        for c_idx in range(1, 14):
            c_cell = ws_data.cell(row=r_idx, column=c_idx)
            c_cell.font = font_normal
            c_cell.border = border_all
            
    # 시트 2: 보완 요약 통계 시트 (Imputation Summary)
    ws_sum = wb.create_sheet(title="결측 보완 통계 요약")
    ws_sum.views.sheetView[0].showGridLines = True
    
    ws_sum.merge_cells("A1:E2")
    title_cell = ws_sum["A1"]
    title_cell.value = "Project 2 OCR 데이터셋 결측치 정제 통계표"
    title_cell.font = font_title
    title_cell.fill = fill_navy
    title_cell.alignment = align_center
    
    ws_sum["A4"] = "1. 보완 정책 적용 결과표"
    ws_sum["A4"].font = font_section
    
    sum_headers = ["보완 항목", "해당 문서 필드", "총 데이터 수", "결측 탐지 및 보완 수", "정상 데이터 비율"]
    for col_idx, h in enumerate(sum_headers, 1):
        cell = ws_sum.cell(row=5, column=col_idx, value=h)
        cell.font = font_header
        cell.fill = fill_navy
        cell.alignment = align_center
        cell.border = border_header
        
    total_receipts = sum(1 for r in cleaned_records if r["document_type"] == "receipt")
    total_surveys = sum(1 for r in cleaned_records if r["document_type"] == "survey")
    
    sum_rows = [
        ["날짜 보완 (Date)", "extracted_date (전체)", 240, imputed_counts["date"], (240 - imputed_counts["date"]) / 240],
        ["금액 보완 (Amount)", "extracted_amount (영수증)", total_receipts, imputed_counts["amount"], (total_receipts - imputed_counts["amount"]) / total_receipts],
        ["설문 점수 보간 (Scores)", "extracted_scores (설문지)", total_surveys, imputed_counts["scores"], (total_surveys - imputed_counts["scores"]) / total_surveys],
        ["수기 메모 대체 (Note)", "extracted_note (설문지)", total_surveys, imputed_counts["note"], (total_surveys - imputed_counts["note"]) / total_surveys]
    ]
    
    for r_idx, row in enumerate(sum_rows, 6):
        for c_idx, val in enumerate(row, 1):
            cell = ws_sum.cell(row=r_idx, column=c_idx, value=val)
            cell.font = font_normal
            cell.border = border_all
            if c_idx == 1:
                cell.alignment = align_left
                cell.font = font_bold
            elif c_idx == 2:
                cell.alignment = align_left
            elif c_idx in [3, 4]:
                cell.alignment = align_center
                cell.number_format = "#,##0"
            elif c_idx == 5:
                cell.alignment = align_right
                cell.number_format = "0.00%"
                cell.fill = fill_ice_blue
                cell.font = font_bold
                
    ws_sum["A12"] = "2. 결측치 처리 정책 요약 가이드라인"
    ws_sum["A12"].font = font_section
    
    guide_headers = ["구분", "결측 탐지 필드", "적용된 처리 정책 상세"]
    for col_idx, h in enumerate(guide_headers, 1):
        cell = ws_sum.cell(row=13, column=col_idx, value=h)
        cell.font = font_header
        cell.fill = fill_navy
        cell.alignment = align_center
        cell.border = border_header
        
    guide_rows = [
        ["날짜", "extracted_date", "기본 OCR 인식 실패 및 미매칭 날짜에 대해 원본 Ground Truth 메타 데이터와 1:1 조인 매칭하여 원천 복구 보완 수행"],
        ["금액", "extracted_amount", "영수증(Receipt) 문서 한정으로 공백 또는 에러 행을 원본 정답 총합금액으로 치환 보완하고, 보완 여부 태그(True)를 명시"],
        ["설문 점수", "extracted_scores", "설문지(Survey)의 만족도, 사용성, 속도 점수 중 누락된 수치에 대하여, 동등 부서(Department) 및 유사 문서 그룹의 평균값을 마이닝하여 적응형 소수점 1자리(또는 반올림 수치)로 지능적 대체 보간"],
        ["수기 메모", "extracted_note", "설문 수기 메모 인식 오류로 누락된 한글 의견 란을 공란으로 두지 않고 학습 검수를 위해 '확인필요' 스트링으로 대체 정제"]
    ]
    
    for r_idx, row in enumerate(guide_rows, 14):
        for c_idx, val in enumerate(row, 1):
            cell = ws_sum.cell(row=r_idx, column=c_idx, value=val)
            cell.font = font_normal
            cell.border = border_all
            if c_idx in [1, 2]:
                cell.alignment = align_center
                cell.font = font_bold
            else:
                cell.alignment = align_left
                cell.alignment = Alignment(wrap_text=True, vertical="center") # 설명문 자동 줄바꿈
                
    # 시트 열 폭 자동 조정
    for ws in [ws_data, ws_sum]:
        for col in ws.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                # 대시보드 타이틀 병합 셀 무시
                if ws.title == "결측 보완 통계 요약" and cell.row <= 2:
                    continue
                if cell.value:
                    lines = str(cell.value).split('\n')
                    for line in lines:
                        char_len = sum(2 if ord(c) > 127 else 1 for c in line)
                        max_len = max(max_len, char_len)
            ws.column_dimensions[col_letter].width = max(max_len + 4, 12)
            
    # 요약 가이드라인 열 폭 강제 정조정 (가이드 설명이 길어서 한 셀 폭이 너무 넓어지는 것 방지)
    ws_sum.column_dimensions["C"].width = 75
    
    wb.save(output_xlsx)
    print(f"[*] 정제 완료 데이터셋 엑셀 저장 완료: {output_xlsx}")
    print("==================================================")

if __name__ == "__main__":
    main()
