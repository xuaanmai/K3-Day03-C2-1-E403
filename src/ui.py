"""Giao diện Streamlit cho Cupid Agent."""

import json
import os
import sys
from pathlib import Path

import streamlit as st

# Cho phép chạy bằng: streamlit run src/ui.py
SRC_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from prompts import CHATBOT_BASELINE_PROMPT
from providers import get_llm_provider
from tools import calculate_compatibility, find_matches, get_profile


st.set_page_config(
    page_title="Cupid Agent",
    page_icon="💗",
    layout="wide",
    initial_sidebar_state="expanded",
)


CUSTOM_CSS = """
<style>
    .stApp {
        background:
            radial-gradient(circle at 8% 5%, rgba(255, 117, 143, .18), transparent 28%),
            radial-gradient(circle at 90% 12%, rgba(169, 132, 255, .16), transparent 24%),
            #fff9fb;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #2d1838 0%, #48203f 55%, #6a2948 100%);
    }
    [data-testid="stSidebar"] * {
        color: #fff7fb;
    }
    .hero {
        padding: 2.1rem 2.3rem;
        border-radius: 26px;
        color: white;
        background: linear-gradient(120deg, #ef476f 0%, #d73c83 48%, #7047b8 100%);
        box-shadow: 0 18px 45px rgba(112, 45, 99, .20);
        margin-bottom: 1.3rem;
    }
    .hero-kicker {
        font-size: .78rem;
        font-weight: 800;
        letter-spacing: .16em;
        text-transform: uppercase;
        opacity: .85;
    }
    .hero h1 {
        margin: .3rem 0 .55rem;
        font-size: clamp(2rem, 4vw, 3.7rem);
        line-height: 1.04;
    }
    .hero p {
        margin: 0;
        max-width: 720px;
        font-size: 1.05rem;
        opacity: .92;
    }
    .soft-card {
        padding: 1.2rem 1.3rem;
        background: rgba(255, 255, 255, .88);
        border: 1px solid rgba(123, 55, 95, .10);
        border-radius: 18px;
        box-shadow: 0 10px 28px rgba(90, 48, 76, .07);
        margin-bottom: .8rem;
    }
    .profile-id {
        display: inline-block;
        padding: .22rem .6rem;
        border-radius: 999px;
        background: #ffe4ec;
        color: #a51f50;
        font-size: .78rem;
        font-weight: 800;
    }
    .muted {
        color: #755f6d;
        font-size: .9rem;
    }
    div.stButton > button {
        border: 0;
        border-radius: 12px;
        font-weight: 750;
        color: white;
        background: linear-gradient(110deg, #ec416d, #963ca0);
        box-shadow: 0 8px 18px rgba(172, 47, 105, .18);
    }
    div.stButton > button:hover {
        color: white;
        border: 0;
        transform: translateY(-1px);
    }
    [data-testid="stMetric"] {
        background: rgba(255, 255, 255, .85);
        border: 1px solid rgba(123, 55, 95, .10);
        padding: 1rem;
        border-radius: 16px;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def parse_tool_result(raw_result: str) -> dict:
    """Parse kết quả JSON của tool và luôn trả về dict."""
    try:
        return json.loads(raw_result)
    except (json.JSONDecodeError, TypeError):
        return {
            "status": "error",
            "error_code": "INVALID_TOOL_OUTPUT",
            "message": "Tool trả về dữ liệu không đúng định dạng JSON.",
        }


@st.cache_resource
def load_provider():
    """Khởi tạo provider một lần cho mỗi phiên Streamlit."""
    return get_llm_provider()


def show_error(result: dict) -> None:
    code = result.get("error_code", "UNKNOWN_ERROR")
    message = result.get("message", "Không thể hoàn thành yêu cầu.")
    st.error(f"{message} ({code})")


def render_match_card(match: dict, rank: int) -> None:
    interests = ", ".join(match.get("interests", [])) or "Chưa có dữ liệu"
    st.markdown(
        f"""
        <div class="soft-card">
            <span class="profile-id">#{rank} · {match.get("user_id", "N/A")}</span>
            <h3 style="margin:.65rem 0 .35rem">
                Điểm sơ bộ {match.get("preliminary_score", 0)}/100
            </h3>
            <div class="muted">
                📍 {match.get("location_type", "Chưa rõ")} &nbsp;·&nbsp;
                ⏱️ {match.get("app_usage_time_label", "Chưa rõ")}
            </div>
            <p style="margin:.65rem 0 0"><b>Sở thích:</b> {interests}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_public_profile(profile: dict) -> None:
    st.markdown(f"**Mã hồ sơ:** `{profile.get('user_id', 'N/A')}`")
    st.markdown(f"**Khu vực:** {profile.get('location_type') or 'Chưa rõ'}")
    st.markdown(f"**Học vấn:** {profile.get('education_level') or 'Chưa rõ'}")
    st.markdown(
        f"**Sở thích:** {', '.join(profile.get('interests', [])) or 'Chưa có dữ liệu'}"
    )


def page_overview() -> None:
    st.markdown(
        """
        <div class="hero">
            <div class="hero-kicker">Cupid · ReAct Agent</div>
            <h1>Hiểu dữ liệu.<br>Gợi ý kết nối.</h1>
            <p>
                Tìm ứng viên và phân tích độ tương thích từ 50.000 hồ sơ.
                Mọi kết quả đều dựa trên tool, minh bạch và chỉ mang tính tham khảo.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Hồ sơ", "50.000")
    col2.metric("Công cụ Agent", "3")
    col3.metric("Test case", "5")

    st.subheader("Luồng hoạt động")
    st.markdown(
        """
        <div class="soft-card">
            <b>1. Thought</b> — Agent xác định cần tìm kiếm hay phân tích.<br><br>
            <b>2. Action</b> — Gọi <code>find_matches</code>,
            <code>calculate_compatibility</code> hoặc <code>get_profile</code>.<br><br>
            <b>3. Observation</b> — Nhận kết quả thật từ dataset rồi mới trả lời.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info(
        "Dataset không có ID gốc. Hệ thống tạo mã ổn định theo số dòng: "
        "U0001, U0002, …, U50000."
    )


def page_find_matches() -> None:
    st.title("💞 Tìm ứng viên phù hợp")
    st.caption("Lọc và xếp hạng ứng viên bằng dữ liệu thật từ tool `find_matches`.")

    with st.form("find_matches_form"):
        col1, col2 = st.columns([2, 1])
        user_id = col1.text_input(
            "Mã hồ sơ",
            value="U0001",
            help="Mã hợp lệ từ U0001 đến U50000.",
        ).strip().upper()
        radius = col2.number_input(
            "Bán kính (km)",
            min_value=1,
            max_value=200,
            value=10,
            step=5,
        )
        submitted = st.form_submit_button(
            "Tìm ứng viên",
            use_container_width=True,
        )

    if not submitted:
        return

    with st.spinner("Đang tìm các kết nối phù hợp…"):
        result = parse_tool_result(find_matches(user_id, int(radius)))

    if result.get("status") != "success":
        show_error(result)
        return

    st.success(
        f"Tìm thấy {result.get('total_found', 0):,} ứng viên. "
        "Hiển thị những hồ sơ có điểm cao nhất."
    )
    matches = result.get("matches", [])
    for start in range(0, min(len(matches), 6), 3):
        columns = st.columns(3)
        for offset, column in enumerate(columns):
            index = start + offset
            if index < min(len(matches), 6):
                with column:
                    render_match_card(matches[index], index + 1)


def page_compatibility() -> None:
    st.title("💗 Phân tích độ tương thích")
    st.caption("So sánh hai hồ sơ bằng công thức deterministic, không để LLM tự đặt điểm.")

    with st.form("compatibility_form"):
        col1, col2 = st.columns(2)
        user_id_1 = col1.text_input("Hồ sơ thứ nhất", value="U0001").strip().upper()
        user_id_2 = col2.text_input("Hồ sơ thứ hai", value="U0002").strip().upper()
        submitted = st.form_submit_button(
            "Phân tích ngay",
            use_container_width=True,
        )

    if not submitted:
        return

    with st.spinner("Đang phân tích các tín hiệu tương thích…"):
        result = parse_tool_result(
            calculate_compatibility(user_id_1, user_id_2)
        )

    if result.get("status") != "success":
        show_error(result)
        return

    score = result.get("score", 0)
    col1, col2, col3 = st.columns([1, 1, 1])
    col1.metric("Điểm tương thích", f"{score}/100")
    col2.metric("Yếu tố phù hợp", len(result.get("matching_factors", [])))
    col3.metric("Điểm khác biệt", len(result.get("differences", [])))
    st.progress(min(max(score, 0), 100) / 100)

    left, right = st.columns(2)
    with left:
        st.subheader("Điểm phù hợp")
        factors = result.get("matching_factors", [])
        if factors:
            for factor in factors:
                st.markdown(f"- ✅ {factor}")
        else:
            st.write("Chưa ghi nhận yếu tố nổi bật.")

    with right:
        st.subheader("Điểm cần cân nhắc")
        differences = result.get("differences", [])
        if differences:
            for difference in differences:
                st.markdown(f"- 🔎 {difference}")
        else:
            st.write("Không có khác biệt đáng kể trong dữ liệu.")

    st.subheader("Hồ sơ công khai")
    summaries = result.get("profiles_summary", {})
    p1, p2 = st.columns(2)
    with p1:
        with st.container(border=True):
            render_public_profile(summaries.get(user_id_1, {}))
    with p2:
        with st.container(border=True):
            render_public_profile(summaries.get(user_id_2, {}))

    st.warning(
        "Điểm số chỉ phản ánh các trường có trong dataset và không bảo đảm "
        "mức độ phù hợp trong một mối quan hệ thực tế."
    )


def page_advice() -> None:
    st.title("💬 Trò chuyện cùng Cupid")
    st.caption("Dùng cho lời khuyên chung; không tra cứu hoặc tiết lộ dữ liệu riêng tư.")

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [
            {
                "role": "assistant",
                "content": (
                    "Chào bạn! Mình có thể gợi ý cách mở đầu cuộc trò chuyện "
                    "hoặc chuẩn bị cho một buổi gặp mặt lịch sự."
                ),
            }
        ]

    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_prompt = st.chat_input("Ví dụ: Gợi ý 3 câu mở đầu cho người thích đọc sách…")
    if not user_prompt:
        return

    st.session_state.chat_messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):
        with st.spinner("Cupid đang soạn gợi ý…"):
            provider = load_provider()
            answer = provider.generate(
                user_prompt,
                system_prompt=CHATBOT_BASELINE_PROMPT,
            )
        st.markdown(answer)
    st.session_state.chat_messages.append({"role": "assistant", "content": answer})


def page_tests() -> None:
    st.title("🧪 Bộ test case")
    st.caption("Đọc trực tiếp từ `config/test_cases.json`.")

    test_path = PROJECT_DIR / "config" / "test_cases.json"
    try:
        tests = json.loads(test_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        st.error(f"Không đọc được bộ test: {exc}")
        return

    for test in tests:
        with st.expander(
            f"Test {test.get('id')} · {test.get('category')}",
            expanded=test.get("id") == 3,
        ):
            st.markdown(f"**Câu hỏi:** {test.get('question')}")
            st.markdown(f"**Kết quả mong đợi:** {test.get('expected_behavior')}")


with st.sidebar:
    st.markdown("## 💗 Cupid Agent")
    st.caption("Chatbot vs ReAct Agent · Lab 03")
    page = st.radio(
        "Điều hướng",
        [
            "Tổng quan",
            "Tìm ứng viên",
            "Phân tích tương thích",
            "Trò chuyện",
            "Bộ test case",
        ],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption(
        "Quyền riêng tư: hệ thống không cung cấp số điện thoại, "
        "địa chỉ nhà hoặc vị trí chính xác."
    )


if page == "Tổng quan":
    page_overview()
elif page == "Tìm ứng viên":
    page_find_matches()
elif page == "Phân tích tương thích":
    page_compatibility()
elif page == "Trò chuyện":
    page_advice()
else:
    page_tests()
