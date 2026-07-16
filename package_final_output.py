import os
import shutil
import zipfile

def main():
    print("==================================================")
    print("      Project 2 OCR 최종 산출물 패키징 프로세스      ")
    print("==================================================")
    
    target_dir = "final_output"
    zip_filename = "final_output.zip"
    
    # 1. 대상 폴더 생성 및 초기화
    if os.path.exists(target_dir):
        print(f"[*] 기존 {target_dir} 폴더 감지. 초기화 후 재구성 중...")
        shutil.rmtree(target_dir)
    os.makedirs(target_dir)
    
    transfer_files = [
        # 정제된 OCR 데이터 Excel
        ("data/processed/ocr_cleaned_dataset.xlsx", "ocr_cleaned_dataset.xlsx"),
        # OCR 품질 리포트 세트 (엑셀 + 텍스트)
        ("reports/ocr_quality_report.xlsx", "ocr_quality_report.xlsx"),
        ("reports/ocr_quality_summary.txt", "ocr_quality_summary.txt"),
        # 대시보드 실행 파일 및 원클릭 보완 구동 도구
        ("app/vision_dashboard.py", "vision_dashboard.py"),
        ("run_vision_dashboard.bat", "run_vision_dashboard.bat"),
        # 화면 시각 검증 리포트
        ("reports/dashboard_visual_check.txt", "dashboard_visual_check.txt"),
        # 깃허브 Pages 포털 게이트웨이 페이지
        ("index.html", "index.html"),
        # 실시간 대시보드 시각 분석 결과 캡처 이미지
        ("dashboard_preview_1.png", "dashboard_preview_1.png"),
        ("dashboard_preview_2.png", "dashboard_preview_2.png")
    ]
    
    print("[*] 산출물 복사 이관 작업 개시:")
    for src, dst_name in transfer_files:
        if os.path.exists(src):
            dst_path = os.path.join(target_dir, dst_name)
            shutil.copy2(src, dst_path)
            print(f"  -> 복사 완료: [ {src} ] ===> [ {dst_path} ]")
        else:
            print(f"  [경고] 원본 누락으로 무시됨: {src}")
            
    # 3. 고품격 실행 방법 README_FINAL.md 빌드 및 생성
    readme_content = """# 🔮 멀티모달 OCR 분석 최종 납품 산출물 패키지

본 패키지는 **Project 2: 멀티모달 OCR 데이터 전처리, 지능형 결측치 보강 및 임원(C-Level) 보고용 비전 대시보드**의 최종 최종 성과물 모음입니다. 실무 현업 유통 및 C-Level 보고 전개에 즉각 활용하실 수 있습니다.

---

## 📁 1. 납품 산출물 구성 상세

| 산출물 분류 | 파일명 | 기능 및 주요 활용 처 |
| :--- | :--- | :--- |
| **정제 완료 데이터** | `ocr_cleaned_dataset.xlsx` | 4대 결측 보완 정책(날짜 조인, 금액 원천보강, 부서 평균 보간, 확인필요 대체)이 탑재된 최종 전처리 완전체 데이터셋 |
| **품질 평가 리포트 (엑셀)** | `ocr_quality_report.xlsx` | 2개 시트(종합 요약 대시보드 / 개별 파일 정합 PASS-FAIL 컬러 코딩 테이블)로 구성된 다차원 평가 성적표 |
| **품질 요약 리포트 (텍스트)** | `ocr_quality_summary.txt` | 문서 종류별 CER, WER 지표율 및 OpenCV 전처리 복원 성과(84장 완치)를 담은 요약 텍스트 보고서 |
| **시각 가독성 검증서** | `dashboard_visual_check.txt` | 화면 이탈 방지, 4열 격자 일치율, 데이터프레임 세로 봉인 등 반응형 웹 공학 기반 시각 품질 통과 점검표 |
| **대시보드 애플리케이션** | `vision_dashboard.py` | 임원 보고용(네이비, 민트, 화이트 수트 핏 테마) 다중 필터 인터랙티브 Streamlit 웹 앱 소스 파일 |
| **원클릭 가동 배치 파일** | `run_vision_dashboard.bat` | 더블클릭 한 번으로 전처리 빌드 최신화 및 대시보드 무경고(Skip Email) 자동 팝업 기동을 시켜주는 핵심 가드 쉘 스크립트 |

---

## 🚀 2. 대시보드 즉시 기동 및 사용 방법

본 패키지 내부의 대시보드 웹 어플리케이션은 **더블클릭 단 한번**으로 안전하게 즉시 팝업 가동할 수 있도록 설계되어 있습니다.

### 💻 기동 실행 순서
1. 압축을 해제한 본 `final_output` 폴더 내부로 진입합니다.
2. 폴더 내에 수록된 **`run_vision_dashboard.bat`** 파일을 마우스로 **더블클릭**하여 실행합니다.
3. 검은 터미널 창에 에코 텍스트가 흘러간 후, 인터넷 브라우저 창이 새 탭으로 열리며 **임원 보고용 세련된 분석 대시보드가 자동으로 팝업 로드**됩니다.
4. **수동 접속 주소 (URL)**: 자동으로 열리지 않을 경우 아래 주소를 브라우저에 입력합니다.
   * **[http://localhost:8501](http://localhost:8501)** 또는 **[http://127.0.0.1:8501](http://127.0.0.1:8501)**

### 💡 주요 핵심 인터랙션 팁
* **다중 교차 필터링**: 좌측 사이드바에서 특정 문서구분 및 특정 부서/상호를 다중 체크 또는 해제하시면, 지표와 도넛 차트가 실시간 모션으로 즉시 재배치 연동됩니다.
* **마우스 툴팁**: 도넛 차트 조각이나 막대그래프 위에 마우스를 갖다 대시면, 세부 집계 금액 및 평균 만족도 점수가 세련되게 떠오릅니다.
* **표 격리 스크롤**: 하단의 검수 대상 표는 250픽셀 세로 높이 한계가 적용되어 페이지 전체 높이를 해치지 않으며 내부 스크롤 및 실시간 테이블 필터 단추를 지원합니다.

---
**멀티모달 OCR 분석 대시보드 개발단 배상**
"""
    
    readme_path = os.path.join(target_dir, "README_FINAL.md")
    with open(readme_path, "w", encoding="utf-8") as f_readme:
        f_readme.write(readme_content.strip())
    print(f"  -> 가이드 생성 완료: [ {readme_path} ]")
    
    # 4. final_output 폴더 ZIP 압축 프로세스
    print(f"[*] {target_dir} 폴더 전체를 {zip_filename} 파일로 압축 중...")
    
    # shutil.make_archive는 확장자 .zip을 자동으로 붙이므로 zip_filename에서 .zip을 뺀 베이스 네임 사용
    zip_base_name = zip_filename.replace(".zip", "")
    shutil.make_archive(zip_base_name, "zip", target_dir)
    
    # 압축 성공 검증
    if os.path.exists(zip_filename):
        zip_size_bytes = os.path.getsize(zip_filename)
        print(f"[+] 최종 가동 성공: {zip_filename} 압축 완료 ({zip_size_bytes:,} Bytes)")
    else:
        print("[오류] ZIP 압축 파일 생성에 실패했습니다.")
        
    print("==================================================")

if __name__ == "__main__":
    main()
