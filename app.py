import streamlit as st
import utils.data_manager as dm
import utils.excel_export as ee
import utils.seating_algorithm as sa

# --- 1. 페이지 설정 및 세션 상태 초기화 ---
st.set_page_config(layout="wide", page_title="자리배치 프로그램")

# 세션 상태(session_state) 초기화
def init_session_state():
    """세션 상태 변수들을 초기화합니다."""
    defaults = {
        "roster": [],           # List[str] - 학생 명단
        "placement": {},        # Dict[int, str] - 배치 결과
        "pre_assigned": {},     # Dict[int, str] - 사전 지정 좌석
        "disabled_seats": [],   # List[int] - 비활성화 좌석
        "keep_apart": [],       # List[str] - 자리 띄우기 대상
        "layout_rows": 6,       # 세로 줄 수
        "layout_cols": 6        # 가로 줄 수
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

init_session_state()

# --- 2. 콜백 함수 정의 ---

def handle_roster_update():
    """명단 텍스트 영역의 내용을 session_state에 반영합니다."""
    roster_text = st.session_state.get("roster_input_area", "")
    st.session_state.roster = [
        name.strip() for name in roster_text.split('\n') if name.strip()
    ]
    # 명단 변경 시 기존 배치 초기화
    st.session_state.placement = {}

def handle_file_load():
    """업로드된 JSON 파일로 세션 상태를 복원합니다."""
    uploaded_file = st.session_state.get("file_uploader_key")
    if uploaded_file:
        try:
            data = dm.load_data_from_file(uploaded_file)
            st.session_state.roster = data.get("roster", [])
            st.session_state.pre_assigned = {int(k): v for k, v in data.get("pre_assigned", {}).items()}
            st.session_state.disabled_seats = data.get("disabled_seats", [])
            st.session_state.layout_rows = data.get("layout", {}).get("rows", 6)
            st.session_state.layout_cols = data.get("layout", {}).get("cols", 6)
            
            # 로드 성공 시 roster_input_area도 동기화
            st.session_state.roster_input_area = "\n".join(st.session_state.roster)
            st.success("✅ 데이터를 성공적으로 불러왔습니다.")
        except Exception as e:
            st.error(f"❌ 파일 로드 실패: {e}")

def handle_run_placement():
    """자리 배치 알고리즘을 실행합니다."""
    try:
        placement = sa.generate_placement(
            roster=st.session_state.roster,
            pre_assigned=st.session_state.pre_assigned,
            disabled_seats=st.session_state.disabled_seats,
            keep_apart=st.session_state.keep_apart,
            rows=st.session_state.layout_rows,
            cols=st.session_state.layout_cols
        )
        st.session_state.placement = placement
        st.success("✅ 자리 배치가 완료되었습니다!")
    except Exception as e:
        st.error(f"❌ 배치 실패: {e}")

# --- 3. 사이드바 UI ---

with st.sidebar:
    st.title("⚙️ 자리배치 설정")

    # 1. 명단 입력
    st.header("1️⃣ 학생 명단")
    
    # 초기값 설정
    if "roster_input_area" not in st.session_state:
        st.session_state.roster_input_area = "\n".join(st.session_state.roster)
    
    st.text_area(
        "학생 이름을 한 줄에 한 명씩 입력하세요.",
        key="roster_input_area",
        height=200,
        placeholder="홍길동\n김철수\n이영희\n..."
    )
    st.button("📝 명단 적용", on_click=handle_roster_update, use_container_width=True)
    
    if st.session_state.roster:
        st.info(f"현재 학생 수: **{len(st.session_state.roster)}명**")
    
    st.divider()
    
    # 2. 데이터 저장/불러오기
    st.header("2️⃣ 데이터 관리")
    
    st.file_uploader(
        "설정 불러오기 (.json)", 
        type="json", 
        key="file_uploader_key",
        on_change=handle_file_load
    )
    
    # 저장 버튼
    save_data_json = dm.create_save_data(
        st.session_state.roster,
        st.session_state.pre_assigned,
        st.session_state.disabled_seats,
        st.session_state.layout_rows,
        st.session_state.layout_cols
    )
    st.download_button(
        label="💾 현재 설정 저장하기",
        data=save_data_json,
        file_name="seating_config.json",
        mime="application/json",
        use_container_width=True
    )
    
    st.divider()

    # 3. 배열 설정
    st.header("3️⃣ 책상 배열")
    col1, col2 = st.columns(2)
    st.session_state.layout_rows = col1.number_input(
        "세로 줄 (행)", 
        min_value=1, 
        max_value=12,
        value=st.session_state.layout_rows
    )
    st.session_state.layout_cols = col2.number_input(
        "가로 줄 (열)", 
        min_value=1, 
        max_value=12,
        value=st.session_state.layout_cols
    )
    
    total_seats = st.session_state.layout_rows * st.session_state.layout_cols
    available_seats = total_seats - len(st.session_state.disabled_seats)
    st.info(f"총 좌석: **{total_seats}개** (사용 가능: **{available_seats}개**)")
    
    st.divider()

    # 4. 배치 설정
    st.header("4️⃣ 배치 알고리즘")
    st.session_state.keep_apart = st.multiselect(
        "자리 띄우기 대상",
        options=st.session_state.roster,
        default=st.session_state.keep_apart,
        help="선택된 학생들은 서로 인접(상하좌우)하지 않게 배치됩니다."
    )
    
    st.divider()
    
    # 5. 실행
    st.header("5️⃣ 실행")
    st.button(
        "🚀 자리 배치 실행!", 
        type="primary", 
        on_click=handle_run_placement,
        use_container_width=True
    )
    
    # 엑셀 다운로드 (배치 완료 후 표시)
    if st.session_state.placement:
        excel_bytes = ee.generate_excel_bytes(
            st.session_state.placement,
            st.session_state.layout_rows,
            st.session_state.layout_cols
        )
        st.download_button(
            label="📊 엑셀로 다운로드",
            data=excel_bytes,
            file_name="seating_chart.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

# --- 4. 메인 화면 UI ---

st.title("🪑 교실 자리 배치도")

# 보기 모드 선택
view_mode = st.radio(
    "보기 모드", 
    ["👨‍🏫 교사 기준 (배치도)", "👨‍🎓 학생 기준 (이름순)"], 
    horizontal=True
)

st.divider()

# --- 교사 기준 보기 (그리드) ---
if view_mode == "👨‍🏫 교사 기준 (배치도)":
    st.info("💡 각 좌석을 클릭하여 '비활성화' 또는 '학생 지정'을 설정할 수 있습니다.")
    
    st.markdown("### 📐 칠판 (앞)")
    st.markdown("---")
    
    rows = st.session_state.layout_rows
    cols = st.session_state.layout_cols
    
    # 좌석 그리드 생성
    for i in range(rows):
        st_cols = st.columns(cols)
        for j in range(cols):
            seat_index = (i * cols) + j
            
            with st_cols[j]:
                with st.container(border=True):
                    # 현재 좌석 상태 파악
                    student_name = st.session_state.placement.get(seat_index)
                    is_disabled = seat_index in st.session_state.disabled_seats
                    pre_assigned_student = st.session_state.pre_assigned.get(seat_index)
                    
                    # 좌석 상태 표시
                    if is_disabled:
                        st.markdown(f"**🚫 자리 {seat_index + 1}**")
                        st.caption("(비활성화)")
                    elif pre_assigned_student:
                        st.markdown(f"**📌 자리 {seat_index + 1}**")
                        st.markdown(f"### {pre_assigned_student}")
                        st.caption("(사전지정)")
                    elif student_name:
                        st.markdown(f"**자리 {seat_index + 1}**")
                        st.markdown(f"### {student_name}")
                    else:
                        st.markdown(f"**자리 {seat_index + 1}**")
                        st.caption("(빈 자리)")
                    
                    # 좌석 설정 컨트롤
                    st.markdown("---")
                    
                    # 비활성화 체크박스
                    disabled_changed = st.checkbox(
                        "🚫 비활성화", 
                        value=is_disabled, 
                        key=f"disable_{seat_index}"
                    )
                    
                    if disabled_changed and not is_disabled:
                        st.session_state.disabled_seats.append(seat_index)
                        st.session_state.pre_assigned.pop(seat_index, None)
                        st.rerun()
                    elif not disabled_changed and is_disabled:
                        st.session_state.disabled_seats.remove(seat_index)
                        st.rerun()
                    
                    # 학생 지정 셀렉트박스
                    options = ["(지정 안 함)"] + st.session_state.roster
                    current_index = 0
                    if pre_assigned_student and pre_assigned_student in options:
                        current_index = options.index(pre_assigned_student)
                    
                    selected_student = st.selectbox(
                        "학생 지정",
                        options=options,
                        index=current_index,
                        key=f"pre_{seat_index}",
                        disabled=is_disabled,
                        label_visibility="collapsed"
                    )
                    
                    # 선택 변경 처리
                    if selected_student != "(지정 안 함)":
                        if st.session_state.pre_assigned.get(seat_index) != selected_student:
                            st.session_state.pre_assigned[seat_index] = selected_student
                            if seat_index in st.session_state.disabled_seats:
                                st.session_state.disabled_seats.remove(seat_index)
                            st.rerun()
                    else:
                        if seat_index in st.session_state.pre_assigned:
                            st.session_state.pre_assigned.pop(seat_index)
                            st.rerun()

# --- 학생 기준 보기 (이름순 리스트) ---
else:
    st.markdown("### 📋 학생별 좌석 번호")
    
    if not st.session_state.placement:
        st.warning("⚠️ 먼저 자리 배치를 실행해주세요.")
    else:
        # 배치 결과를 학생 이름 기준으로 정렬
        placement_inverted = {
            student: seat for seat, student in st.session_state.placement.items()
        }
        
        # 2컬럼으로 표시
        col1, col2 = st.columns(2)
        sorted_roster = sorted(st.session_state.roster)
        
        for idx, student in enumerate(sorted_roster):
            seat_number = placement_inverted.get(student)
            target_col = col1 if idx % 2 == 0 else col2
            
            if seat_number is not None:
                target_col.markdown(f"✅ **{student}**: 자리 {seat_number + 1}번")
            else:
                target_col.markdown(f"⚠️ *{student}*: (배치되지 않음)")

st.divider()
st.caption("Made with ❤️ using Streamlit | v1.0")
