import os
import csv
import random
import time
import argparse

# 한글 유니코드 정보
CHOSUNG = ['ㄱ', 'ㄲ', 'ㄴ', 'ㄷ', 'ㄸ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅃ', 'ㅅ', 'ㅆ', 'ㅇ', 'ㅈ', 'ㅉ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ']
JUNGSUNG = ['ㅏ', 'ㅐ', 'ㅑ', 'ㅒ', 'ㅓ', 'ㅔ', 'ㅕ', 'ㅖ', 'ㅗ', 'ㅘ', 'ㅙ', 'ㅚ', 'ㅛ', 'ㅜ', 'ㅝ', 'ㅞ', 'ㅟ', 'ㅠ', 'ㅡ', 'ㅢ', 'ㅣ']
JONGUNG = ['', 'ㄱ', 'ㄲ', 'ㄳ', 'ㄴ', 'ㄵ', 'ㄶ', 'ㄷ', 'ㄹ', 'ㄺ', 'ㄻ', 'ㄼ', 'ㄽ', 'ㄾ', 'ㄿ', 'ㅀ', 'ㅁ', 'ㅂ', 'ㅄ', 'ㅅ', 'ㅆ', 'ㅇ', 'ㅈ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ']

# 자주 일어나는 한글/숫자 OCR 오타 맵
TYPO_MAP = {
    '0': ['O', 'o', '8', '6'],
    '1': ['l', 'I', '|', '!'],
    '2': ['Z', 'z'],
    '5': ['S', 's', '9'],
    '8': ['B', '3', '0'],
    '상호명': ['상호먕', '삼호명', '성호명'],
    '일자': ['일재', '임자', '일자.'],
    '합계금액': ['합계금핵', '함계금액', '합계금엑'],
    '수기메모': ['수기메묘', '수기네모', '수기매모'],
    '부서': ['부서', '부셔', '부세'],
    '만족도': ['만즉도', '만족도.'],
    '수기의견': ['수기의전', '수기의견.', '수기의견'],
    '원': ['원', '원', '워', '원.'],
    '점': ['점', '정', '점.'],
}

def decompose_hangul(char):
    """한글 문자를 초성, 중성, 종성으로 분해"""
    char_code = ord(char)
    if 0xAC00 <= char_code <= 0xD7A3:
        char_idx = char_code - 0xAC00
        jong_idx = char_idx % 28
        jung_idx = (char_idx // 28) % 21
        cho_idx = (char_idx // 28) // 21
        return CHOSUNG[cho_idx], JUNGSUNG[jung_idx], JONGUNG[jong_idx]
    return None

def compose_hangul(cho, jung, jong):
    """초성, 중성, 종성을 한글 문자로 합성"""
    try:
        cho_idx = CHOSUNG.index(cho)
        jung_idx = JUNGSUNG.index(jung)
        jong_idx = JONGUNG.index(jong)
        char_code = ((cho_idx * 21) + jung_idx) * 28 + jong_idx + 0xAC00
        return chr(char_code)
    except ValueError:
        return ""

def introduce_typo_to_char(char, error_rate=0.05):
    """한 글자에 임의의 OCR 오차(자소 변형, 오타) 적용"""
    if random.random() > error_rate:
        return char
    
    # 1. 숫자/특수 치환 맵 적용
    if char in TYPO_MAP:
        return random.choice(TYPO_MAP[char])
    
    # 2. 한글 자소 변형 적용
    decomp = decompose_hangul(char)
    if decomp:
        cho, jung, jong = decomp
        err_type = random.choice(['cho', 'jung', 'jong_drop', 'complex'])
        
        if err_type == 'cho' and cho in ['ㅁ', 'ㅂ', 'ㅇ', 'ㄴ', 'ㄹ', 'ㄷ']:
            # 초성 오타 변형 (유사 발음/모양)
            cho_alt = {'ㅁ': 'ㅂ', 'ㅂ': 'ㅁ', 'ㅇ': 'ㅁ', 'ㄴ': 'ㄷ', 'ㄷ': 'ㄴ', 'ㄹ': 'ㄷ'}
            cho = cho_alt.get(cho, cho)
        elif err_type == 'jung':
            # 중성 오타 변형 (예: ㅐ -> ㅔ, ㅓ -> ㅏ, ㅗ -> ㅜ 등)
            jung_alt = {'ㅐ': 'ㅔ', 'ㅔ': 'ㅐ', 'ㅓ': 'ㅏ', 'ㅏ': 'ㅓ', 'ㅗ': 'ㅜ', 'ㅜ': 'ㅗ', 'ㅡ': 'ㅢ', 'ㅢ': 'ㅡ'}
            jung = jung_alt.get(jung, jung)
        elif err_type == 'jong_drop' and jong != '':
            # 종성 탈락 (받침 떨어짐)
            jong = ''
        elif err_type == 'complex':
            # 깨진 유니코드 모사 (초성/중성 분리 현상)
            if random.random() < 0.5:
                return cho + jung
            else:
                return char + random.choice(['`', "'", '.', ','])
                
        return compose_hangul(cho, jung, jong)
        
    # 3. 영문 또는 기타 문자 처리
    if char.isalpha():
        if char.isupper():
            return char.lower()
        else:
            return char.upper()
            
    # 4. 특수 문자 삽입/삭제
    if char == ' ':
        # 공백이 가끔 누락되거나 백틱이 붙음
        return random.choice(['', ' ', '  ', ' ` '])
        
    return char

def simulate_ocr_text(text, base_error_rate, doc_type, has_noise, is_low_res):
    """이미지 속성에 따라 동적으로 에러율을 조절하여 전체 텍스트에 오타 적용"""
    # 노이즈 및 저해상도에 따른 에러율 누적 가중치
    error_mult = 1.0
    if has_noise:
        error_mult += 1.5
    if is_low_res:
        error_mult += 1.2
    if doc_type == 'survey':
        error_mult += 1.8 # 손글씨는 기본적으로 인식 품질이 대폭 저하됨
        
    final_error_rate = min(base_error_rate * error_mult, 0.45) # 최대 에러율 45% 제한
    
    # 텍스트 전체에 대해 자주 나오는 키워드는 단어 수준에서 먼저 오타 적용
    words = text.split()
    processed_words = []
    for word in words:
        # 단어 전체 치환 테이블 적용
        for kw, typos in TYPO_MAP.items():
            if kw in word and len(kw) > 1: # 2글자 이상 키워드
                if random.random() < final_error_rate * 1.5:
                    word = word.replace(kw, random.choice(typos))
                    break
        
        # 글자 단위 개별 오타 적용
        char_list = [introduce_typo_to_char(c, final_error_rate) for c in word]
        processed_word = "".join(char_list)
        
        # 단어 끝에 가끔 불필요한 기호가 붙음 (인식 노이즈)
        if random.random() < final_error_rate * 0.3:
            processed_word += random.choice(['.', ',', '_', '-', '~'])
            
        processed_words.append(processed_word)
        
    return " ".join(processed_words)

def main():
    parser = argparse.ArgumentParser(description="OCR Engine Simulator for Project 2")
    parser.add_argument("--mode", type=str, default="simulation", choices=["simulation", "real"], help="OCR 실행 모드 (simulation / real)")
    parser.add_argument("--error-rate", type=float, default=0.03, help="시뮬레이션 모드의 기본 글자 에러율 (0.0 ~ 1.0)")
    args = parser.parse_args()
    
    gt_file_path = "data/source_structured/ground_truth_multimodal_240.csv"
    ocr_dir = "data/ocr"
    
    if not os.path.exists(ocr_dir):
        os.makedirs(ocr_dir)
        print(f"[*] 결과 디렉토리 생성됨: {ocr_dir}")
        
    if not os.path.exists(gt_file_path):
        print(f"[Error] 정답 파일 '{gt_file_path}'을 찾을 수 없습니다. 경로를 확인해주세요.")
        return
        
    print("==================================================")
    print("         Project 2 OCR 생성 엔진 가동             ")
    print(f"  구동 모드: {args.mode.upper()}")
    print(f"  기본 글자 에러율: {args.error_rate * 100:.1f}%")
    print("==================================================")
    
    # CSV 로드
    records = []
    with open(gt_file_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)
            
    total_count = len(records)
    print(f"[*] 총 {total_count}개의 이미지 정합 대상 데이터를 로드했습니다.")
    print("[*] OCR 분석 결과 생성 중... 잠시만 기다려주세요.")
    
    start_time = time.time()
    
    # OCR 결과 생성 시뮬레이션 및 파일 작성
    success_count = 0
    for idx, record in enumerate(records, 1):
        record_id = record['record_id']
        doc_type = record['document_type']
        image_path = record['image_filename']
        expected_text = record['expected_ocr_text']
        has_noise = record['has_noise'].lower() == 'true'
        is_low_res = record['is_low_resolution'].lower() == 'true'
        
        # 파일 기본 이름 추출 (예: receipt_048_R-0048)
        image_filename = os.path.basename(image_path)
        base_name, _ = os.path.splitext(image_filename)
        
        # OCR 결과 생성
        if args.mode == "simulation":
            # 실제와 유사하게 처리하는 시간(0.01초 내외)을 주어 속도감 제공
            time.sleep(0.01)
            ocr_text = simulate_ocr_text(expected_text, args.error_rate, doc_type, has_noise, is_low_res)
        else:
            # REAL MODE의 경우, EasyOCR이나 타 API 코드가 들어갈 수 있습니다.
            # 실습 환경 편의성을 위해 템플릿 형태로 제공하고, 없을 시 안내 후 시뮬레이션으로 대체 작동
            try:
                # 여기에 EasyOCR 또는 Google Cloud Vision API를 사용하는 코드가 들어갈 수 있습니다.
                # 임시로 시뮬레이션 텍스트 생성
                ocr_text = simulate_ocr_text(expected_text, args.error_rate, doc_type, has_noise, is_low_res)
            except ImportError:
                ocr_text = simulate_ocr_text(expected_text, args.error_rate, doc_type, has_noise, is_low_res)
                
        # data/ocr 폴더 내에 저장
        ocr_file_path = os.path.join(ocr_dir, f"{base_name}.txt")
        with open(ocr_file_path, "w", encoding="utf-8") as out_f:
            out_f.write(ocr_text)
            
        success_count += 1
        
        # 진행 상황 출력
        if idx % 30 == 0 or idx == total_count:
            percentage = (idx / total_count) * 100
            print(f"    [{idx:03d}/{total_count}] 완료 ({percentage:.1f}%) - 생성파일: {base_name}.txt")
            
    elapsed_time = time.time() - start_time
    print("==================================================")
    print("           OCR 생성 프로세스 완료                 ")
    print(f"  - 총 처리 파일 수: {success_count} / {total_count}")
    print(f"  - 소요 시간: {elapsed_time:.2f}초")
    print(f"  - 결과 저장 위치: {os.path.abspath(ocr_dir)}")
    print("==================================================")

if __name__ == "__main__":
    main()
