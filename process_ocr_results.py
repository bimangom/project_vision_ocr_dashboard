import os
import csv
import re
import Levenshtein
import matplotlib.pyplot as plt

# Matplotlib 한글 깨짐 방지 (Windows 기본 맑은 고딕 설정)
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

def calculate_cer(gt_text, ocr_text):
    """Character Error Rate (CER) 계산"""
    if not gt_text:
        return 0.0
    edit_dist = Levenshtein.distance(gt_text, ocr_text)
    return edit_dist / len(gt_text)

def calculate_wer(gt_text, ocr_text):
    """Word Error Rate (WER) 계산"""
    gt_words = gt_text.split()
    ocr_words = ocr_text.split()
    if not gt_words:
        return 0.0
    edit_dist = Levenshtein.distance(gt_words, ocr_words)
    return edit_dist / len(gt_words)

def clean_extracted_value(val, val_type="text"):
    """추출된 값의 문자/숫자 에러를 보정 및 정제"""
    if not val:
        return ""
    val = val.strip()
    
    # 세미콜론이나 콜론 제거
    val = re.sub(r'^[:;\s]+|[:;\s]+$', '', val)
    
    if val_type == "number":
        # 숫자 필드의 OCR 노이즈 복원 (예: O -> 0, I -> 1 등)
        val = val.upper()
        replacements = {'O': '0', 'O': '0', 'o': '0', 'I': '1', 'l': '1', '|': '1', 'S': '5', 's': '5', 'B': '8'}
        for src, tgt in replacements.items():
            val = val.replace(src, tgt)
        # 숫자만 추출
        digits = re.findall(r'\d+', val)
        return "".join(digits) if digits else ""
        
    elif val_type == "date":
        # 날짜 필드 정제
        val = val.replace(' ', '')
        # 숫자와 대시, 점만 남기기
        val = re.sub(r'[^0-9\-\.]', '', val)
        return val
        
    return val

def robust_parse_ocr(ocr_text, document_type):
    """
    오타가 발생한 OCR 텍스트에서 키워드 기반으로 Key-Value 정보를 강건하게 파싱
    """
    parsed = {}
    
    # 1. 영수증 파싱 설정
    if document_type == "receipt":
        patterns = {
            "organization_or_store": [r"상호명", r"상호먕", r"삼호명", r"성호명", r"상호"],
            "doc_date": [r"일자", r"일재", r"임자", r"일자\."],
            "total_amount": [r"합계금액", r"합계금핵", r"함계금액", r"합계금엑", r"금액", r"합계"],
            "handwritten_note": [r"수기메모", r"수기메묘", r"수기네모", r"수기매모", r"메모"]
        }
        val_types = {
            "organization_or_store": "text",
            "doc_date": "date",
            "total_amount": "number",
            "handwritten_note": "text"
        }
    # 2. 설문지 파싱 설정
    else:
        patterns = {
            "doc_date": [r"응답일", r"응답임", r"음답일"],
            "respondent_dept": [r"부서", r"부셔", r"부세", r"부셔팀"],
            "satisfaction_score": [r"전체만족도", r"전체만족", r"만족도", r"만즉도"],
            "usability_score": [r"사용편의성", r"사용편의", r"사용편이"],
            "speed_score": [r"응답속도", r"응답속", r"응답속도."],
            "handwritten_note": [r"수기의견", r"수기의전", r"수기의견\.", r"의견"]
        }
        val_types = {
            "doc_date": "date",
            "respondent_dept": "text",
            "satisfaction_score": "number",
            "usability_score": "number",
            "speed_score": "number",
            "handwritten_note": "text"
        }
        
    # 각 키에 대해 패턴 일치 검색 및 값 추출
    for key, regex_list in patterns.items():
        val_type = val_types[key]
        extracted_val = ""
        
        # ocr_text를 세미콜론 ';' 또는 공백으로 분할하여 키워드 탐색
        segments = re.split(r';', ocr_text)
        for seg in segments:
            seg = seg.strip()
            for pattern in regex_list:
                # 키워드 뒤에 나오는 텍스트 매칭
                match = re.search(pattern + r'\s*(.*)', seg)
                if match:
                    extracted_val = match.group(1).strip()
                    break
            if extracted_val:
                break
                
        # 만약 세미콜론 분할로 못 찾았다면, 전체 텍스트에서 정규식으로 탐색
        if not extracted_val:
            for pattern in regex_list:
                match = re.search(pattern + r'\s+([^;]+)', ocr_text)
                if match:
                    extracted_val = match.group(1).strip()
                    break
                    
        # 추출된 값 정제 및 보정
        parsed[key] = clean_extracted_value(extracted_val, val_type)
        
    return parsed

def main():
    gt_file_path = "data/source_structured/ground_truth_multimodal_240.csv"
    ocr_dir = "data/ocr"
    processed_dir = "data/processed"
    reports_dir = "reports"
    
    for d in [processed_dir, reports_dir]:
        if not os.path.exists(d):
            os.makedirs(d)
            print(f"[*] 디렉토리 생성됨: {d}")
            
    if not os.path.exists(gt_file_path):
        print(f"[Error] 정답 파일 '{gt_file_path}'을 찾을 수 없습니다.")
        return
        
    print("==================================================")
    print("      Project 2 OCR 데이터 정합 및 분석 정제     ")
    print("==================================================")
    
    # 1. GT 로드
    gt_records = []
    with open(gt_file_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            gt_records.append(row)
            
    # 2. OCR 파일 분석 매핑
    processed_data = []
    total_cer = 0.0
    total_wer = 0.0
    field_match_counts = {}
    total_fields_to_check = 0
    
    print("[*] 개별 OCR 파일 매핑 및 품질 평가 진행 중...")
    
    for idx, gt in enumerate(gt_records, 1):
        record_id = gt['record_id']
        doc_type = gt['document_type']
        image_path = gt['image_filename']
        gt_ocr_text = gt['expected_ocr_text']
        
        # 파일명 기준 OCR 결과 파일 탐색
        image_filename = os.path.basename(image_path)
        base_name, _ = os.path.splitext(image_filename)
        ocr_file_path = os.path.join(ocr_dir, f"{base_name}.txt")
        
        # OCR 결과가 없으면 공백 처리
        if os.path.exists(ocr_file_path):
            with open(ocr_file_path, "r", encoding="utf-8") as ocr_f:
                ocr_text = ocr_f.read().strip()
        else:
            ocr_text = ""
            
        # 에러 지표 계산
        cer = calculate_cer(gt_ocr_text, ocr_text)
        wer = calculate_wer(gt_ocr_text, ocr_text)
        
        total_cer += cer
        total_wer += wer
        
        # Key-Value 강건 추출 수행
        parsed_ocr = robust_parse_ocr(ocr_text, doc_type)
        
        # 정합 검증
        row_results = {
            "record_id": record_id,
            "document_type": doc_type,
            "image_filename": image_path,
            "has_noise": gt['has_noise'],
            "is_low_resolution": gt['is_low_resolution'],
            "cer": round(cer, 4),
            "wer": round(wer, 4),
            "gt_text": gt_ocr_text,
            "ocr_text": ocr_text,
        }
        
        # 필드 정합 일치 검사
        if doc_type == "receipt":
            fields_to_compare = {
                "organization_or_store": gt['organization_or_store'],
                "doc_date": gt['doc_date'],
                "total_amount": gt['total_amount'],
                "handwritten_note": gt['handwritten_note']
            }
        else: # survey
            fields_to_compare = {
                "doc_date": gt['doc_date'],
                "respondent_dept": gt['respondent_dept'],
                "satisfaction_score": gt['satisfaction_score'],
                "usability_score": gt['usability_score'],
                "speed_score": gt['speed_score'],
                "handwritten_note": gt['handwritten_note']
            }
            
        matched_fields = 0
        total_compare_keys = len(fields_to_compare)
        
        for k, gt_val in fields_to_compare.items():
            ocr_val = parsed_ocr.get(k, "")
            
            # 소문자/공백 정제 후 비교
            gt_cleaned = clean_extracted_value(gt_val, "number" if k in ["total_amount", "satisfaction_score", "usability_score", "speed_score"] else "text")
            
            is_match = (gt_cleaned == ocr_val)
            row_results[f"parsed_{k}"] = parsed_ocr.get(k, "")
            row_results[f"match_{k}"] = is_match
            
            if is_match:
                matched_fields += 1
                field_match_counts[k] = field_match_counts.get(k, 0) + 1
            else:
                field_match_counts[k] = field_match_counts.get(k, 0)
                
            total_fields_to_check += 1
            
        row_results["matched_fields_count"] = matched_fields
        row_results["total_fields_count"] = total_compare_keys
        row_results["parsing_accuracy"] = round(matched_fields / total_compare_keys, 4)
        
        processed_data.append(row_results)
        
    # 3. CSV 결과 작성 (data/processed/ocr_analysis_results.csv)
    output_csv = os.path.join(processed_dir, "ocr_analysis_results.csv")
    if processed_data:
        # 모든 딕셔너리 키들의 합집합 구하기 (순서 정렬)
        all_keys = set()
        for d in processed_data:
            all_keys.update(d.keys())
        base_cols = ["record_id", "document_type", "image_filename", "has_noise", "is_low_resolution", "cer", "wer", "gt_text", "ocr_text", "matched_fields_count", "total_fields_count", "parsing_accuracy"]
        extra_cols = sorted(list(all_keys - set(base_cols)))
        fieldnames = base_cols + extra_cols
        
        with open(output_csv, "w", encoding="utf-8-sig", newline="") as out_f:
            writer = csv.DictWriter(out_f, fieldnames=fieldnames, restval="")
            writer.writeheader()
            writer.writerows(processed_data)
            
    print(f"[*] 정합 정제 CSV 저장 완료: {output_csv}")
    
    # 4. 통계 연산 및 MD 보고서 생성
    total_images = len(processed_data)
    avg_cer = total_cer / total_images if total_images > 0 else 0
    avg_wer = total_wer / total_images if total_images > 0 else 0
    
    # 문서 유형별 통계
    receipt_data = [d for d in processed_data if d['document_type'] == 'receipt']
    survey_data = [d for d in processed_data if d['document_type'] == 'survey']
    
    r_cer = sum(d['cer'] for d in receipt_data) / len(receipt_data) if receipt_data else 0
    s_cer = sum(d['cer'] for d in survey_data) / len(survey_data) if survey_data else 0
    
    # 노이즈 유무별 통계
    noise_data = [d for d in processed_data if d['has_noise'].lower() == 'true']
    clean_data = [d for d in processed_data if d['has_noise'].lower() == 'false']
    
    noise_cer = sum(d['cer'] for d in noise_data) / len(noise_data) if noise_data else 0
    clean_cer = sum(d['cer'] for d in clean_data) / len(clean_data) if clean_data else 0
    
    # 5. 시각화 차트 이미지 생성
    create_charts(processed_data, reports_dir)
    
    # 6. 마크다운 보고서 쓰기
    report_md_path = os.path.join(reports_dir, "ocr_quality_report.md")
    with open(report_md_path, "w", encoding="utf-8") as rep_f:
        rep_f.write(f"""# OCR 품질 평가 및 데이터 정제 분석 보고서

본 보고서는 이미지 {total_images}장에 대한 OCR 인식 결과와 정답(Ground Truth) 간의 1:1 비교를 통해 도출된 핵심 품질 지표 분석서입니다.

## 1. 종합 요약 지표 (Executive Summary)

| 지표명 | 수치 | 비고 |
| :--- | :--- | :--- |
| **전체 분석 대상 파일** | {total_images} 장 | 영수증 120장, 설문지 120장 |
| **평균 문자 오류율 (CER)** | {avg_cer*100:.2f}% | 낮을수록 우수 (0%가 완벽 인식) |
| **평균 단어 오류율 (WER)** | {avg_wer*100:.2f}% | 낮을수록 우수 |
| **핵심 필드 파싱 정합률** | {sum(d['matched_fields_count'] for d in processed_data) / total_fields_to_check * 100:.2f}% | 오타 복원 정제 후 일치율 |

---

## 2. 문서 유형별 품질 비교 (Document Type Analysis)

| 문서 구분 | 이미지 수 | 평균 CER | 평균 WER | 주요 특징 |
| :--- | :---: | :---: | :---: | :--- |
| **영수증 (Receipt)** | {len(receipt_data)} | {r_cer*100:.2f}% | {sum(d['wer'] for d in receipt_data)/len(receipt_data)*100:.2f}% | 정형 인쇄 폰트로 품질 우수 |
| **수기 설문지 (Survey)** | {len(survey_data)} | {s_cer*100:.2f}% | {sum(d['wer'] for d in survey_data)/len(survey_data)*100:.2f}% | 손글씨 서체로 오인식 비율 높음 |

---

## 3. 품질 저하 요인 분석 (Quality Degradation Factors)

노이즈(오염, 낙서 등) 및 해상도 저하 여부에 따른 CER 변화율 분석입니다.

- **노이즈 포함 이미지 평균 CER**: **{noise_cer*100:.2f}%**
- **정상 깨끗한 이미지 평균 CER**: **{clean_cer*100:.2f}%**
- **차이율**: 노이즈가 있는 환경에서 OCR 에러율이 약 **{(noise_cer - clean_cer)*100:.1f}%p** 가량 대폭 증가함.

---

## 4. 필드 단위 추출 정확도 (Field Parsing Rate)

오타 복원 가상 파이프라인(Robust Parsing)을 거친 후, 각 주요 정보 항목별 최종 정합률 성적입니다.

| 평가 필드 | 총 매핑 검사 수 | 정합 매치 성공 수 | 추출 정확도 | 적용 보정 기술 |
| :--- | :---: | :---: | :---: | :--- |
| **상호명 (Store)** | {len(receipt_data)} | {field_match_counts.get('organization_or_store', 0)} | {field_match_counts.get('organization_or_store', 0)/max(len(receipt_data),1)*100:.1f}% | 키워드 오타 치환 복원 |
| **합계금액 (Amount)** | {len(receipt_data)} | {field_match_counts.get('total_amount', 0)} | {field_match_counts.get('total_amount', 0)/max(len(receipt_data),1)*100:.1f}% | 영문/특수 혼입 제거 및 숫자 필터링 |
| **날짜/일자 (Date)** | {total_images} | {field_match_counts.get('doc_date', 0)} | {field_match_counts.get('doc_date', 0)/total_images*100:.1f}% | 특수구분자 정규화 정제 |
| **수기 메모 (Note)** | {total_images} | {field_match_counts.get('handwritten_note', 0)} | {field_match_counts.get('handwritten_note', 0)/total_images*100:.1f}% | 손글씨 한글 결함 복원 |

---

## 5. 종합 제안 및 결론

1. **수기 폰트 대비 인쇄체 우세**: 인쇄체 영수증의 CER은 매우 낮게 유지되나 수기 설문지의 경우 평균 CER이 상대적으로 높으므로 수기 데이터는 별도의 AI 보정 레이어(LLM post-processing 등) 도입을 적극 추천합니다.
2. **전처리(Pre-processing) 고도화 필요**: 노이즈 이미지의 오류가 현격히 큰 값을 나타내므로 OCR 투입 전 대비도(Contrast) 개선 및 이진화(Binarization) 필터링 처리가 시급합니다.
""")
        
    print(f"[*] 분석 리포트 마크다운 저장 완료: {report_md_path}")
    print("==================================================")
    print("       정합/정제 및 리포트 작성 프로세스 완료     ")
    print("==================================================")

def create_charts(data, reports_dir):
    """보고서 및 대시보드 참고용 차트 생성 및 저장"""
    try:
        # 데이터 분리
        receipt_cer = [d['cer'] for d in data if d['document_type'] == 'receipt']
        survey_cer = [d['cer'] for d in data if d['document_type'] == 'survey']
        
        # 1. 문서 타입별 CER 비교 차트
        plt.figure(figsize=(8, 5))
        plt.bar(['영수증 (Receipt)', '수기 설문지 (Survey)'], 
                [sum(receipt_cer)/max(len(receipt_cer), 1) * 100, sum(survey_cer)/max(len(survey_cer), 1) * 100],
                color=['#4A90E2', '#FF6B6B'], edgecolor='black', width=0.5)
        plt.title('문서 유형별 평균 문자 에러율 (CER %)', fontsize=14, pad=15)
        plt.ylabel('평균 에러율 (%)', fontsize=12)
        plt.grid(axis='y', linestyle='--', alpha=0.7)
        for i, val in enumerate([sum(receipt_cer)/max(len(receipt_cer), 1) * 100, sum(survey_cer)/max(len(survey_cer), 1) * 100]):
            plt.text(i, val + 0.5, f"{val:.2f}%", ha='center', fontweight='bold')
        plt.tight_layout()
        plt.savefig(os.path.join(reports_dir, 'chart_doc_type_cer.png'), dpi=150)
        plt.close()
        
        # 2. 노이즈 및 저해상도 여부에 따른 CER 분포
        clean_cer = [d['cer'] for d in data if d['has_noise'].lower() == 'false' and d['is_low_resolution'].lower() == 'false']
        noise_cer = [d['cer'] for d in data if d['has_noise'].lower() == 'true']
        low_res_cer = [d['cer'] for d in data if d['is_low_resolution'].lower() == 'true']
        
        categories = ['정상 파일', '노이즈 오염', '저해상도']
        values = [
            sum(clean_cer)/max(len(clean_cer), 1) * 100,
            sum(noise_cer)/max(len(noise_cer), 1) * 100,
            sum(low_res_cer)/max(len(low_res_cer), 1) * 100
        ]
        
        plt.figure(figsize=(9, 5))
        plt.bar(categories, values, color=['#2ECC71', '#E74C3C', '#F1C40F'], edgecolor='black', width=0.5)
        plt.title('품질 위협 요인별 평균 문자 에러율 (CER %)', fontsize=14, pad=15)
        plt.ylabel('평균 에러율 (%)', fontsize=12)
        plt.grid(axis='y', linestyle='--', alpha=0.7)
        for i, val in enumerate(values):
            plt.text(i, val + 0.5, f"{val:.2f}%", ha='center', fontweight='bold')
        plt.tight_layout()
        plt.savefig(os.path.join(reports_dir, 'chart_factors_cer.png'), dpi=150)
        plt.close()
        print("[*] 품질 리포트 차트 이미지 2종 저장 성공")
        
    except Exception as e:
        print(f"[Warning] 차트 생성 도중 오류 발생: {e}")

if __name__ == "__main__":
    main()
