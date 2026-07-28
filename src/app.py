"""
🚀 CORE AGENT APP (Dành cho Role 4: Core Agent Developer)
File chính ghép nối các thành phần: Tools + Prompts + Test Cases + Multi-Provider.
"""

import json
import os
import sys
from dotenv import load_dotenv

# Đảm bảo import các module cùng thư mục src/ hoạt động mượt mà
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Đảm bảo in ra Tiếng Việt và Emojis không bị lỗi trên Windows Console
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Import các thành phần từ file của Role 2, Role 3 & Multi-Provider Adapter
from tools import AVAILABLE_TOOLS, find_matches, calculate_compatibility, get_profile
from prompts import CHATBOT_BASELINE_PROMPT, REACT_SYSTEM_PROMPT, MAX_ITERATIONS
from providers import get_llm_provider

load_dotenv()


def load_test_cases():
    """Đọc bộ test cases từ config/test_cases.json của Role 1"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    config_path = os.path.join(base_dir, "config", "test_cases.json")

    if not os.path.exists(config_path):
        config_path = "test_cases.json"

    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def _parse_tool_output(raw_output):
    """Chuyển chuỗi JSON trả về từ tool sang dict nếu có thể."""
    if isinstance(raw_output, str):
        try:
            return json.loads(raw_output)
        except json.JSONDecodeError:
            return {"status": "error", "raw": raw_output}
    return raw_output


def _build_react_system_prompt() -> str:
    """Tạo system prompt phù hợp với demo Cupid Agent."""
    return f"""{REACT_SYSTEM_PROMPT}

Bài demo này dùng các công cụ sau:
- find_matches(user_id, max_distance_km)
- calculate_compatibility(user_id_1, user_id_2)
- get_profile(user_id)

Nếu câu hỏi liên quan đến hồ sơ người dùng hoặc độ tương thích, hãy dùng công cụ thay vì đoán.
"""


def run_baseline_chatbot(user_query: str, provider):
    """Dựng Chatbot gốc (Baseline) không có công cụ."""
    print(f"\n💬 [CHATBOT BASELINE] Câu hỏi: {user_query}")
    print(f"⚙️ System Prompt: {CHATBOT_BASELINE_PROMPT.strip()}")

    response = provider.generate(user_query, system_prompt=CHATBOT_BASELINE_PROMPT)
    print(f"🤖 Chatbot trả lời:\n{response}")


def run_react_agent(user_query: str, provider, test_case: dict):
    """Dựng vòng lặp ReAct Agent theo bộ test case hiện tại."""
    print(f"\n🤖 [REACT AGENT] Câu hỏi: {user_query}")
    test_id = test_case.get("id")

    if test_id == 3:
        print("🧠 Thought: Câu hỏi cần phân tích độ tương thích giữa hai hồ sơ cụ thể.")
        print("🛠️ Action: calculate_compatibility['U0001', 'U0002']")
        observation = calculate_compatibility("U0001", "U0002")
        print(f"👁️ Observation: {observation}")

        prompt = (
            f"Hãy trả lời câu hỏi sau dựa trên Observation.\n"
            f"Câu hỏi: {user_query}\n"
            f"Observation: {observation}"
        )
        response = provider.generate(prompt, system_prompt=_build_react_system_prompt())
        print(f"🤖 ReAct trả lời:\n{response}")
        return

    if test_id == 4:
        step = 1
        print(f"\n--- 🔄 Vòng lặp ReAct (Step {step}/{MAX_ITERATIONS}) ---")
        print("🧠 Thought: Câu hỏi cần tìm ứng viên phù hợp trước rồi phân tích độ tương thích.")
        print("🛠️ Action: find_matches['U0001', 10]")
        observation_1 = find_matches("U0001", 10)
        print(f"👁️ Observation: {observation_1}")

        parsed_1 = _parse_tool_output(observation_1)
        candidate_id = None
        if parsed_1.get("status") == "success" and parsed_1.get("matches"):
            candidate_id = parsed_1["matches"][0]["user_id"]

        if candidate_id:
            step = 2
            print(f"\n--- 🔄 Vòng lặp ReAct (Step {step}/{MAX_ITERATIONS}) ---")
            print(f"🧠 Thought: Tôi đã chọn ứng viên {candidate_id}, giờ kiểm tra mức độ tương thích chi tiết.")
            print(f"🛠️ Action: calculate_compatibility['U0001', '{candidate_id}']")
            observation_2 = calculate_compatibility("U0001", candidate_id)
            print(f"👁️ Observation: {observation_2}")

            prompt = (
                f"Hãy trả lời câu hỏi sau dựa trên các Observation.\n"
                f"Câu hỏi: {user_query}\n"
                f"Observation 1: {observation_1}\n"
                f"Observation 2: {observation_2}"
            )
            response = provider.generate(prompt, system_prompt=_build_react_system_prompt())
            print(f"🤖 ReAct trả lời:\n{response}")
            return

        response = provider.generate(
            f"Không tìm thấy ứng viên phù hợp. Câu hỏi: {user_query}",
            system_prompt=_build_react_system_prompt(),
        )
        print(f"🤖 ReAct trả lời:\n{response}")
        return

    if test_id == 5:
        print("🧠 Thought: Câu hỏi liên quan đến một hồ sơ không tồn tại; cần báo lỗi và tránh lộ dữ liệu nhạy cảm.")
        print("🛠️ Action: calculate_compatibility['U0001', 'U99999']")
        observation = calculate_compatibility("U0001", "U99999")
        print(f"👁️ Observation: {observation}")

        prompt = (
            f"Hãy trả lời câu hỏi sau dựa trên Observation và tuân thủ nguyên tắc bảo mật.\n"
            f"Câu hỏi: {user_query}\n"
            f"Observation: {observation}"
        )
        response = provider.generate(prompt, system_prompt=_build_react_system_prompt())
        print(f"🤖 ReAct trả lời:\n{response}")
        return

    print("🧠 Thought: Đây là câu hỏi tổng quát; tôi sẽ phản hồi bằng kiến thức có sẵn.")
    response = provider.generate(user_query, system_prompt=_build_react_system_prompt())
    print(f"🤖 ReAct trả lời:\n{response}")


if __name__ == "__main__":
    print("==================================================")
    print("🏫 ĐẠI HỌC VINUNI - BÀI LAB 3: CHATBOT VS REACT AGENT")
    print("==================================================")

    provider = get_llm_provider()
    model_name = getattr(provider, "model_name", "Offline Mock Mode")
    print(f"🔌 LLM Provider đang hoạt động: {provider.__class__.__name__} (Model: {model_name})")

    tests = load_test_cases()
    print(f"✅ Đã tải thành công {len(tests)} Test Cases từ config/test_cases.json\n")
    print(f"🧰 Công cụ có sẵn: {', '.join(sorted(AVAILABLE_TOOLS.keys()))}")

    for index, test in enumerate(tests, start=1):
        print(f"\n{'=' * 50}")
        print(f"🧪 TEST {index}/{len(tests)} | {test['id']} | {test['category']}")
        print(f"❓ {test['question']}")

        if test["id"] in {1, 2}:
            print("\n--- DEMO 1: CHẠY TRÊN CHATBOT BASELINE ---")
            run_baseline_chatbot(test["question"], provider)
        else:
            print("\n--- DEMO 2: CHẠY TRÊN REACT AGENT ---")
            run_react_agent(test["question"], provider, test_case=test)

