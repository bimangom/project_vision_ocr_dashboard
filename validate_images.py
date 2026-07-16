import os
import csv

def main():
    gt_file_path = "data/source_structured/ground_truth_multimodal_240.csv"
    report_path = "reports/data_image_validation_report.txt"
    
    # reports 폴더 보장
    if not os.path.exists("reports"):
        os.makedirs("reports")
        
    if not os.path.exists(gt_file_path):
        print(f"[Error] 정답 CSV '{gt_file_path}' 파일을 찾을 수 없습니다.")
        return
        
    print("==================================================")
    print("      OCR 실습용 이미지 및 데이터 무결성 검증    ")
    print("==================================================")
    
    # 데이터 로드 (BOM 방어)
    records = []
    with open(gt_file_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)
            
    total_records = len(records)
    print(f"[*] 정답 데이터 총 {total_records}건을 로드했습니다.")
    print("[*] 디스크 이미지 일치 여부 및 ID 무결성 정밀 검증 시작...")
    
    # 분석용 상태 변수
    seen_ids = set()
    duplicated_ids = []
    missing_images = []
    invalid_extensions = []
    
    # 허용되는 이미지 확장자 규격
    VALID_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
    
    for idx, row in enumerate(records, 1):
        record_id = row.get('record_id', '').strip()
        image_path = row.get('image_filename', '').strip()
        
        # 1. 중복 ID 검증
        if not record_id:
            duplicated_ids.append((idx, "빈 ID", image_path))
        elif record_id in seen_ids:
            duplicated_ids.append((idx, record_id, image_path))
        else:
            seen_ids.add(record_id)
            
        # 2. 이미지 존재성 검증
        if not image_path:
            missing_images.append((record_id, "경로 누락"))
        elif not os.path.exists(image_path):
            missing_images.append((record_id, image_path))
            
        # 3. 확장자 무결성 검증
        if image_path:
            _, ext = os.path.splitext(image_path.lower())
            if ext not in VALID_EXTENSIONS:
                invalid_extensions.append((record_id, image_path, ext if ext else "확장자 없음"))
                
    # 텍스트용 테이블 렌더러 함수
    def render_table(headers, rows):
        if not rows:
            return "    (결함 없음)\n"
        # 각 컬럼의 최대 너비 계산
        col_widths = [len(h) for headers_list in [headers] for h in headers_list]
        for row in rows:
            for i, val in enumerate(row):
                col_widths[i] = max(col_widths[i], len(str(val)))
                
        # 포맷 스트링 구성
        format_str = " | ".join([f"{{:<{w}}}" for w in col_widths])
        separator = "-+-".join(["-" * w for w in col_widths])
        
        lines = []
        lines.append(format_str.format(*headers))
        lines.append(separator)
        for row in rows:
            lines.append(format_str.format(*[str(val) for val in row]))
        return "\n".join(["    " + l for l in lines]) + "\n"

    # 검증 결과 텍스트 파일 작성
    with open(report_path, "w", encoding="utf-8") as out:
        out.write("======================================================================\n")
        out.write("             Project 2 OCR 데이터 및 이미지 정합 무결성 검증 보고서\n")
        out.write("======================================================================\n\n")
        
        out.write(f"- 전체 정합 대조 데이터 건수: {total_records} 건\n")
        out.write(f"- 검사 일시: 2026-07-16 (로컬 기준)\n")
        out.write(f"- 정상 매칭 이미지 수: {total_records - len(missing_images)} 건\n\n")
        
        out.write("----------------------------------------------------------------------\n")
        out.write("1. 중복 Record ID 검사 결과\n")
        out.write("----------------------------------------------------------------------\n")
        out.write(f"- 감지된 중복 ID 수: {len(duplicated_ids)} 건\n")
        out.write(render_table(["행 번호(1-indexed)", "Record ID", "지정 이미지 경로"], duplicated_ids))
        out.write("\n")
        
        out.write("----------------------------------------------------------------------\n")
        out.write("2. 누락 이미지 파일 검사 결과 (디스크 미존재)\n")
        out.write("----------------------------------------------------------------------\n")
        out.write(f"- 누락된 이미지 수: {len(missing_images)} 건\n")
        out.write(render_table(["Record ID", "누락 이미지 지정 경로"], missing_images))
        out.write("\n")
        
        out.write("----------------------------------------------------------------------\n")
        out.write("3. 잘못되거나 비표준 확장자 검사 결과\n")
        out.write("----------------------------------------------------------------------\n")
        out.write(f"- 비규격 확장자 수: {len(invalid_extensions)} 건\n")
        out.write(render_table(["Record ID", "지정 이미지 경로", "감지된 확장자"], invalid_extensions))
        out.write("\n")
        
        out.write("======================================================================\n")
        out.write("                                 보고서 종료\n")
        out.write("======================================================================\n")
        
    print("==================================================")
    print("             무결성 검증 스크립트 실행 완료       ")
    print(f"  - 중복 Record ID: {len(duplicated_ids)} 건")
    print(f"  - 누락 이미지 파일: {len(missing_images)} 건")
    print(f"  - 잘못된 확장자 파일: {len(invalid_extensions)} 건")
    print(f"  - 검사 결과 저장 위치: {os.path.abspath(report_path)}")
    print("==================================================")

if __name__ == "__main__":
    main()
