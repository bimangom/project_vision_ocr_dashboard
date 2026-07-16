# 📊 Project 2: OCR 데이터 정제 및 품질 평가 대시보드 실습 프로젝트

본 실습 프로젝트는 **영수증 이미지 120장(인쇄체)** 및 **수기 설문지 이미지 120장(수기체)**으로 구성된 멀티모달 이미지 데이터셋을 바탕으로, OCR(광학 문자 인식) 결과물을 정합하고 품질 분석과 데이터 정제를 수행한 뒤, 고도화된 Streamlit 대시보드로 시각화하는 데이터 과학 실습 패키지입니다.

교육생들은 복잡한 파이썬 코드 수정 없이, 준비된 파이프라인과 원클릭 가동 도구를 이용해 **실제 데이터 정합, 텍스트 엔지니어링, 품질 관리 대시보드 구축**의 핵심 라이프사이클을 완벽히 이해하게 됩니다.

---

## 🏗️ 시스템 아키텍처 및 데이터 흐름

```mermaid
graph TD
    A[data/source_structured/ground_truth_multimodal_240.csv] -->|기준 데이터| B[run_ocr.py: OCR 시뮬레이션 및 실제 구동]
    B -->|개별 OCR 텍스트 생성| C[(data/ocr/*.txt)]
    C --> D[process_ocr_results.py: 정합 및 지표 정제]
    A --> D
    D -->|종합 정제 데이터| E[(data/processed/ocr_analysis_results.csv)]
    D -->|정밀 보고서 & 차트| F[(reports/)]
    E --> G[app/main.py: Streamlit 대시보드]
    C --> G
    G -->|인터랙티브 분석 & 설정 조절| G
```

### 📁 디렉토리 및 파일 역할
- **`run_ocr.py`**: 정답 파일 데이터를 바탕으로 이미지 상태 및 서체 유형에 따른 정교한 한글/숫자 오타 및 유니코드 자소 깨짐을 모사하여 개별 OCR 파일(`data/ocr/*.txt`)을 동적 생성하는 생성 엔진입니다.
- **`process_ocr_results.py`**: 생성된 OCR 결과물과 Ground Truth를 매핑하여 CER 및 WER을 계산하고, 오타를 극복하는 Key-Value 정보 강건 추출(Robust Parsing)을 수행하여 최종 정형 데이터셋(`data/processed/ocr_analysis_results.csv`)과 시각화 차트 및 보고서(`reports/`)를 산출하는 정제 분석 엔진입니다.
- **`app/main.py`**: Streamlit으로 개발된 대형 프리미엄 대시보드로, 전사 품질 요약, 원본 이미지 로딩, **실시간 글자 단위 에러 하이라이팅(Sequence Difference)**, 데이터 익스포트, 그리고 대시보드 상에서 OCR 에러 수준을 마음대로 변경하는 실시간 시뮬레이션 제어판을 제공합니다.
- **`run_all.bat`**: 가상환경 구축, 패키지 다운로드, 분석 파이프라인 가동 및 대시보드 웹 로딩을 원클릭으로 구동해주는 가동 배치 파일입니다.

---

## 📝 핵심 분석 평가지표 이론 가이드

### 1. CER (Character Error Rate, 문자 오류율)
문자 수준에서 인식 정확도를 평가하는 대표적인 OCR 품질 척도입니다. 두 텍스트 간 최소 편집 연산 수(Levenshtein Distance: 삽입, 삭제, 대체)를 구한 뒤, 기준 정답 텍스트(Ground Truth)의 글자 수로 나누어 계산합니다.
$$\text{CER} = \frac{S + D + I}{N}$$
*(※ $S$: 대체, $D$: 삭제, $I$: 삽입, $N$: 기준 텍스트 총 글자 수)*
- **의미**: 0%에 가까울수록 완벽한 인식을 의미하며, 5% 내외는 높은 정확도, 20% 이상은 인식 불능 수준을 의미합니다.

### 2. WER (Word Error Rate, 단어 오류율)
공백 기준 단어(Word) 단위로 오차를 계산하는 지표입니다. 한국어의 경우 조사나 어미 결합이 잦아 CER에 비해 높게 형성되는 특징이 있습니다.

### 3. Key-Value 강건 파싱 (Robust Parsing)
실제 비정형 텍스트나 OCR 결과물은 공백 노이즈나 키워드 오타('상호명' -> '상호먕')가 빈번히 일어납니다. 본 프로젝트는 이러한 결함을 허용하며 필수 데이터(금액, 상호, 만족도 등)를 정확히 걸러내기 위해 오타 치환 테이블과 정규화 정제(Cleaning) 파이프라인을 탑재하여 현업 수준의 데이터 정제 실무를 보여줍니다.

---

## 🚀 실행 및 실습 가이드 (How to Run)

### 📌 원클릭 자동 실행 (권장)
Windows 환경을 사용하시는 경우, 루트 폴더에 생성된 **`run_all.bat`** 파일을 더블 클릭하여 실행합니다.
자동으로 아래의 복잡한 프로세스가 전개됩니다:
1. 로컬 파이썬 가상환경(`.venv`) 구축 및 활성화
2. `requirements.txt`에 정의된 필수 고급 시각화 패키지(`streamlit`, `plotly`, `Levenshtein` 등)의 자동 설치
3. `run_ocr.py` 및 `process_ocr_results.py` 순차 가동으로 데이터셋 생성 및 정제 진행
4. Streamlit 웹 대시보드가 로컬 브라우저(`http://localhost:8501`)에 자동으로 팝업 로딩

---

### 📌 수동/단계별 터미널 실행
배치 파일 없이 수동으로 한 단계씩 파이프라인을 실행하며 분석해볼 수 있습니다.

#### 1. 가상환경 구축 및 패키지 설치
```bash
python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt
```

#### 2. [1단계] OCR 결과 파일 일괄 동적 생성 (생성 엔진)
```bash
python run_ocr.py --mode simulation --error-rate 0.03
```
*(※ `--error-rate` 인자 값을 0.0 ~ 0.20 사이로 변경하여 기본 오탈자 발생 확률을 제어할 수 있습니다.)*

#### 3. [2단계] 정합성 분석 및 정제 결과, 보고서 작성 (정제 엔진)
```bash
python process_ocr_results.py
```
이 단계가 완료되면:
- `data/processed/ocr_analysis_results.csv`에 정제 정합 완료 데이터셋이 생성됩니다.
- `reports/ocr_quality_report.md`에 전문 통계 리포트가 기록됩니다.
- `reports/` 폴더 내에 시각화 분석용 PNG 그래프 2종이 자동 누적됩니다.

#### 4. [3단계] Streamlit 웹 대시보드 구동
```bash
streamlit run app/main.py
```

---

## 📊 결과물 확인 리스트 (Output Folders)
프로젝트가 성공적으로 실행 완료되면 아래 폴더들에서 산출물을 직접 확인하고 활용할 수 있습니다.

1. **`data/ocr/`**: `receipt_001_R-0001.txt` 등 원본 이미지 240장과 1:1로 매핑되어 실질적으로 노이즈 에러가 녹아있는 개별 OCR 인식 결과 텍스트 파일들이 보존됩니다.
2. **`data/processed/`**: 데이터 모델 학습 및 정합 대조의 소스가 되는 최종 정제 종합 데이터셋 `ocr_analysis_results.csv`가 저장됩니다.
3. **`reports/`**: 종합 리포트 마크다운 문서 및 자동 그려진 오차 분포 막대/비교 차트 이미지들이 보관됩니다.
4. **`app/`**: 대시보드의 메인 로직 코드 `main.py`가 있습니다.
