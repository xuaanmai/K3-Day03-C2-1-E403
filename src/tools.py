"""
🛠️ TOOL REGISTRY & SCHEMAS — Cupid Agent (Role 2: Tool Engineer)
Đề tài: Cupid Agent – Trợ lý ghép đôi và phân tích độ tương thích

Các tool trong file này là DETERMINISTIC:
  - Cùng input → cùng output
  - Không gọi LLM, không có side effect ghi dữ liệu
  - Mọi lỗi nghiệp vụ đều trả về chuỗi JSON thông báo lỗi, KHÔNG crash

Tool Contract (8 câu hỏi chuẩn) được ghi đầy đủ trong docstring mỗi hàm.
"""

import json
import math

# ============================================================
# 📦 DỮ LIỆU GIẢ LẬP (Fake Dataset)
# ============================================================
# Quy ước:
#   - Tất cả hồ sơ là dữ liệu giả lập, KHÔNG có thông tin thật
#   - Chỉ đưa người từ 18 tuổi trở lên
#   - Không lưu số điện thoại, địa chỉ nhà, vị trí chính xác
#   - profile_visible: false → không xuất hiện trong kết quả tìm kiếm

_PROFILES = {
    "U001": {
        "user_id": "U001",
        "display_name": "An",
        "age": 22,
        "city": "Hà Nội",
        "interests": ["đọc sách", "cà phê", "chụp ảnh"],
        "relationship_goal": "nghiêm túc",
        "lifestyle": ["không hút thuốc", "thích hoạt động nhẹ"],
        "preferred_age_range": [20, 27],
        "profile_visible": True,
        # Toạ độ ẩn dùng để tính khoảng cách (km từ trung tâm Hà Nội)
        "_location_km": 0,
    },
    "U002": {
        "user_id": "U002",
        "display_name": "Bảo",
        "age": 24,
        "city": "Hà Nội",
        "interests": ["đọc sách", "cà phê", "du lịch"],
        "relationship_goal": "nghiêm túc",
        "lifestyle": ["không hút thuốc", "thích hoạt động ngoài trời"],
        "preferred_age_range": [20, 28],
        "profile_visible": True,
        "_location_km": 3,
    },
    "U003": {
        "user_id": "U003",
        "display_name": "Chi",
        "age": 21,
        "city": "Hà Nội",
        "interests": ["nấu ăn", "phim ảnh", "cà phê"],
        "relationship_goal": "kết bạn",
        "lifestyle": ["không hút thuốc", "thích ở nhà"],
        "preferred_age_range": [20, 25],
        "profile_visible": True,
        "_location_km": 8,
    },
    "U004": {
        "user_id": "U004",
        "display_name": "Duy",
        "age": 26,
        "city": "Hà Nội",
        "interests": ["thể thao", "du lịch", "chụp ảnh"],
        "relationship_goal": "nghiêm túc",
        "lifestyle": ["tập gym", "thích hoạt động ngoài trời"],
        "preferred_age_range": [21, 29],
        "profile_visible": True,
        "_location_km": 15,
    },
    "U005": {
        "user_id": "U005",
        "display_name": "Emilia",
        "age": 23,
        "city": "Hà Nội",
        "interests": ["đọc sách", "âm nhạc", "cà phê"],
        "relationship_goal": "nghiêm túc",
        "lifestyle": ["không hút thuốc", "thích hoạt động nhẹ"],
        "preferred_age_range": [21, 28],
        "profile_visible": True,
        "_location_km": 5,
    },
    "U006": {
        "user_id": "U006",
        "display_name": "Phong",
        "age": 28,
        "city": "Hà Nội",
        "interests": ["gaming", "phim ảnh", "nấu ăn"],
        "relationship_goal": "vui vẻ",
        "lifestyle": ["hút thuốc", "thích ở nhà"],
        "preferred_age_range": [20, 30],
        "profile_visible": True,
        "_location_km": 7,
    },
    "U007": {
        "user_id": "U007",
        "display_name": "Giang",
        "age": 20,
        "city": "Hà Nội",
        "interests": ["đọc sách", "cà phê", "vẽ tranh"],
        "relationship_goal": "nghiêm túc",
        "lifestyle": ["không hút thuốc", "thích hoạt động nhẹ"],
        "preferred_age_range": [20, 26],
        "profile_visible": False,   # Hồ sơ ẩn — không xuất hiện trong tìm kiếm
        "_location_km": 2,
    },
    "U008": {
        "user_id": "U008",
        "display_name": "Huy",
        "age": 25,
        "city": "Hà Nội",
        "interests": ["âm nhạc", "du lịch", "thể thao"],
        "relationship_goal": "nghiêm túc",
        "lifestyle": ["không hút thuốc", "thích hoạt động ngoài trời"],
        "preferred_age_range": [20, 28],
        "profile_visible": True,
        "_location_km": 12,
    },
}


# ============================================================
# 🔧 HELPER NỘI BỘ (không phải tool)
# ============================================================

def _get_visible_profile(user_id: str):
    """
    Trả về dict hồ sơ nếu tồn tại và đang public.
    Trả về None nếu không tồn tại hoặc ẩn.
    Không raise Exception.
    """
    return _PROFILES.get(user_id)


def _err(code: str, message: str) -> str:
    """Tạo chuỗi JSON báo lỗi chuẩn để Agent đọc."""
    return json.dumps({"status": "error", "error_code": code, "message": message}, ensure_ascii=False)


def _compute_compatibility_score(p1: dict, p2: dict) -> dict:
    """
    Tính điểm tương thích theo công thức cố định (deterministic).

    Công thức trọng số (tổng 100 điểm):
      - Sở thích chung   : 40%  (số sở thích chung / max có thể × 40)
      - Mục tiêu QH      : 30%  (cùng goal → 30, khác → 0)
      - Phong cách sống  : 20%  (số lifestyle chung / max có thể × 20)
      - Khoảng cách      : 10%  (dựa trên _location_km; < 5km → 10, < 15 → 5, ≥ 15 → 0)

    Trả về dict: score, matching_factors, differences
    """
    score = 0
    matching_factors = []
    differences = []

    # --- 40% Sở thích chung ---
    set1 = set(p1.get("interests", []))
    set2 = set(p2.get("interests", []))
    common_interests = set1 & set2
    max_possible = max(len(set1), len(set2), 1)
    interest_score = round((len(common_interests) / max_possible) * 40)
    score += interest_score
    for interest in sorted(common_interests):
        matching_factors.append(f"Cùng thích {interest}")
    for diff in sorted((set1 - set2) | (set2 - set1)):
        differences.append(f"Sở thích không chung: {diff}")

    # --- 30% Mục tiêu mối quan hệ ---
    goal1 = p1.get("relationship_goal", "")
    goal2 = p2.get("relationship_goal", "")
    if goal1 == goal2:
        score += 30
        matching_factors.append(f"Cùng tìm kiếm mối quan hệ {goal1}")
    else:
        differences.append(
            f"Khác mục tiêu quan hệ: '{goal1}' (bạn) vs '{goal2}' (ứng viên)"
        )

    # --- 20% Phong cách sống ---
    ls1 = set(p1.get("lifestyle", []))
    ls2 = set(p2.get("lifestyle", []))
    common_ls = ls1 & ls2
    max_ls = max(len(ls1), len(ls2), 1)
    lifestyle_score = round((len(common_ls) / max_ls) * 20)
    score += lifestyle_score
    for ls in sorted(common_ls):
        matching_factors.append(f"Cùng phong cách: {ls}")
    diff_ls = (ls1 - ls2) | (ls2 - ls1)
    if diff_ls:
        differences.append("Có khác biệt về phong cách sống")

    # --- 10% Khoảng cách ---
    dist = abs(p1.get("_location_km", 0) - p2.get("_location_km", 0))
    if dist < 5:
        score += 10
    elif dist < 15:
        score += 5

    return {
        "score": min(score, 100),
        "matching_factors": matching_factors,
        "differences": differences,
    }


# ============================================================
# 🔑 TOOL 1: find_matches
# ============================================================

def find_matches(user_id: str, max_distance_km: int) -> str:
    """
    Tìm danh sách ứng viên ghép đôi hợp lệ trong phạm vi khoảng cách.

    ── Tool Contract ──────────────────────────────────────────
    Name        : find_matches
    Purpose     : Dùng khi người dùng muốn tìm ứng viên tiềm năng
                  theo khoảng cách. KHÔNG dùng để phân tích chi tiết
                  (hãy dùng calculate_compatibility cho bước đó).
    Input       : user_id (str, required)  — mã hồ sơ người tìm kiếm
                  max_distance_km (int, required) — bán kính tìm kiếm (km)
    Output      : Chuỗi JSON
                  • Thành công → {"status":"success","matches":[...]}
                    mỗi match có: user_id, display_name, distance_km,
                                  preliminary_score
                  • Lỗi       → {"status":"error","error_code":"...","message":"..."}
    Error cases : user_id không tồn tại, hồ sơ ẩn, max_distance_km ≤ 0,
                  max_distance_km không phải số, không tìm thấy ứng viên
    Side effect : Read-only, không thay đổi dữ liệu
    Safety      : Không raise Exception; mọi lỗi trả về chuỗi JSON lỗi
    ──────────────────────────────────────────────────────────

    Example:
        >>> find_matches("U001", 10)
        '{"status": "success", "matches": [{"user_id": "U002", ...}]}'

        >>> find_matches("U999", 10)
        '{"status": "error", "error_code": "PROFILE_NOT_FOUND", ...}'

        >>> find_matches("U001", -5)
        '{"status": "error", "error_code": "INVALID_DISTANCE", ...}'
    """
    try:
        # --- Kiểm tra tham số max_distance_km ---
        if not isinstance(max_distance_km, (int, float)):
            return _err("INVALID_DISTANCE", "max_distance_km phải là số nguyên dương.")
        max_distance_km = int(max_distance_km)
        if max_distance_km <= 0:
            return _err("INVALID_DISTANCE", f"max_distance_km phải > 0 (nhận được: {max_distance_km}).")

        # --- Kiểm tra hồ sơ người dùng ---
        requester = _get_visible_profile(user_id)
        if requester is None:
            return _err("PROFILE_NOT_FOUND", f"Không tìm thấy hồ sơ '{user_id}'.")
        if not requester.get("profile_visible", False):
            return _err("PROFILE_HIDDEN", f"Hồ sơ '{user_id}' đang ở chế độ ẩn và không thể tìm kiếm.")

        requester_km = requester.get("_location_km", 0)

        # --- Lọc ứng viên ---
        matches = []
        for cid, candidate in _PROFILES.items():
            # Bỏ qua chính mình
            if cid == user_id:
                continue
            # Bỏ qua hồ sơ ẩn
            if not candidate.get("profile_visible", False):
                continue
            # Kiểm tra khoảng cách
            dist = abs(candidate.get("_location_km", 0) - requester_km)
            if dist > max_distance_km:
                continue
            # Tính điểm sơ bộ (không cần toàn bộ công thức)
            result = _compute_compatibility_score(requester, candidate)
            matches.append({
                "user_id": cid,
                "display_name": candidate.get("display_name", ""),
                "distance_km": dist,
                "preliminary_score": result["score"],
            })

        if not matches:
            return _err(
                "NO_MATCHES_FOUND",
                f"Không tìm thấy ứng viên phù hợp trong bán kính {max_distance_km} km cho hồ sơ '{user_id}'."
            )

        # Sắp xếp theo điểm sơ bộ giảm dần
        matches.sort(key=lambda x: x["preliminary_score"], reverse=True)

        return json.dumps({"status": "success", "matches": matches}, ensure_ascii=False)

    except Exception as exc:
        return _err("UNEXPECTED_ERROR", f"Lỗi không mong đợi: {str(exc)}")


# ============================================================
# 🔑 TOOL 2: calculate_compatibility
# ============================================================

def calculate_compatibility(user_id_1: str, user_id_2: str) -> str:
    """
    Tính điểm và phân tích độ tương thích chi tiết giữa hai hồ sơ.

    ── Tool Contract ──────────────────────────────────────────
    Name        : calculate_compatibility
    Purpose     : Dùng sau khi đã có mã hai hồ sơ cụ thể (từ find_matches
                  hoặc yêu cầu trực tiếp) để phân tích sâu.
                  KHÔNG dùng để tìm kiếm — hãy dùng find_matches.
    Input       : user_id_1 (str, required) — mã hồ sơ thứ nhất
                  user_id_2 (str, required) — mã hồ sơ thứ hai
    Output      : Chuỗi JSON
                  • Thành công → {"status":"success","score":int,
                                  "matching_factors":[str],
                                  "differences":[str]}
                    score: 0–100 (điểm tương thích tổng hợp)
                  • Lỗi       → {"status":"error","error_code":"...","message":"..."}
    Error cases : Một trong hai user_id không tồn tại, so sánh cùng một
                  hồ sơ (user_id_1 == user_id_2), hồ sơ ẩn
    Side effect : Read-only, không thay đổi dữ liệu
    Safety      : Không raise Exception; mọi lỗi trả về chuỗi JSON lỗi
    ──────────────────────────────────────────────────────────

    Công thức tính điểm (cố định, deterministic):
        Sở thích chung  40% | Mục tiêu mối QH 30%
        Phong cách sống 20% | Khoảng cách    10%

    Example:
        >>> calculate_compatibility("U001", "U002")
        '{"status": "success", "score": 82, "matching_factors": [...], ...}'

        >>> calculate_compatibility("U001", "U999")
        '{"status": "error", "error_code": "PROFILE_NOT_FOUND", ...}'

        >>> calculate_compatibility("U001", "U001")
        '{"status": "error", "error_code": "SAME_PROFILE", ...}'
    """
    try:
        # --- Không được so sánh cùng một hồ sơ ---
        if user_id_1 == user_id_2:
            return _err("SAME_PROFILE", f"Không thể phân tích tương thích giữa một hồ sơ với chính nó ('{user_id_1}').")

        # --- Kiểm tra sự tồn tại và visibility ---
        p1 = _get_visible_profile(user_id_1)
        if p1 is None:
            return _err("PROFILE_NOT_FOUND", f"Không tìm thấy hồ sơ '{user_id_1}'.")
        if not p1.get("profile_visible", False):
            return _err("PROFILE_HIDDEN", f"Hồ sơ '{user_id_1}' đang ở chế độ ẩn.")

        p2 = _get_visible_profile(user_id_2)
        if p2 is None:
            return _err("PROFILE_NOT_FOUND", f"Không tìm thấy hồ sơ '{user_id_2}'.")
        if not p2.get("profile_visible", False):
            return _err("PROFILE_HIDDEN", f"Hồ sơ '{user_id_2}' đang ở chế độ ẩn.")

        # --- Tính điểm ---
        result = _compute_compatibility_score(p1, p2)

        return json.dumps(
            {
                "status": "success",
                "user_id_1": user_id_1,
                "user_id_2": user_id_2,
                "score": result["score"],
                "matching_factors": result["matching_factors"],
                "differences": result["differences"],
            },
            ensure_ascii=False,
        )

    except Exception as exc:
        return _err("UNEXPECTED_ERROR", f"Lỗi không mong đợi: {str(exc)}")


# ============================================================
# 🔑 TOOL 3: get_profile  (tùy chọn — dùng để tra thông tin công khai)
# ============================================================

def get_profile(user_id: str) -> str:
    """
    Lấy thông tin công khai của một hồ sơ hẹn hò.

    ── Tool Contract ──────────────────────────────────────────
    Name        : get_profile
    Purpose     : Dùng khi cần xem thông tin cơ bản của một người dùng
                  trước khi phân tích hoặc gợi ý.
                  KHÔNG trả về: số điện thoại, địa chỉ nhà, vị trí chính xác.
    Input       : user_id (str, required) — mã hồ sơ cần tra cứu
    Output      : Chuỗi JSON
                  • Thành công → {"status":"success","profile":{...}}
                    Chỉ các trường công khai: user_id, display_name, age,
                    city, interests, relationship_goal, lifestyle,
                    preferred_age_range
                  • Lỗi       → {"status":"error","error_code":"...","message":"..."}
    Error cases : user_id không tồn tại, hồ sơ đang ẩn
    Side effect : Read-only, không thay đổi dữ liệu
    Safety      : Không raise Exception; mọi lỗi trả về chuỗi JSON lỗi
    ──────────────────────────────────────────────────────────

    Example:
        >>> get_profile("U001")
        '{"status": "success", "profile": {"user_id": "U001", "display_name": "An", ...}}'

        >>> get_profile("U999")
        '{"status": "error", "error_code": "PROFILE_NOT_FOUND", ...}'
    """
    try:
        profile = _get_visible_profile(user_id)

        if profile is None:
            return _err("PROFILE_NOT_FOUND", f"Không tìm thấy hồ sơ '{user_id}'.")

        if not profile.get("profile_visible", False):
            return _err("PROFILE_HIDDEN", f"Hồ sơ '{user_id}' đang ở chế độ ẩn và không thể xem.")

        # Chỉ trả về các trường công khai — KHÔNG bao giờ trả về _location_km
        public_fields = {
            "user_id":            profile["user_id"],
            "display_name":       profile["display_name"],
            "age":                profile["age"],
            "city":               profile["city"],
            "interests":          profile["interests"],
            "relationship_goal":  profile["relationship_goal"],
            "lifestyle":          profile["lifestyle"],
            "preferred_age_range": profile["preferred_age_range"],
        }

        return json.dumps({"status": "success", "profile": public_fields}, ensure_ascii=False)

    except Exception as exc:
        return _err("UNEXPECTED_ERROR", f"Lỗi không mong đợi: {str(exc)}")


# ============================================================
# 📋 AVAILABLE_TOOLS — đăng ký để Agent sử dụng
# ============================================================

AVAILABLE_TOOLS = {
    "find_matches":             find_matches,
    "calculate_compatibility":  calculate_compatibility,
    "get_profile":              get_profile,
}
