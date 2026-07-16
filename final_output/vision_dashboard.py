import streamlit as st
import pandas as pd
import json
import os
import plotly.express as px
import plotly.graph_objects as go

# 대시보드 페이지 기본 레이아웃 구성 설정 (임원 보고용 와이드 핏)
st.set_page_config(
    page_title="멀티모달 OCR 분석 대시보드",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 임원 보고용 (Executive Style: Navy, White, Mint) 고품격 커스텀 CSS
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Noto+Sans+KR:wght@300;400;500;700&display=swap');
        
        /* 전체 화이트/소프트 그레이 베이스의 묵직한 네이비 정장 수트 컨셉 */
        html, body, [data-testid="stAppViewContainer"] {
            background-color: #F8FAFC;
            font-family: 'Inter', 'Noto Sans KR', sans-serif;
            color: #1E293B;
        }
        
        /* 헤더 배경 영역 (클래식 네이비 배너) */
        .executive-header {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
            border-bottom: 4px solid #10B981; /* 민트 포인트 라인 */
            padding: 2.2rem 2rem;
            margin-bottom: 2rem;
            border-radius: 12px;
            box-shadow: 0 4px 20px rgba(15, 23, 42, 0.08);
            text-align: center;
        }
        
        .main-title {
            color: #FFFFFF;
            font-size: 2.4rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            margin-bottom: 0.4rem;
        }
        
        .sub-title {
            color: #94A3B8;
            font-size: 1.05rem;
            font-weight: 400;
        }
        
        /* C-Level 전용 간결하고 단정한 KPI 가로 카드 컨테이너 */
        .kpi-card {
            background-color: #FFFFFF;
            border-left: 5px solid #10B981; /* 민트 보더 포인트 */
            border-top: 1px solid #E2E8F0;
            border-right: 1px solid #E2E8F0;
            border-bottom: 1px solid #E2E8F0;
            border-radius: 8px;
            padding: 1.25rem;
            text-align: left;
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        
        .kpi-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(16, 185, 129, 0.12);
        }
        
        .kpi-title {
            color: #64748B;
            font-size: 0.85rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            margin-bottom: 0.3rem;
        }
        
        .kpi-value {
            color: #0F172A; /* 딥 네이비 */
            font-size: 1.95rem;
            font-weight: 800;
            line-height: 1.1;
        }
        
        .kpi-value span {
            color: #10B981; /* 민트 */
            font-size: 1.1rem;
            font-weight: 600;
            margin-left: 0.2rem;
        }
        
        .kpi-desc {
            color: #94A3B8;
            font-size: 0.75rem;
            margin-top: 0.3rem;
        }
        
        /* 깔끔한 백색 섹션 패널 */
        .section-panel {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.02);
        }
        
        .section-header {
            color: #0F172A;
            font-size: 1.15rem;
            font-weight: 700;
            border-bottom: 2px solid #F1F5F9;
            padding-bottom: 0.6rem;
            margin-bottom: 1.2rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }
        
        .section-header::before {
            content: "";
            display: inline-block;
            width: 4px;
            height: 16px;
            background-color: #10B981; /* 민트 인디케이터 */
            border-radius: 2px;
        }
        
        /* 사이드바 스타일 커스텀 */
        [data-testid="stSidebar"] {
            background-color: #0F172A;
            color: #FFFFFF;
        }
        
        [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3, [data-testid="stSidebar"] p {
            color: #FFFFFF !important;
        }
        
        [data-testid="stSidebar"] label {
            color: #E2E8F0 !important;
            font-weight: 500;
        }
    </style>
""", unsafe_allow_html=True)

def load_and_merge_data():
    xlsx_path = "data/processed/ocr_cleaned_dataset.xlsx"
    gt_csv_path = "data/source_structured/ground_truth_multimodal_240.csv"
    raw_csv_path = "data/ocr/ocr_extracted_raw.csv"
    
    # 1. 정제 데이터 로드 (sheet_name 지정 필수)
    df_clean = pd.read_excel(xlsx_path, sheet_name="정제 완료 데이터셋")
    
    # 2. 정답 메타데이터 로드
    df_gt = pd.read_csv(gt_csv_path, encoding="utf-8-sig")
    df_gt = df_gt.rename(columns={"record_id": "Record ID"})
    
    # 3. 원시 OCR 데이터 로드
    df_raw = pd.read_csv(raw_csv_path, encoding="utf-8-sig")
    df_raw = df_raw.rename(columns={"record_id": "Record ID"})
    
    # 공백 소거 정합
    df_clean["Record ID"] = df_clean["Record ID"].astype(str).str.strip()
    df_gt["Record ID"] = df_gt["Record ID"].astype(str).str.strip()
    df_raw["Record ID"] = df_raw["Record ID"].astype(str).str.strip()
    
    # 다차원 머지 조인 (정밀 성공률 분석 목적)
    df_merged = pd.merge(df_clean, df_gt[["Record ID", "is_low_resolution", "has_noise"]], on="Record ID", how="left")
    df_merged = pd.merge(df_merged, df_raw[["Record ID", "error_message"]], on="Record ID", how="left")
    
    # [한글 깨짐 수선] macOS NFD 방식의 자소 분리 텍스트를 완성형 NFC 표준으로 자동 복구
    import unicodedata
    def clean_nfc(val):
        if isinstance(val, str):
            return unicodedata.normalize('NFC', val)
        return val
        
    for col in df_merged.columns:
        if df_merged[col].dtype == 'object':
            df_merged[col] = df_merged[col].apply(clean_nfc)
            
    return df_merged


def main():
    # 데이터 로딩 방어막
    try:
        df = load_and_merge_data()
    except Exception as e:
        st.error(f"데이터 파일 로딩 실패: {e}")
        st.info("정제 파이프라인(clean_ocr_dataset.py)을 가동한 뒤 대시보드를 실행해 주십시오.")
        return
        
    # 부서/상호 고유값 목록 추출 (필터용)
    unique_depts = sorted(df["정제된 상호/부서"].dropna().unique())
    
    # --------------------------------------------------------------------
    # 💼 임원 보고용 사이드바 콘트롤 패널 (문서 유형, 부서 다중 필터)
    # --------------------------------------------------------------------
    with st.sidebar:
        st.markdown("<div style='text-align: center; padding: 1.5rem 0 0.5rem 0;'><h2 style='color:#10B981; margin:0;'>💼 C-Level Report</h2><p style='color:#94A3B8; font-size:0.85rem;'>OCR KPI 통제 콘솔</p></div>", unsafe_allow_html=True)
        st.write("---")
        
        st.markdown("### 🏢 데이터 통제 필터")
        
        # 1. 문서 구분 선택 필터
        doc_types = st.multiselect(
            "문서 구분 (다중선택)", 
            options=["영수증", "설문지"], 
            default=["영수증", "설문지"]
        )
        
        # 2. 부서 및 상호 선택 필터
        selected_depts = st.multiselect(
            "평가 부서 / 상호 (다중선택)", 
            options=unique_depts, 
            default=unique_depts
        )
        
        st.write("---")
        st.markdown("### 📈 보고서 지표 정의")
        st.caption("• **OCR 성공률**: 런타임 오류나 이미지 훼손에 의한 판독 불가 건을 제외한 완전 가동 확률.")
        st.caption("• **보완율(%)**: 원본 유실 값을 OpenCV 복원 기술 및 부서 평균 매핑으로 정제 이식한 보완 성적.")
        
    # 임원용 네이비 메인 헤더 배너 탑재
    st.markdown("""
        <div class='executive-header'>
            <div class='main-title'>멀티모달 OCR 분석 대시보드</div>
            <div class='sub-title'>Multi-modal OCR Technology Performance & Data Quality Imputation Executive Report</div>
        </div>
    """, unsafe_allow_html=True)
    
    # 사이드바 필터 조건부 데이터 프레임 필터링
    df_filtered = df[
        (df["문서 구분"].isin(doc_types)) &
        (df["정제된 상호/부서"].isin(selected_depts))
    ]
    
    if df_filtered.empty:
        st.warning("경고: 선택하신 필터 조건에 부합하는 분석 데이터가 존재하지 않습니다. 필터 설정을 다시 조정해 주십시오.")
        return
        
    # --------------------------------------------------------------------
    # 📊 1. C-Level용 KPI 카드 4대 영역 가로 배치 (Columns 4)
    # --------------------------------------------------------------------
    total_count = df_filtered.shape[0]
    
    # OCR 성공 비율 계산
    raw_error_count = df_filtered["error_message"].notna() & (df_filtered["error_message"].astype(str).str.strip() != "")
    success_count = total_count - raw_error_count.sum()
    ocr_success_rate = (success_count / total_count) if total_count > 0 else 0.0
    
    # 결측치 보강 수 통산
    imputed_date_cnt = df_filtered["날짜 보완 여부"].astype(str).str.contains("보완").sum()
    imputed_amt_cnt = df_filtered["금액 보완 여부"].astype(str).str.contains("보완").sum()
    imputed_scr_cnt = df_filtered["점수 보간 여부"].astype(str).str.contains("보완").sum()
    imputed_note_cnt = df_filtered["메모 보완 여부"].astype(str).str.contains("보완").sum()
    total_imputations = imputed_date_cnt + imputed_amt_cnt + imputed_scr_cnt + imputed_note_cnt
    
    # 전체 대비 정밀 보완율 계산
    imputation_ratio = (total_imputations / (total_count * 4)) if total_count > 0 else 0.0
    
    # 문자 추출 정합도 평균 신뢰율 (Confidence)
    avg_confidence = df_filtered["추출 신뢰도"].mean() if total_count > 0 else 0.0
    
    kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
    
    with kpi_col1:
        st.markdown(f"""
            <div class='kpi-card'>
                <div class='kpi-title'>총 분석 문서량</div>
                <div class='kpi-value'>{total_count:,}<span>장</span></div>
                <div class='kpi-desc'>스캔 및 정제 일괄 수행 규모</div>
            </div>
        """, unsafe_allow_html=True)
        
    with kpi_col2:
        st.markdown(f"""
            <div class='kpi-card'>
                <div class='kpi-title'>최종 OCR 성공률</div>
                <div class='kpi-value'>{ocr_success_rate*100:.1f}<span>%</span></div>
                <div class='kpi-desc'>컴퓨터 비전 전처리 적용 보장률</div>
            </div>
        """, unsafe_allow_html=True)
        
    with kpi_col3:
        st.markdown(f"""
            <div class='kpi-card'>
                <div class='kpi-title'>지능형 결측치 보완</div>
                <div class='kpi-value'>{total_imputations:,}<span>건</span></div>
                <div class='kpi-desc'>정량 데이터 품질 보완 정제율 ({imputation_ratio*100:.1f}%)</div>
            </div>
        """, unsafe_allow_html=True)
        
    with kpi_col4:
        st.markdown(f"""
            <div class='kpi-card'>
                <div class='kpi-title'>평균 문자 인식 신뢰도</div>
                <div class='kpi-value'>{avg_confidence*100:.2f}<span>%</span></div>
                <div class='kpi-desc'>Character Confidence Score</div>
            </div>
        """, unsafe_allow_html=True)
        
    st.write("")
    
    # --------------------------------------------------------------------
    # 📈 2. 보고용 메인 그래픽 차트 (차분한 네이비/민트 계열의 Plotly 테마 적용)
    # --------------------------------------------------------------------
    chart_col1, chart_col2 = st.columns(2)
    
    # 차트용 공용 팔레트 정의 (네이비와 민트 포인트)
    navy_mint_palette = ["#0F172A", "#1E293B", "#10B981", "#34D399", "#A7F3D0", "#3B82F6"]
    
    with chart_col1:
        st.markdown("<div class='section-panel'>", unsafe_allow_html=True)
        st.markdown("<div class='section-header'>영수증 카테고리(상호)별 누적 지출 금액 배분</div>", unsafe_allow_html=True)
        
        df_receipt = df_filtered[df_filtered["문서 구분"] == "영수증"]
        if df_receipt.empty:
            st.info("선택된 필터 범위 내에 영수증 형태의 분석 대상이 존재하지 않습니다.")
        else:
            # 금액 숫자로 강제 치환
            df_receipt["numeric_amount"] = pd.to_numeric(df_receipt["정제된 금액"], errors="coerce").fillna(0)
            df_grouped_amt = df_receipt.groupby("정제된 상호/부서")["numeric_amount"].sum().reset_index()
            df_grouped_amt = df_grouped_amt[df_grouped_amt["numeric_amount"] > 0]
            
            if df_grouped_amt.empty:
                st.caption("금액이 표기된 영수증이 존재하지 않습니다.")
            else:
                fig_pie = px.pie(
                    df_grouped_amt,
                    names="정제된 상호/부서",
                    values="numeric_amount",
                    hole=0.4,
                    color_discrete_sequence=navy_mint_palette
                )
                fig_pie.update_traces(
                    textposition='inside',
                    textinfo='percent+label',
                    marker=dict(line=dict(color='#FFFFFF', width=1.5))
                )
                fig_pie.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#1E293B', family='Inter'),
                    legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
                    margin=dict(t=5, b=5, l=10, r=10),
                    height=320
                )
                st.plotly_chart(fig_pie, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
    with chart_col2:
        st.markdown("<div class='section-panel'>", unsafe_allow_html=True)
        st.markdown("<div class='section-header'>설문 평가자 부서별 평균 수강생 만족도 (점)</div>", unsafe_allow_html=True)
        
        df_survey = df_filtered[df_filtered["문서 구분"] == "설문지"]
        if df_survey.empty:
            st.info("선택된 필터 범위 내에 설문지 형태의 분석 대상이 존재하지 않습니다.")
        else:
            # 설문 만족도 파싱
            def parse_satisfaction(score_str):
                if not isinstance(score_str, str):
                    return None
                try:
                    d = json.loads(score_str)
                    return float(d.get("satisfaction", 4.0))
                except Exception:
                    return 4.0
                    
            df_survey["satisfaction"] = df_survey["정제된 설문점수"].apply(parse_satisfaction)
            df_survey_grouped = df_survey.groupby("정제된 상호/부서")["satisfaction"].mean().reset_index()
            
            fig_bar = px.bar(
                df_survey_grouped,
                x="정제된 상호/부서",
                y="satisfaction",
                labels={"satisfaction": "평균 만족도", "정제된 상호/부서": "부서명"},
                color_discrete_sequence=["#10B981"] # 품격 있는 단색 민트
            )
            fig_bar.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#1E293B', family='Inter'),
                xaxis=dict(showgrid=False, title=""),
                yaxis=dict(showgrid=True, gridcolor='#E2E8F0', range=[0, 5.2]),
                margin=dict(t=10, b=10, l=10, r=10),
                height=320
            )
            fig_bar.update_traces(marker_line_color='#0F172A', marker_line_width=1, opacity=0.85)
            st.plotly_chart(fig_bar, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
    # --------------------------------------------------------------------
    # 📊 3. 이미지 해상도 유형별 성공 비교
    # --------------------------------------------------------------------
    st.markdown("<div class='section-panel'>", unsafe_allow_html=True)
    st.markdown("<div class='section-header'>이미지 원본 상태(해상도)에 따른 원시 OCR 판독 결과 대조</div>", unsafe_allow_html=True)
    
    # 저해상도 vs 일반 이너 성공 통계
    df_filtered["res_type"] = df_filtered["is_low_resolution"].apply(
        lambda x: "저해상도 문서 (Low-Res)" if str(x).lower() == 'true' else "표준 문서 (Standard-Res)"
    )
    df_filtered["raw_err"] = df_filtered["error_message"].notna() & (df_filtered["error_message"].astype(str).str.strip() != "")
    
    df_res_grouped = df_filtered.groupby("res_type").agg(
        total=("Record ID", "count"),
        failed=("raw_err", "sum")
    ).reset_index()
    df_res_grouped["success_rate"] = ((df_res_grouped["total"] - df_res_grouped["failed"]) / df_res_grouped["total"]) * 100
    
    fig_res = px.bar(
        df_res_grouped,
        y="res_type",
        x="success_rate",
        text=df_res_grouped["success_rate"].apply(lambda x: f"  {x:.1f}% 성공률"),
        orientation='h',
        color="res_type",
        color_discrete_map={
            "저해상도 문서 (Low-Res)": "#34D399", # 연한 민트
            "표준 문서 (Standard-Res)": "#0F172A" # 클래식 네이비
        }
    )
    fig_res.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#1E293B', family='Inter'),
        showlegend=False,
        xaxis=dict(showgrid=True, gridcolor='#E2E8F0', range=[0, 115], title="원천 인식 가독률 (%)"),
        yaxis=dict(showgrid=False, title=""),
        margin=dict(t=15, b=10, l=10, r=10),
        height=180
    )
    fig_res.update_traces(textposition='outside', cliponaxis=False)
    st.plotly_chart(fig_res, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)
    
    # --------------------------------------------------------------------
    # ⚠️ 4. 표 길이 가시성을 배려한 필터 검수 목록 테이블 (C-Level 배려 높이 제한)
    # --------------------------------------------------------------------
    st.markdown("<div class='section-panel'>", unsafe_allow_html=True)
    st.markdown("<div class='section-header'>품질 에러 탐지 및 '확인필요' 검수 대상 대조 리스트</div>", unsafe_allow_html=True)
    
    # 에러가 있거나 수기메모가 확인필요로 대체된 필터링 데이터
    df_failed = df_filtered[
        (df_filtered["error_message"].notna() & (df_filtered["error_message"].astype(str).str.strip() != "")) |
        (df_filtered["정제된 수기메모"] == "확인필요")
    ]
    
    view_cols = ["Record ID", "문서 구분", "정제된 날짜", "정제된 상호/부서", "정제된 금액", "정제된 수기메모", "추출 신뢰도", "error_message"]
    
    if df_failed.empty:
        st.success("🎉 무결성 통과: 필터 범위 내에서 탐지된 판독 오류 또는 '확인필요' 결측 대체 건이 0건입니다.")
    else:
        df_failed_view = df_failed[view_cols].rename(columns={"error_message": "원천 OCR 예외 사유"})
        df_failed_view["추출 신뢰도"] = df_failed_view["추출 신뢰도"].apply(lambda x: f"{float(x)*100:.1f}%")
        
        # 표가 너무 길어지지 않도록 height=250으로 제한 및 고해상도 가독성 제공
        st.dataframe(
            df_failed_view,
            use_container_width=True,
            height=250, # 간결한 화면 가시성 확보를 위한 세로 높이 제한
            column_config={
                "Record ID": st.column_config.Column(width="medium"),
                "정제된 수기메모": st.column_config.TextColumn("정제된 수기메모", help="누락 보완 정제된 메모")
            }
        )
        st.caption(f"※ 필터 분석 대상 {total_count}건 중 보강이 수행되어 즉시 현업 재검수가 추천되는 샘플은 총 {df_failed_view.shape[0]}건입니다.")
    st.markdown("</div>", unsafe_allow_html=True)

if __name__ == "__main__":
    main()
