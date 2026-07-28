"""
🛠️ TOOL REGISTRY & SCHEMAS — Cupid Agent (Role 2: Tool Engineer)
Đề tài: Cupid Agent – Trợ lý ghép đôi và phân tích độ tương thích

Dataset: dating_app_behavior_dataset.csv (Kaggle — 50,000 records, 19 features)
Nguồn  : https://www.kaggle.com/datasets/keyushnisar/dating-app-behavior-dataset

Columns thực tế của CSV:
  gender, sexual_orientation, location_type, income_bracket, education_level,
  interest_tags, app_usage_time_min, app_usage_time_label, swipe_right_ratio,
  swipe_right_label, likes_received, mutual_matches, profile_pics_count,
  bio_length, message_sent_count, emoji_usage_rate, last_active_hour,
  swipe_time_of_day, match_outcome

Vì CSV không có user_id, ta dùng row-index (0-based) làm ID:
  Row 0 → "U0001", Row 1 → "U0002", ..., Row N → f"U{N+1:04d}"

Tất cả tool là DETERMINISTIC: cùng input → cùng output (không gọi LLM, không random).
Mọi lỗi nghiệp vụ trả về chuỗi JSON, KHÔNG raise Exception.
"""

import csv
import json
import os
import math

# ============================================================
# 📦 TẢI DỮ LIỆU TỪ CSV (load một lần khi import module)
# ============================================================

# Đường dẫn CSV: ưu tiên cùng thư mục gốc dự án, fallback sang thư mục chạy
_CSV_CANDIDATES = [
    os.path.join(os.path.dirname(__file__), "..", "dating_app_behavior_dataset.csv"),
    os.path.join(os.getcwd(), "dating_app_behavior_dataset.csv"),
    "dating_app_behavior_dataset.csv",
]

def _load_csv() -> dict:
    """
    Đọc CSV và trả về dict: user_id → profile_dict.
    Gọi một lần khi import. Nếu CSV không tìm thấy, trả về dict rỗng.
    """
    for path in _CSV_CANDIDATES:
        path = os.path.normpath(path)
        if os.path.exists(path):
            profiles = {}
            with open(path, encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                for idx, row in enumerate(reader):
                    uid = f"U{idx + 1:04d}"
                    # Chuyển interest_tags thành list
                    raw_interests = row.get("interest_tags", "")
                    interests = [t.strip() for t in raw_interests.split(",") if t.strip()]

                    # Chuyển số
                    def _int(key, default=0):
                        try:
                            return int(float(row.get(key, default)))
                        except (ValueError, TypeError):
                            return default

                    def _float(key, default=0.0):
                        try:
                            return float(row.get(key, default))
                        except (ValueError, TypeError):
                            return default

                    profiles[uid] = {
                        "user_id":            uid,
                        "gender":             row.get("gender", "").strip(),
                        "sexual_orientation": row.get("sexual_orientation", "").strip(),
                        "location_type":      row.get("location_type", "").strip(),  # Urban/Suburban/Rural
                        "income_bracket":     row.get("income_bracket", "").strip(),
                        "education_level":    row.get("education_level", "").strip(),
                        "interests":          interests,
                        "app_usage_time_min": _int("app_usage_time_min"),
                        "app_usage_time_label": row.get("app_usage_time_label", "").strip(),
                        "swipe_right_ratio":  _float("swipe_right_ratio"),
                        "swipe_right_label":  row.get("swipe_right_label", "").strip(),
                        "likes_received":     _int("likes_received"),
                        "mutual_matches":     _int("mutual_matches"),
                        "profile_pics_count": _int("profile_pics_count"),
                        "bio_length":         _int("bio_length"),
                        "message_sent_count": _int("message_sent_count"),
                        "emoji_usage_rate":   _float("emoji_usage_rate"),
                        "last_active_hour":   _int("last_active_hour"),
                        "swipe_time_of_day":  row.get("swipe_time_of_day", "").strip(),
                        "match_outcome":      row.get("match_outcome", "").strip(),
                        # Dùng để tính "khoảng cách tương đối" khi tìm match
                        # (CSV không có tọa độ — ta dùng location_type để phân nhóm)
                        "_location_group":    row.get("location_type", "Urban").strip(),
                    }
            return profiles
    return {}  # CSV không tìm thấy


# Load một lần khi import
_PROFILES: dict = _load_csv()

_CSV_LOADED = len(_PROFILES) > 0


# ============================================================
# 🔧 HELPERS NỘI BỘ
# ============================================================

def _err(code: str, message: str) -> str:
    return json.dumps({"status": "error", "error_code": code, "message": message}, ensure_ascii=False)


# Ánh xạ location_type → bậc mật độ (0=cao nhất, 5=thưa nhất)
# Bao gồm tất cả giá trị xuất hiện trong CSV Kaggle thực tế
_LOCATION_ORDER = {
    "Metro":       0,
    "Urban":       1,
    "Suburban":    2,
    "Small Town":  3,
    "Rural":       4,
    "Remote Area": 5,
}


def _location_distance_score(loc1: str, loc2: str) -> int:
    """
    Tính điểm khoảng cách tương đối dựa trên location_type.
    Cùng loại khu vực → 10 điểm. Cách 1 bậc → 7. Cách 2 bậc → 4. Cách 3+ → 0.
    Hỗ trợ: Metro, Urban, Suburban, Rural, Remote Area.
    """
    d = abs(_LOCATION_ORDER.get(loc1, 1) - _LOCATION_ORDER.get(loc2, 1))
    if d == 0:
        return 10
    elif d == 1:
        return 7
    elif d == 2:
        return 4
    else:
        return 0


def _compute_compatibility(p1: dict, p2: dict) -> dict:
    """
    Tính điểm tương thích deterministic dựa trên dữ liệu CSV thật.

    Công thức trọng số (tổng 100 điểm):
      - Sở thích chung (interest_tags)  : 40%
      - Phong cách dùng app (usage label): 30%
      - Khu vực địa lý (location_type)  : 10%
      - Phong cách nhắn tin (emoji+msg)  : 20%
    """
    matching_factors = []
    differences = []
    score = 0

    # --- 40%: Sở thích chung ---
    set1 = set(p1.get("interests", []))
    set2 = set(p2.get("interests", []))
    common = set1 & set2
    max_possible = max(len(set1), len(set2), 1)
    interest_score = round((len(common) / max_possible) * 40)
    score += interest_score
    for t in sorted(common):
        matching_factors.append(f"Cùng thích: {t}")
    diff_tags = sorted((set1 - common) | (set2 - common))
    if diff_tags:
        differences.append(f"Sở thích không chung: {', '.join(diff_tags[:3])}")

    # --- 30%: Phong cách dùng app (app_usage_time_label) ---
    label1 = p1.get("app_usage_time_label", "")
    label2 = p2.get("app_usage_time_label", "")
    if label1 and label1 == label2:
        score += 30
        matching_factors.append(f"Cùng mức dùng app: {label1}")
    else:
        differences.append(f"Khác mức dùng app: '{label1}' vs '{label2}'")

    # --- 20%: Phong cách nhắn tin (emoji_usage_rate + message_sent_count) ---
    emoji_diff = abs(p1.get("emoji_usage_rate", 0) - p2.get("emoji_usage_rate", 0))
    if emoji_diff <= 0.15:
        score += 10
        matching_factors.append("Phong cách dùng emoji tương đồng")
    else:
        differences.append("Khác phong cách dùng emoji")

    msg1 = p1.get("message_sent_count", 0)
    msg2 = p2.get("message_sent_count", 0)
    avg = (msg1 + msg2) / 2 if (msg1 + msg2) > 0 else 1
    if abs(msg1 - msg2) / avg <= 0.4:
        score += 10
        matching_factors.append("Mức độ chủ động nhắn tin tương đồng")
    else:
        differences.append("Khác mức độ chủ động nhắn tin")

    # --- 10%: Khu vực địa lý ---
    loc_score = _location_distance_score(
        p1.get("_location_group", "Urban"),
        p2.get("_location_group", "Urban")
    )
    score += loc_score
    if loc_score == 10:
        matching_factors.append(f"Cùng khu vực: {p1.get('_location_group')}")
    elif loc_score == 0:
        differences.append(
            f"Khu vực xa nhau: {p1.get('_location_group')} vs {p2.get('_location_group')}"
        )

    return {
        "score": min(score, 100),
        "matching_factors": matching_factors,
        "differences": differences,
    }


def _is_location_compatible(p1: dict, p2: dict, max_distance_km: int) -> bool:
    """
    Vì CSV không có tọa độ thực, ta ánh xạ max_distance_km → mức lọc theo bậc location_type:
      0  < km ≤ 20  → chỉ lấy cùng location_type (diff == 0)
      20 < km ≤ 60  → chấp nhận cách ≤ 1 bậc (Metro↔Urban, Urban↔Suburban, ...)
      60 < km ≤ 150 → chấp nhận cách ≤ 2 bậc
      km > 150      → chấp nhận tất cả
    Hỗ trợ đầy đủ: Metro, Urban, Suburban, Rural, Remote Area.
    """
    loc1 = p1.get("_location_group", "Urban")
    loc2 = p2.get("_location_group", "Urban")
    diff = abs(_LOCATION_ORDER.get(loc1, 1) - _LOCATION_ORDER.get(loc2, 1))
    if max_distance_km <= 20:
        return diff == 0
    elif max_distance_km <= 60:
        return diff <= 1
    elif max_distance_km <= 150:
        return diff <= 2
    else:
        return True


# ============================================================
# 🔑 TOOL 1: find_matches
# ============================================================

def find_matches(user_id: str, max_distance_km: int) -> str:
    """
    Tìm danh sách ứng viên ghép đôi trong phạm vi khoảng cách.
    Dữ liệu lấy từ dating_app_behavior_dataset.csv (Kaggle, 50,000 records).

    ── Tool Contract ──────────────────────────────────────────
    Name        : find_matches
    Purpose     : Tìm ứng viên tiềm năng theo khoảng cách tương đối
                  (dựa trên location_type trong CSV).
                  KHÔNG dùng để phân tích chi tiết — dùng calculate_compatibility.
    Input       : user_id (str, required)      — mã hồ sơ, dạng "U0001"–"U{N}"
                  max_distance_km (int, required) — bán kính tìm kiếm (km > 0)
                    ≤20km  → chỉ cùng location_type
                    ≤60km  → chấp nhận cách 1 bậc (Urban↔Suburban)
                    >60km  → chấp nhận tất cả
    Output      : JSON string
                  Thành công → {"status":"success","total_found":N,"matches":[...]}
                    Mỗi match: user_id, location_type, interests(3 tags đầu),
                               app_usage_time_label, preliminary_score
                  Lỗi       → {"status":"error","error_code":"...","message":"..."}
    Error codes : DATASET_NOT_LOADED, PROFILE_NOT_FOUND,
                  INVALID_DISTANCE, NO_MATCHES_FOUND
    Side effect : Read-only
    Safety      : Không raise Exception
    ──────────────────────────────────────────────────────────

    Example:
        >>> find_matches("U0001", 30)
        '{"status": "success", "total_found": 12, "matches": [...]}'

        >>> find_matches("U9999", 10)
        '{"status": "error", "error_code": "PROFILE_NOT_FOUND", ...}'
    """
    try:
        # Dataset chưa load được
        if not _CSV_LOADED:
            return _err("DATASET_NOT_LOADED",
                        "Không tìm thấy file dating_app_behavior_dataset.csv. "
                        "Vui lòng đặt file CSV vào thư mục gốc dự án.")

        # Kiểm tra max_distance_km
        if not isinstance(max_distance_km, (int, float)):
            return _err("INVALID_DISTANCE", "max_distance_km phải là số nguyên dương.")
        max_distance_km = int(max_distance_km)
        if max_distance_km <= 0:
            return _err("INVALID_DISTANCE",
                        f"max_distance_km phải > 0 (nhận được: {max_distance_km}).")

        # Kiểm tra user_id
        requester = _PROFILES.get(user_id)
        if requester is None:
            return _err("PROFILE_NOT_FOUND",
                        f"Không tìm thấy hồ sơ '{user_id}'. "
                        f"Mã hợp lệ có dạng U0001–U{len(_PROFILES):04d}.")

        # Lọc ứng viên
        matches = []
        for cid, candidate in _PROFILES.items():
            if cid == user_id:
                continue
            if not _is_location_compatible(requester, candidate, max_distance_km):
                continue
            result = _compute_compatibility(requester, candidate)
            matches.append({
                "user_id": cid,
                "location_type": candidate.get("location_type", ""),
                "interests": candidate.get("interests", [])[:3],
                "app_usage_time_label": candidate.get("app_usage_time_label", ""),
                "preliminary_score": result["score"],
            })

        if not matches:
            return _err("NO_MATCHES_FOUND",
                        f"Không tìm thấy ứng viên phù hợp trong bán kính {max_distance_km}km "
                        f"cho hồ sơ '{user_id}'.")

        # Sắp xếp theo điểm giảm dần, trả về top 10
        matches.sort(key=lambda x: x["preliminary_score"], reverse=True)
        top = matches[:10]

        return json.dumps({
            "status": "success",
            "requester_id": user_id,
            "max_distance_km": max_distance_km,
            "total_found": len(matches),
            "matches": top,
        }, ensure_ascii=False)

    except Exception as exc:
        return _err("UNEXPECTED_ERROR", f"Lỗi không mong đợi: {str(exc)}")


# ============================================================
# 🔑 TOOL 2: calculate_compatibility
# ============================================================

def calculate_compatibility(user_id_1: str, user_id_2: str) -> str:
    """
    Tính điểm và phân tích độ tương thích chi tiết giữa hai hồ sơ.
    Dữ liệu lấy từ dating_app_behavior_dataset.csv (Kaggle, 50,000 records).

    ── Tool Contract ──────────────────────────────────────────
    Name        : calculate_compatibility
    Purpose     : Phân tích sâu độ tương thích khi đã có mã 2 hồ sơ cụ thể.
                  KHÔNG dùng để tìm kiếm — dùng find_matches trước.
    Input       : user_id_1 (str, required) — mã hồ sơ thứ nhất (dạng "U0001")
                  user_id_2 (str, required) — mã hồ sơ thứ hai  (dạng "U0002")
    Output      : JSON string
                  Thành công → {"status":"success","score":int (0-100),
                                "matching_factors":[str], "differences":[str],
                                "profiles_summary":{...}}
                  Lỗi       → {"status":"error","error_code":"...","message":"..."}
    Error codes : DATASET_NOT_LOADED, PROFILE_NOT_FOUND,
                  SAME_PROFILE
    Side effect : Read-only
    Safety      : Không raise Exception

    Công thức tính điểm (cố định, deterministic):
        Sở thích chung     40% | Phong cách dùng app 30%
        Phong cách nhắn tin 20% | Khu vực địa lý     10%
    ──────────────────────────────────────────────────────────

    Example:
        >>> calculate_compatibility("U0001", "U0002")
        '{"status": "success", "score": 65, "matching_factors": [...], ...}'

        >>> calculate_compatibility("U0001", "U9999")
        '{"status": "error", "error_code": "PROFILE_NOT_FOUND", ...}'
    """
    try:
        if not _CSV_LOADED:
            return _err("DATASET_NOT_LOADED",
                        "Không tìm thấy file dating_app_behavior_dataset.csv.")

        if user_id_1 == user_id_2:
            return _err("SAME_PROFILE",
                        f"Không thể so sánh hồ sơ '{user_id_1}' với chính nó.")

        p1 = _PROFILES.get(user_id_1)
        if p1 is None:
            return _err("PROFILE_NOT_FOUND",
                        f"Không tìm thấy hồ sơ '{user_id_1}'.")

        p2 = _PROFILES.get(user_id_2)
        if p2 is None:
            return _err("PROFILE_NOT_FOUND",
                        f"Không tìm thấy hồ sơ '{user_id_2}'.")

        result = _compute_compatibility(p1, p2)

        # Tóm tắt thông tin công khai của hai hồ sơ
        def _public(p: dict) -> dict:
            return {
                "user_id":            p["user_id"],
                "gender":             p["gender"],
                "location_type":      p["location_type"],
                "education_level":    p["education_level"],
                "interests":          p["interests"],
                "app_usage_time_label": p["app_usage_time_label"],
                "swipe_right_label":  p["swipe_right_label"],
            }

        return json.dumps({
            "status":           "success",
            "user_id_1":        user_id_1,
            "user_id_2":        user_id_2,
            "score":            result["score"],
            "matching_factors": result["matching_factors"],
            "differences":      result["differences"],
            "profiles_summary": {
                user_id_1: _public(p1),
                user_id_2: _public(p2),
            },
        }, ensure_ascii=False)

    except Exception as exc:
        return _err("UNEXPECTED_ERROR", f"Lỗi không mong đợi: {str(exc)}")


# ============================================================
# 🔑 TOOL 3: get_profile
# ============================================================

def get_profile(user_id: str) -> str:
    """
    Lấy thông tin công khai của một hồ sơ từ CSV.
    KHÔNG trả về dữ liệu nhạy cảm (không có trong CSV này).

    ── Tool Contract ──────────────────────────────────────────
    Name        : get_profile
    Purpose     : Xem thông tin cơ bản của một người dùng.
    Input       : user_id (str, required) — dạng "U0001"
    Output      : JSON string
                  Thành công → {"status":"success","profile":{...}}
                    Các trường: user_id, gender, sexual_orientation,
                    location_type, income_bracket, education_level,
                    interests, app_usage_time_label, swipe_right_label,
                    likes_received, mutual_matches, profile_pics_count,
                    match_outcome
                  Lỗi → {"status":"error","error_code":"...","message":"..."}
    Error codes : DATASET_NOT_LOADED, PROFILE_NOT_FOUND
    Side effect : Read-only
    Safety      : Không raise Exception
    ──────────────────────────────────────────────────────────

    Example:
        >>> get_profile("U0001")
        '{"status": "success", "profile": {"user_id": "U0001", ...}}'

        >>> get_profile("U9999")
        '{"status": "error", "error_code": "PROFILE_NOT_FOUND", ...}'
    """
    try:
        if not _CSV_LOADED:
            return _err("DATASET_NOT_LOADED",
                        "Không tìm thấy file dating_app_behavior_dataset.csv.")

        profile = _PROFILES.get(user_id)
        if profile is None:
            return _err("PROFILE_NOT_FOUND",
                        f"Không tìm thấy hồ sơ '{user_id}'. "
                        f"Mã hợp lệ có dạng U0001–U{len(_PROFILES):04d}.")

        # Chỉ trả về trường công khai — KHÔNG trả về _location_group (internal)
        public = {
            "user_id":              profile["user_id"],
            "gender":               profile["gender"],
            "sexual_orientation":   profile["sexual_orientation"],
            "location_type":        profile["location_type"],
            "income_bracket":       profile["income_bracket"],
            "education_level":      profile["education_level"],
            "interests":            profile["interests"],
            "app_usage_time_label": profile["app_usage_time_label"],
            "swipe_right_label":    profile["swipe_right_label"],
            "likes_received":       profile["likes_received"],
            "mutual_matches":       profile["mutual_matches"],
            "profile_pics_count":   profile["profile_pics_count"],
            "match_outcome":        profile["match_outcome"],
        }

        return json.dumps({"status": "success", "profile": public}, ensure_ascii=False)

    except Exception as exc:
        return _err("UNEXPECTED_ERROR", f"Lỗi không mong đợi: {str(exc)}")


# ============================================================
# 📋 AVAILABLE_TOOLS — đăng ký để Agent sử dụng
# ============================================================

AVAILABLE_TOOLS = {
    "find_matches":            find_matches,
    "calculate_compatibility": calculate_compatibility,
    "get_profile":             get_profile,
}
