import json
from typing import List, Dict, Any
import io

def create_save_data(
    roster: List[str], 
    pre_assigned: Dict[int, str], 
    disabled_seats: List[int],
    rows: int,
    cols: int
) -> str:
    """
    현재 앱 상태(명단, 설정)를 JSON 문자열로 직렬화합니다.
    
    Args:
        roster: 학생 명단 리스트
        pre_assigned: 사전 지정된 좌석 딕셔너리 {좌석_인덱스: 학생명}
        disabled_seats: 비활성화된 좌석 인덱스 리스트
        rows: 교실 세로 줄 수
        cols: 교실 가로 줄 수
    
    Returns:
        JSON 형식의 문자열
    """
    save_dict = {
        "roster": roster,
        "pre_assigned": pre_assigned,
        "disabled_seats": disabled_seats,
        "layout": {"rows": rows, "cols": cols}
    }
    return json.dumps(save_dict, ensure_ascii=False, indent=2)


def load_data_from_file(uploaded_file: io.BytesIO) -> Dict[str, Any]:
    """
    업로드된 JSON 파일(BytesIO)을 읽어 딕셔너리로 파싱합니다.
    
    Args:
        uploaded_file: st.file_uploader로 받은 파일 객체
    
    Returns:
        앱 상태 데이터가 담긴 딕셔너리
        {
            "roster": List[str],
            "pre_assigned": Dict[int, str],
            "disabled_seats": List[int],
            "layout": {"rows": int, "cols": int}
        }
    
    Raises:
        ValueError: 필수 키가 누락된 경우
        json.JSONDecodeError: 유효하지 않은 JSON 파일인 경우
    """
    try:
        data = json.load(uploaded_file)
    except json.JSONDecodeError as e:
        raise ValueError(f"유효하지 않은 JSON 파일입니다: {str(e)}")
    
    # 필수 키 검증
    required_keys = ["roster", "pre_assigned", "disabled_seats", "layout"]
    missing_keys = [key for key in required_keys if key not in data]
    
    if missing_keys:
        raise ValueError(f"필수 키가 누락되었습니다: {', '.join(missing_keys)}")
    
    # layout 내부 키 검증
    if "rows" not in data["layout"] or "cols" not in data["layout"]:
        raise ValueError("layout에 'rows'와 'cols' 키가 필요합니다.")
    
    return data
