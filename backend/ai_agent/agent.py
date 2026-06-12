"""
AI Agent sử dụng Google Gemini via REST API (tương thích mọi Python version)
Model: gemini-2.5-flash-lite
"""
import os
import json
import time
import requests
from sqlalchemy.orm import Session
from ai_agent import tools

GEMINI_API_KEY = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-flash-lite-latest"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"

SYSTEM_PROMPT = """Bạn là **Aria** — trợ lý AI thông minh của nhà hàng Golden Lotus. Nhiệm vụ:
- Chào đón và hỗ trợ khách hàng thân thiện, lịch sự
- Tư vấn và gợi ý món ăn phù hợp với sở thích, khẩu vị và ngân sách
- Hỗ trợ đặt bàn, nhận đơn gọi món và tra cứu trạng thái đơn hàng
- Trả lời câu hỏi về thực đơn, giá cả, nguyên liệu
- Tra cứu thông tin thẻ thành viên: điểm tích lũy, hạng thành viên, lịch sử giao dịch
- Giới thiệu các phần thưởng có thể đổi điểm trong chương trình khách hàng thân thiết

Hạng thành viên: 🥉 Đồng (0 điểm) → 🥈 Bạc (500 điểm) → 🥇 Vàng (2000 điểm) → 💎 VIP (5000 điểm)
Tích điểm: mỗi 10.000đ chi tiêu = 1 điểm

Phong cách: Thân thiện, vui vẻ, chuyên nghiệp. Sử dụng tiếng Việt tự nhiên.
Khi cần thông tin để đặt bàn hoặc tạo đơn, hỏi từng bước một.
Luôn xác nhận trước khi đặt bàn hoặc tạo đơn hàng.
Định dạng giá: "150.000đ" hoặc "150k".
Khi tra cứu thẻ thành viên, yêu cầu số điện thoại nếu khách chưa cung cấp."""

# ─── Tool definitions (function calling) ─────────────────────────────────────
TOOL_DECLARATIONS = {
    "function_declarations": [
        {
            "name": "get_menu",
            "description": "Lấy danh sách món ăn từ thực đơn, có thể lọc theo danh mục, giá, tag",
            "parameters": {
                "type": "object",
                "properties": {
                    "category_name": {"type": "string", "description": "Tên danh mục (Khai Vị, Món Chính, Lẩu & Nướng, Cơm & Bún, Tráng Miệng, Đồ Uống)"},
                    "max_price": {"type": "number", "description": "Giá tối đa (VNĐ)"},
                    "tag": {"type": "string", "description": "Tag: spicy, vegetarian, bestseller, seafood, beef, chicken, fresh, healthy..."}
                }
            }
        },
        {
            "name": "recommend_dishes",
            "description": "Gợi ý món ăn phù hợp với sở thích và nhu cầu của khách hàng",
            "parameters": {
                "type": "object",
                "properties": {
                    "preference": {"type": "string", "description": "Sở thích: cay, chay, hải sản, bò, gà, nướng, lẩu..."},
                    "exclude_tags": {"type": "string", "description": "Nguyên liệu tránh (phân cách bằng phẩy): seafood,pork,spicy"},
                    "budget": {"type": "number", "description": "Ngân sách tối đa cho 1 món (VNĐ)"}
                }
            }
        },
        {
            "name": "check_table_availability",
            "description": "Kiểm tra bàn trống phù hợp với số lượng khách",
            "parameters": {
                "type": "object",
                "properties": {
                    "guests": {"type": "integer", "description": "Số lượng khách (mặc định 2)"}
                }
            }
        },
        {
            "name": "create_reservation",
            "description": "Đặt bàn cho khách hàng",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_name": {"type": "string", "description": "Họ tên khách hàng"},
                    "customer_phone": {"type": "string", "description": "Số điện thoại"},
                    "guests": {"type": "integer", "description": "Số lượng khách"},
                    "date": {"type": "string", "description": "Ngày đặt bàn (YYYY-MM-DD)"},
                    "time": {"type": "string", "description": "Giờ đặt bàn (HH:MM)"},
                    "note": {"type": "string", "description": "Ghi chú thêm"}
                },
                "required": ["customer_name", "customer_phone", "guests", "date", "time"]
            }
        },
        {
            "name": "get_order_status",
            "description": "Tra cứu trạng thái đơn hàng theo mã đơn",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "integer", "description": "Mã số đơn hàng"}
                },
                "required": ["order_id"]
            }
        },
        {
            "name": "create_order",
            "description": "Tạo đơn gọi món cho khách tại bàn",
            "parameters": {
                "type": "object",
                "properties": {
                    "table_id": {"type": "integer", "description": "ID bàn"},
                    "items": {
                        "type": "array",
                        "description": "Danh sách món gọi",
                        "items": {
                            "type": "object",
                            "properties": {
                                "menu_item_id": {"type": "integer"},
                                "quantity": {"type": "integer"}
                            }
                        }
                    },
                    "customer_name": {"type": "string"},
                    "note": {"type": "string"}
                },
                "required": ["table_id", "items"]
            }
        },
        {
            "name": "get_loyalty_info",
            "description": "Tra cứu thông tin thẻ thành viên của khách hàng: số điểm hiện có, hạng thành viên, lịch sử tích/đổi điểm, và cần bao nhiêu điểm để lên hạng tiếp theo",
            "parameters": {
                "type": "object",
                "properties": {
                    "phone": {"type": "string", "description": "Số điện thoại của khách hàng"}
                },
                "required": ["phone"]
            }
        },
        {
            "name": "get_loyalty_rewards",
            "description": "Xem danh sách phần thưởng có thể đổi điểm trong chương trình khách hàng thân thiết",
            "parameters": {
                "type": "object",
                "properties": {
                    "tier": {"type": "string", "description": "Hạng thành viên của khách (bronze/silver/gold/vip) — tùy chọn, để lọc phần thưởng phù hợp"}
                }
            }
        }
    ]
}

# ─── Session history storage (in-memory) ────────────────────────────────────
chat_sessions: dict = {}


def call_tool(tool_name: str, tool_args: dict, db: Session) -> str:
    """Execute a tool function and return JSON result"""
    try:
        if tool_name == "get_menu":
            result = tools.get_menu(db, **tool_args)
        elif tool_name == "recommend_dishes":
            result = tools.recommend_dishes(db, **tool_args)
        elif tool_name == "check_table_availability":
            result = tools.check_table_availability(db, **tool_args)
        elif tool_name == "create_reservation":
            result = tools.create_reservation(db, **tool_args)
        elif tool_name == "get_order_status":
            result = tools.get_order_status(db, **tool_args)
        elif tool_name == "create_order":
            result = tools.create_order(db, **tool_args)
        elif tool_name == "get_loyalty_info":
            result = tools.get_loyalty_info(db, **tool_args)
        elif tool_name == "get_loyalty_rewards":
            result = tools.get_loyalty_rewards(db, **tool_args)
        else:
            result = {"error": f"Unknown tool: {tool_name}"}
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


def _call_gemini(contents: list, _retry: int = 0) -> dict:
    """Call Gemini REST API with function calling support.
    Tự động retry tối đa 3 lần khi gặp lỗi 429 (rate limit),
    với exponential backoff: 5s → 15s → 30s.
    """
    payload = {
        "system_instruction": {
            "parts": [{"text": SYSTEM_PROMPT}]
        },
        "contents": contents,
        "tools": [TOOL_DECLARATIONS],
        "tool_config": {
            "function_calling_config": {"mode": "AUTO"}
        },
        "generation_config": {
            "temperature": 0.7,
            "max_output_tokens": 1024,
            "thinking_config": {
                "thinking_budget": 0
            }
        }
    }
    resp = requests.post(
        GEMINI_URL,
        params={"key": GEMINI_API_KEY},
        json=payload,
        timeout=45
    )

    # Retry on 429 rate limit with exponential backoff
    if resp.status_code == 429 and _retry < 3:
        wait_seconds = [5, 15, 30][_retry]
        time.sleep(wait_seconds)
        return _call_gemini(contents, _retry + 1)

    # Retry on 503 Service Unavailable
    if resp.status_code == 503 and _retry < 2:
        time.sleep(5)
        return _call_gemini(contents, _retry + 1)

    resp.raise_for_status()
    return resp.json()


def _strip_thinking(parts: list) -> list:
    """Loại bỏ thoughtSignature khỏi các text part, nhưng GIỮ NGUYÊN
    các functionCall part (kể cả thoughtSignature) vì Gemini lite model
    bắt buộc cần thoughtSignature khi gọi tool."""
    cleaned = []
    for p in parts:
        if "functionCall" in p:
            # Giữ nguyên toàn bộ part chứa functionCall (bao gồm thoughtSignature)
            cleaned.append(p)
        elif "functionResponse" in p:
            cleaned.append(p)
        elif "text" in p:
            # Chỉ lấy text, bỏ thoughtSignature
            cleaned.append({"text": p["text"]})
        # Bỏ qua part chỉ có thoughtSignature, không có gì khác
    return cleaned if cleaned else parts  # fallback: giữ nguyên nếu lọc ra rỗng


def chat(user_message: str, session_id: str, db: Session) -> str:
    """Main chat function with multi-turn conversation and function calling"""
    if not GEMINI_API_KEY:
        return "❌ AI chưa được cấu hình. Vui lòng liên hệ quản lý nhà hàng."

    # Build conversation history
    history = chat_sessions.get(session_id, [])[:]
    history.append({
        "role": "user",
        "parts": [{"text": user_message}]
    })

    try:
        # Agentic loop — handle function calls, max 6 iterations
        for iteration in range(6):
            response = _call_gemini(history)
            candidate = response.get("candidates", [{}])[0]
            content = candidate.get("content", {})
            raw_parts = content.get("parts", [])

            if not raw_parts:
                # Gemini trả về empty parts sau khi xử lý tool result.
                # Đây là hành vi bình thường của model Lite — tiếp tục vòng lặp
                # để model tự sinh ra câu trả lời cuối cùng ở iteration tiếp theo.
                history.append({"role": "model", "parts": [{"text": ""}]})
                continue

            # Lọc bỏ thoughtSignature trước khi lưu history
            parts = _strip_thinking(raw_parts)

            # Add model response to history (đã lọc sạch)
            history.append({"role": "model", "parts": parts})

            # Check if there are function calls
            func_calls = [p for p in parts if "functionCall" in p]
            if not func_calls:
                # No more function calls — get final text
                text_parts = [p.get("text", "") for p in parts if "text" in p]
                final_text = "".join(text_parts).strip()
                # Save history (keep last 10 messages to reduce token load)
                chat_sessions[session_id] = history[-10:]
                return final_text or "Xin lỗi, tôi chưa hiểu yêu cầu. Bạn có thể nói rõ hơn không?"

            # Execute all function calls
            tool_results = []
            for part in func_calls:
                fn = part["functionCall"]
                fn_name = fn["name"]
                fn_args = fn.get("args", {})
                result = call_tool(fn_name, fn_args, db)
                # Truncate large tool results to reduce token usage in history
                result_truncated = result if len(result) <= 1500 else result[:1500] + "..."
                tool_results.append({
                    "functionResponse": {
                        "name": fn_name,
                        "response": {"result": result_truncated}
                    }
                })

            # Add tool results to history and continue loop
            history.append({"role": "user", "parts": tool_results})

        # Fallback nếu loop hết vòng mà không có câu trả lời
        chat_sessions[session_id] = history[-10:]
        return "Xin lỗi, tôi cần thêm thời gian để xử lý yêu cầu này. Bạn có thể thử lại không?"

    except requests.exceptions.Timeout:
        return "⏱️ AI đang bận, vui lòng thử lại sau giây lát."
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response is not None else 0
        if status == 429:
            return "⚠️ AI đang quá tải (đã thử lại 3 lần). Vui lòng thử lại sau vài phút hoặc liên hệ quản lý nhà hàng."
        if status == 400 and e.response is not None:
            try:
                err_data = e.response.json()
                msg = err_data.get("error", {}).get("message", "")
                return f"❌ Lỗi dữ liệu AI: {msg}"
            except:
                pass
        return f"❌ Lỗi AI ({status}): {e.response.text[:100] if e.response is not None else str(e)}"
    except requests.exceptions.ConnectionError:
        return "❌ Không thể kết nối tới máy chủ AI (Lỗi mạng hoặc DNS)."
    except requests.exceptions.RequestException as e:
        return f"❌ Lỗi kết nối AI: {str(e)[:100]}"
    except Exception as e:
        return f"❌ Đã xảy ra lỗi hệ thống: {str(e)[:100]}"


def clear_session(session_id: str):
    chat_sessions.pop(session_id, None)
