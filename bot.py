import telebot
import requests
import json
from worldbank_nlp_module import WorldBankNLP  # 假设这是您的模块文件名

# 从 config.txt 加载 API 密钥
def load_api_key(path="config.txt", key_name="deepseek_api_key"):
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.startswith(key_name):
                return line.split("=", 1)[1].strip()
    raise ValueError(f"未找到 API 密钥: {key_name}")

DEEPSEEK_API_KEY = load_api_key("config.txt", "deepseek_api_key")
TELEGRAM_API_KEY = load_api_key("config.txt", "telegermkey")  # 从 config.txt 获取
bot = telebot.TeleBot(TELEGRAM_API_KEY)
wb_nlp = WorldBankNLP()


def get_natural_language_response(data):
    """
    使用 DeepSeek API 将 World Bank 数据转换为自然语言。
    """
    url = "https://api.deepseek.com/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
    }
    prompt = (
        "将以下世界银行数据转换为易于理解的自然语言文本：\n"
        f"{json.dumps(data, indent=2, ensure_ascii=False)}\n"
        "请用简洁明了的语言概括数据的关键信息。"
    )
    payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": prompt}],
    }
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=20)
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return content.strip()
    except requests.exceptions.RequestException as e:
        return f"DeepSeek API 请求失败: {e}"
    except json.JSONDecodeError as e:
        return f"DeepSeek API 响应解析错误: {e}"
    except KeyError as e:
        return f"DeepSeek API 响应格式错误: {e}"


def get_worldbank_data(user_query):
    """
    处理用户查询，从世界银行获取数据，并使用 DeepSeek 转换为自然语言。
    """
    try:
        result = wb_nlp.query(user_query)  # 使用您提供的单一接口
        if "error" in result:
            return f"从 World Bank API 获取数据时出错: {result['error']}"
        if isinstance(result, list) and len(result) > 1:
            data = result[1]  # 实际数据在列表的第二个元素
            if not data:
                return "没有找到相关数据。"
            natural_language_response = get_natural_language_response(data)
            return natural_language_response
        else:
            return "未能获得有效数据。"
    except Exception as e:
        return f"处理查询时发生错误: {str(e)}"


@bot.message_handler(commands=["start", "help"])
def send_welcome(message):
    bot.reply_to(
        message,
        """
    你好！ 欢迎使用 World Bank 数据查询机器人。
    请发送你想要查询的内容，例如：
    “中国2020年的GDP是多少？”
    我会尝试为你找到相关数据。
    """,
    )


@bot.message_handler(func=lambda message: True)
def echo_all(message):
    response = get_worldbank_data(message.text)
    bot.reply_to(message, response)


if __name__ == "__main__":
    print("Bot 正在运行...")
    bot.infinity_polling()