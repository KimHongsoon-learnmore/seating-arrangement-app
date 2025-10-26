네, v1.1 계획안을 기반으로 GitHub Copilot이 이해하고 코드를 생성하기 용이하도록 상세 명세서를 작성했습니다.
이 명세서를 specification.md 파일로 저장하고 VSCode에서 열어둔 뒤, 각 파일(app.py, utils/seating_algorithm.py 등)을 생성하며 Copilot에게 "specification.md 파일을 참조하여 [함수명]을 구현해줘" 또는 "specification.md의 app.py 명세를 기반으로 UI를 구성해줘"와 같이 요청하면 개발 효율을 높일 수 있습니다.

자리배치 Streamlit 앱 상세 명세서 (specification.md)


1. 개요

본 문서는 '자리배치 Streamlit 앱 개발 계획 (v1.1)'에 따라 GitHub Copilot을 활용한 개발을 위해 각 파일별 기능과 함수를 상세히 정의합니다.

2. 파일별 명세


requirements.txt


Plaintext


streamlit
pandas
openpyxl



README.md

프로젝트의 목적, 실행 방법, 주요 기능에 대해 기술합니다. (Copilot이 나중에 생성하도록 기본 골격만 잡습니다.)

Markdown


# 자리배치 Streamlit 앱

## 1. 프로젝트 개요
Streamlit을 활용한 인터랙티브 자리 배치 애플리케이션.

## 2. 주요 기능
- 학생 명단 관리 (저장/불러오기)
- 인터랙티브 좌석 설정 (비활성화, 사전 지정)
- 자동 자리 배치 (랜덤, 자리 띄우기)
- 엑셀 파일 내보내기

## 3. 실행 방법
```bash
pip install -r requirements.txt
streamlit run app.py





---

### `utils/data_manager.py`

`st.session_state`의 데이터를 파일(JSON)로 저장하고 불러오는 로직을 담당합니다.

```python
import json
from typing import List, Dict, Any
import io

# 명세:
# st.session_state에 저장된 핵심 데이터를 JSON 문자열로 변환합니다.
# st.download_button에서 사용됩니다.
def create_save_data(
    roster: List[str], 
    pre_assigned: Dict[int, str], 
    disabled_seats: List[int],
    rows: int,
    cols: int
) -> str:
    """
    현재 앱 상태(명단, 설정)를 JSON 문자열로 직렬화합니다.
    - 입력: 세션 상태의 주요 데이터
    - 반환: JSON 형식의 문자열
    """
    save_dict = {
        "roster": roster,
        "pre_assigned": pre_assigned,
        "disabled_seats": disabled_seats,
        "layout": {"rows": rows, "cols": cols}
    }
    return json.dumps(save_dict, ensure_ascii=False, indent=2)

# 명세:
# st.file_uploader로 업로드된 파일(UploadedFile 객체)을 파싱합니다.
# 파싱한 데이터로 st.session_state를 업데이트할 수 있도록 딕셔너리를 반환합니다.
def load_data_from_file(uploaded_file: io.BytesIO) -> Dict[str, Any]:
    """
    업로드된 JSON 파일(BytesIO)을 읽어 딕셔너리로 파싱합니다.
    - 입력: st.file_uploader로 받은 파일 객체
    - 반환: 앱 상태 데이터가 담긴 딕셔너리
    - 예외 처리: 유효하지 않은 JSON 파일이나 필수 키가 없는 경우 예외 발생
    """
    data = json.load(uploaded_file)
    
    # 필수 키 검증
    if not all(k in data for k in ["roster", "pre_assigned", "disabled_seats", "layout"]):
        raise ValueError("필수 키가 누락된 파일입니다.")
        
    return data



utils/excel_export.py

배치 결과를 Pandas DataFrame을 거쳐 엑셀 파일(bytes)로 변환합니다.

Python


import pandas as pd
import io
from typing import Dict, List

# 명세:
# 배치 결과(placement)와 배열 크기(rows, cols)를 받아 엑셀 파일(bytes)을 생성합니다.
# st.download_button의 data 아규먼트로 사용됩니다.
def generate_excel_bytes(placement: Dict[int, str], rows: int, cols: int) -> bytes:
    """
    자리 배치 결과를 엑셀 파일(bytes)로 변환합니다.
    - 입력: 배치 결과 딕셔너리, 가로/세로 크기
    - 반환: 엑셀 파일의 raw bytes
    """
    
    # 2D 리스트 초기화 (빈 좌석은 "" 처리)
    grid_data = [["" for _ in range(cols)] for _ in range(rows)]
    
    # placement 딕셔너리를 2D 리스트에 매핑
    for seat_index, student_name in placement.items():
        row = seat_index // cols
        col = seat_index % cols
        if row < rows and col < cols:
            grid_data[row][col] = student_name
            
    # Pandas DataFrame 생성
    # 교탁(앞쪽)이 0행이 되도록 인덱스 설정
    df = pd.DataFrame(grid_data)
    df.index = [f"{i+1}번째 줄" for i in range(rows)]
    df.columns = [f"{i+1}번째 분단" for i in range(cols)]

    # DataFrame을 Excel 바이트로 변환
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='자리배치도')
        
    return output.getvalue()



utils/seating_algorithm.py

핵심 자리 배치 알고리즘을 구현합니다.

Python


import random
from typing import List, Dict, Set

# 명세:
# 모든 입력값을 받아 최종 자리 배치 딕셔너리를 반환합니다.
# 1. 사전 지정 좌석을 먼저 배치합니다.
# 2. 배치할 학생 중 '자리 띄우기 대상'을 분리합니다.
# 3. 비활성화 좌석, 사전 지정 좌석을 제외한 '배치 가능 좌석' 리스트를 만듭니다.
# 4. '자리 띄우기 대상' 학생들을 먼저 배치하되, 인접 좌석(상하좌우)을 확인하여
#    다른 '자리 띄우기 대상' 학생이 없도록 배치합니다.
# 5. 나머지 학생들을 남은 '배치 가능 좌석'에 랜덤 배치합니다.
def generate_placement(
    roster: List[str], 
    pre_assigned: Dict[int, str], 
    disabled_seats: List[int], 
    keep_apart: List[str], 
    rows: int, 
    cols: int
) -> Dict[int, str]:
    """
    모든 조건을 고려하여 자리 배치를 생성합니다.
    - 입력: 학생 명단, 사전 지정, 비활성화, 띄우기 대상, 배열 크기
    - 반환: {좌석_인덱스: 학생명} 딕셔너리
    - 참고: 배치 불가능 등 엣지 케이스 발생 시 예외(Exception) 발생 가능
    """
    
    # 1. 최종 배치 맵 초기화 (사전 지정 좌석 반영)
    placement: Dict[int, str] = pre_assigned.copy()
    
    # 2. 배치할 학생 리스트 준비
    students_to_place = [s for s in roster if s not in placement.values()]
    
    # 3. 배치 가능 좌석 인덱스 리스트 준비
    total_seats = rows * cols
    occupied_seats: Set[int] = set(placement.keys()) | set(disabled_seats)
    available_seats: List[int] = [
        i for i in range(total_seats) if i not in occupied_seats
    ]
    
    # 학생 수 > 배치 가능 좌석 수 예외 처리
    if len(students_to_place) > len(available_seats):
        raise ValueError("배치할 학생 수보다 배치 가능한 좌석 수가 적습니다.")
        
    # 4. 학생 리스트 분리 및 셔플
    keep_apart_students = [s for s in students_to_place if s in keep_apart]
    other_students = [s for s in students_to_place if s not in keep_apart]
    
    random.shuffle(keep_apart_students)
    random.shuffle(other_students)
    random.shuffle(available_seats)
    
    # 5. '자리 띄우기 대상' 학생 배치 (핵심 로직)
    keep_apart_set = set(keep_apart) # 빠른 조회를 위해 Set 사용
    
    for student in keep_apart_students:
        placed = False
        for i in range(len(available_seats)):
            seat_index = available_seats[i]
            
            # 인접 좌석(상하좌우) 확인
            is_safe = True
            neighbors = get_neighbors(seat_index, rows, cols)
            
            for neighbor_idx in neighbors:
                if neighbor_idx in placement and placement[neighbor_idx] in keep_apart_set:
                    is_safe = False
                    break
            
            if is_safe:
                placement[seat_index] = student
                available_seats.pop(i) # 사용한 좌석 제거
                placed = True
                break
        
        if not placed:
            # 띄어 앉히기 실패 시, 남은 자리에 그냥 배치
            # (또는 더 엄격하게 예외 발생)
            seat_index = available_seats.pop(0)
            placement[seat_index] = student
            # st.warning(f"{student} 학생은 띄어 앉히기에 실패했습니다.") # app.py에서 처리
            
    # 6. 나머지 학생 랜덤 배치
    for student in other_students:
        seat_index = available_seats.pop(0)
        placement[seat_index] = student
        
    return placement

# 명세:
# 'generate_placement'에서 사용할 헬퍼 함수입니다.
# 특정 좌석 인덱스의 유효한 인접(상하좌우) 좌석 인덱스 리스트를 반환합니다.
def get_neighbors(seat_index: int, rows: int, cols: int) -> List[int]:
    """
    주어진 좌석의 상하좌우 인접 좌석 인덱스를 반환합니다.
    (배열 경계 고려)
    """
    neighbors = []
    row, col = seat_index // cols, seat_index % cols
    
    # 상
    if row > 0: neighbors.append(seat_index - cols)
    # 하
    if row < rows - 1: neighbors.append(seat_index + cols)
    # 좌
    if col > 0: neighbors.append(seat_index - 1)
    # 우
    if col < cols - 1: neighbors.append(seat_index + 1)
    
    return neighbors



app.py

Streamlit UI를 구성하고 상태를 관리하며 utils의 함수들을 호출합니다.

Python


import streamlit as st
import utils.data_manager as dm
import utils.excel_export as ee
import utils.seating_algorithm as sa
from typing import List, Dict, Any

# --- 1. 페이지 설정 및 세션 상태 초기화 ---
st.set_page_config(layout="wide", page_title="자리배치 프로그램")

# 세션 상태(session_state) 초기화
def init_session_state():
    defaults = {
        "roster": [],           # List[str]
        "placement": {},        # Dict[int, str]
        "pre_assigned": {},     # Dict[int, str]
        "disabled_seats": [],   # List[int]
        "keep_apart": [],       # List[str]
        "layout_rows": 6,
        "layout_cols": 6
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

init_session_state()

# --- 2. 콜백 함수 정의 (UI 인터랙션용) ---
# (인터랙티브 좌석 설정 UI)

def handle_roster_update():
    """st.text_area의 명단을 st.session_state.roster에 반영"""
    roster_text = st.session_state.get("roster_input_area", "")
    st.session_state.roster = [
        name.strip() for name in roster_text.split('\n') if name.strip()
    ]
    # 명단 변경 시 기존 배치 초기화
    st.session_state.placement = {}

def handle_file_load():
    """파일 업로드 시 세션 상태 복원"""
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
            st.success("데이터를 성공적으로 불러왔습니다.")
        except Exception as e:
            st.error(f"파일 로드 실패: {e}")

def handle_run_placement():
    """자리 배치 실행 버튼 클릭 시 알고리즘 호출"""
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
        st.success("자리 배치가 완료되었습니다.")
    except Exception as e:
        st.error(f"배치 실패: {e}")

# --- 3. 사이드바 UI ---
# (핵심 UI 컴포넌트 구현)
with st.sidebar:
    st.title("자리배치 설정")

    # 1. 명단 입력
    st.header("1. 학생 명단")
    st.text_area(
        "학생 이름을 한 줄에 한 명씩 입력하세요.",
        key="roster_input_area",
        on_change=handle_roster_update,
        height=250
    )
    st.button("명단 적용", on_click=handle_roster_update)
    
    # 2. 데이터 저장/불러오기
    st.header("2. 데이터 관리")
    st.file_uploader(
        "설정 불러오기 (.json)", 
        type="json", 
        key="file_uploader_key",
        on_change=handle_file_load
    )
    
    # 저장 버튼 데이터 생성
    save_data_json = dm.create_save_data(
        st.session_state.roster,
        st.session_state.pre_assigned,
        st.session_state.disabled_seats,
        st.session_state.layout_rows,
        st.session_state.layout_cols
    )
    st.download_button(
        label="현재 설정 저장하기 (.json)",
        data=save_data_json,
        file_name="seating_config.json",
        mime="application/json"
    )

    # 3. 배열 설정
    st.header("3. 책상 배열")
    c1, c2 = st.columns(2)
    st.session_state.layout_rows = c1.number_input("세로 줄 (행)", min_value=1, value=st.session_state.layout_rows)
    st.session_state.layout_cols = c2.number_input("가로 줄 (열)", min_value=1, value=st.session_state.layout_cols)

    # 4. 배치 설정
    st.header("4. 배치 알고리즘")
    st.session_state.keep_apart = st.multiselect(
        "자리 띄우기 대상",
        options=st.session_state.roster,
        default=st.session_state.keep_apart,
        help="선택된 학생들은 서로 인접(상하좌우)하지 않게 배치됩니다."
    )
    
    # 5. 실행
    st.header("5. 실행")
    st.button("🚀 자리 배치 실행!", type="primary", on_click=handle_run_placement)
    
    if st.session_state.placement:
        # 엑셀 다운로드 버튼
        excel_bytes = ee.generate_excel_bytes(
            st.session_state.placement,
            st.session_state.layout_rows,
            st.session_state.layout_cols
        )
        st.download_button(
            label="📊 엑셀로 다운로드",
            data=excel_bytes,
            file_name="seating_chart.xlsx"
        )

# --- 4. 메인 화면 UI (자리 배치 그리드) ---
# (동적 좌석 그리드 생성)

st.title("교실 자리 배치도")
st.info("각 좌석의 옵션을 변경하여 '사전 지정' 또는 '비활성화' 할 수 있습니다. 설정 후 사이드바에서 '자리 배치 실행'을 누르세요.")

# 보기 모드 전환
view_mode = st.radio(
    "보기 모드", 
    ["교사 기준 (배치도)", "학생 기준 (이름순)"], 
    horizontal=True
)

if view_mode == "교사 기준 (배치도)":
    st.header("칠판 (앞)")
    st.markdown("---")
    
    rows = st.session_state.layout_rows
    cols = st.session_state.layout_cols
    total_seats = rows * cols
    
    # 그리드 생성
    for i in range(rows):
        st_cols = st.columns(cols)
        for j in range(cols):
            seat_index = (i * cols) + j
            
            with st_cols[j]:
                with st.container(border=True):
                    # 현재 상태 파악
                    student_name = st.session_state.placement.get(seat_index)
                    is_disabled = seat_index in st.session_state.disabled_seats
                    pre_assigned_student = st.session_state.pre_assigned.get(seat_index)
                    
                    # 1. 좌석 상태 표시
                    if is_disabled:
                        st.markdown(f"**자리 {seat_index + 1}**\n(비활성화)")
                    elif pre_assigned_student:
                        st.markdown(f"**자리 {seat_index + 1}**\n(지정: {pre_assigned_student})")
                    elif student_name:
                        st.markdown(f"**자리 {seat_index + 1}**\n### {student_name}")
                    else:
                        st.markdown(f"**자리 {seat_index + 1}**\n(빈 자리)")
                    
                    # 2. 좌석 설정 UI (비활성화, 사전지정)
                    # (인터랙티브 좌석 설정 UI)
                    
                    # 비활성화 토글
                    if st.checkbox("비활성화", value=is_disabled, key=f"disable_{seat_index}"):
                        if not is_disabled:
                            st.session_state.disabled_seats.append(seat_index)
                            st.session_state.pre_assigned.pop(seat_index, None) # 비활성화 시 사전지정 해제
                    else:
                        if is_disabled:
                            st.session_state.disabled_seats.remove(seat_index)
                            
                    # 사전 지정 셀렉트박스
                    options = ["- (지정 안 함)"] + st.session_state.roster
                    current_pre_assign_index = 0
                    if pre_assigned_student in options:
                        current_pre_assign_index = options.index(pre_assigned_student)
                    
                    selected_student = st.selectbox(
                        "학생 지정",
                        options=options,
                        index=current_pre_assign_index,
                        key=f"pre_{seat_index}",
                        label_visibility="collapsed"
                    )
                    
                    if selected_student != "- (지정 안 함)":
                        st.session_state.pre_assigned[seat_index] = selected_student
                        st.session_state.disabled_seats.remove(seat_index) # 사전지정 시 비활성화 해제
                    else:
                        st.session_state.pre_assigned.pop(seat_index, None)

else: # 학생 기준 (이름순) 보기
    st.header("학생별 좌석 번호")
    
    if not st.session_state.placement:
        st.warning("먼저 자리 배치를 실행해주세요.")
    else:
        # 배치 결과를 학생 이름 기준으로 정렬
        placement_inverted = {student: seat for seat, student in st.session_state.placement.items()}
        
        c1, c2 = st.columns(2)
        col_count = 0
        
        # 전체 명단 기준으로 조회
        for student in sorted(st.session_state.roster):
            seat_number = placement_inverted.get(student)
            
            target_col = c1 if col_count % 2 == 0 else c2
            if seat_number is not None:
                target_col.markdown(f"- **{student}**: {seat_number + 1}번 자리")
            else:
                # 사전 지정 등으로 인해 명단에 있지만 배치되지 않은 경우
                target_col.markdown(f"- *{student}*: (배치되지 않음)*")
            col_count += 1


