import random
from typing import List, Dict, Set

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
    
    Args:
        roster: 학생 명단 리스트
        pre_assigned: 사전 지정 좌석 딕셔너리 {좌석_인덱스: 학생명}
        disabled_seats: 비활성화 좌석 인덱스 리스트
        keep_apart: 자리 띄우기 대상 학생 리스트
        rows: 교실 세로 줄 수
        cols: 교실 가로 줄 수
    
    Returns:
        {좌석_인덱스: 학생명} 딕셔너리
    
    Raises:
        ValueError: 배치 불가능한 경우 예외 발생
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
    keep_apart_set = set(keep_apart)  # 빠른 조회를 위해 Set 사용
    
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
                available_seats.pop(i)  # 사용한 좌석 제거
                placed = True
                break
        
        if not placed:
            # 띄어 앉히기 실패 시, 남은 자리에 그냥 배치
            if available_seats:
                seat_index = available_seats.pop(0)
                placement[seat_index] = student
            # 경고는 app.py에서 처리하도록 함
            
    # 6. 나머지 학생 랜덤 배치
    for student in other_students:
        if available_seats:
            seat_index = available_seats.pop(0)
            placement[seat_index] = student
        
    return placement


def get_neighbors(seat_index: int, rows: int, cols: int) -> List[int]:
    """
    주어진 좌석의 상하좌우 인접 좌석 인덱스를 반환합니다.
    (배열 경계 고려)
    
    Args:
        seat_index: 좌석 인덱스
        rows: 교실 세로 줄 수
        cols: 교실 가로 줄 수
    
    Returns:
        인접 좌석 인덱스 리스트
    """
    neighbors = []
    row, col = seat_index // cols, seat_index % cols
    
    # 상
    if row > 0: 
        neighbors.append(seat_index - cols)
    # 하
    if row < rows - 1: 
        neighbors.append(seat_index + cols)
    # 좌
    if col > 0: 
        neighbors.append(seat_index - 1)
    # 우
    if col < cols - 1: 
        neighbors.append(seat_index + 1)
    
    return neighbors
