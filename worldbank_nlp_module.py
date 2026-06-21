import csv
import json
import requests
import re
import time
from difflib import get_close_matches


class WorldBankNLP:
    def __init__(self, config_path="config.txt", countries_file="countries.csv", indicators_file="indicators.csv",
                 key_name="deepseek_api_key"):
        """初始化 WorldBankNLP 模块，加载配置和数据。

        Args:
            config_path (str): API 密钥配置文件路径。
            countries_file (str): 国家代码 CSV 文件路径。
            indicators_file (str): 指标代码 CSV 文件路径。
            key_name (str): API 密钥名称。
        """
        self.config_path = config_path
        self.key_name = key_name
        self.countries_file = countries_file
        self.indicators_file = indicators_file
        self.api_url = "https://api.deepseek.com/v1/chat/completions"
        self.wb_base_url = "https://api.worldbank.org/v2/country"

        # 初始化数据存储
        self.countries = {}  # name.lower() -> code
        self.country_codes = set()
        self.indicators = {}  # name.lower() -> code
        self.indicator_codes = set()

        # 加载 API 密钥和数据
        self.api_key = self._load_api_key()
        self._load_data()

    def _load_api_key(self):
        """加载 API 密钥。"""
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith(self.key_name):
                        return line.split("=", 1)[1].strip()
            raise ValueError(f"未找到 API 密钥: {self.key_name}")
        except FileNotFoundError:
            print(f"[错误] 找不到配置文件: {self.config_path}")
            raise
        except Exception as e:
            print(f"[错误] 加载 API 密钥失败: {e}")
            raise

    def _load_data(self):
        """加载 countries.csv 和 indicators.csv 数据。"""
        try:
            # 加载 indicators.csv
            with open(self.indicators_file, "r", encoding="utf-8-sig", newline='') as f:
                reader = csv.reader(f)
                next(reader, None)  # 跳过 header
                for row in reader:
                    if len(row) >= 2:
                        code = row[0].strip().upper()
                        name = row[1].strip().lower()
                        if code and name:
                            self.indicators[name] = code
                            self.indicator_codes.add(code)
                        else:
                            print(f"[警告] 跳过无效指标行: code={code}, name={name}")
                    else:
                        print(f"[警告] 跳过格式错误的指标行: {row}")

            # 加载 countries.csv
            with open(self.countries_file, "r", encoding="utf-8-sig", newline='') as f:
                reader = csv.reader(f)
                next(reader, None)  # 跳过 header
                for row in reader:
                    if len(row) >= 2:
                        code = row[0].strip().upper()
                        name = row[1].strip().lower()
                        if code and name:
                            self.countries[name] = code
                            self.country_codes.add(code)
                        else:
                            print(f"[警告] 跳过无效国家行: code={code}, name={name}")
                    else:
                        print(f"[警告] 跳过格式错误的国家行: {row}")

        except FileNotFoundError as e:
            print(f"[错误] 找不到文件: {e}")
            raise
        except UnicodeDecodeError as e:
            print(f"[错误] 文件编码错误: {e}")
            raise
        except Exception as e:
            print(f"[错误] 加载数据时发生未知错误: {e}")
            raise

    def _extract_json_from_text(self, text):
        """从 DeepSeek API 响应中提取 JSON。"""
        try:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                json_str = match.group(0)
                return json.loads(json_str)
            raise ValueError("未能从模型返回中提取 JSON 对象")
        except Exception as e:
            print(f"[错误] JSON 解析失败: {e}\n原始文本: {text}")
            raise

    def _extract_parameters(self, nl_query):
        """通过 DeepSeek API 解析自然语言查询。"""

        def do_request():
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            prompt = (
                "你是一个用于世界银行 API 的参数生成助手，用户会输入自然语言请求，请你将其转换为下面这种 JSON 结构：\n"
                "{\n  \"country\": <国家代码，如 'CHN'>,\n  \"indicator\": <指标代码，如 'NY.GDP.MKTP.CD'>,\n  \"start\": <起始年份，如 '2010'>,\n  \"end\": <结束年份，如 '2020'>\n}\n"
                "要求：\n"
                "- 所有字段必须提供，即使用户未明确说明；\n"
                "- indicator 必须是你猜测的一个真实指标代码；不需要中文描述；\n"
                "- 不允许输出解释、注释或自然语言说明；只输出 JSON 格式。"
            )
            payload = {
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": nl_query}
                ]
            }
            response = requests.post(self.api_url, headers=headers, json=payload, timeout=10)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            return self._extract_json_from_text(content)

        max_retries = 10
        for attempt in range(1, max_retries + 1):
            try:
                return do_request()
            except Exception as e:
                print(f"[重试 {attempt}/{max_retries}] 错误：{e}")
                time.sleep(1)
        print("[错误] 参数提取失败：超过最大重试次数")
        return None

    def _resolve_country_code(self, code_or_name):
        """解析国家代码或名称。"""
        if not code_or_name:
            return "CHN"

        code = code_or_name.strip().upper()
        if code in self.country_codes:
            return code

        name = code_or_name.strip().lower()
        if name in self.countries:
            return self.countries[name]

        closest = get_close_matches(name, self.countries.keys(), n=1, cutoff=0.5)
        if closest:
            return self.countries[closest[0]]

        closest = get_close_matches(code.lower(), self.countries.keys(), n=1, cutoff=0.5)
        if closest:
            return self.countries[closest[0]]

        return "CHN"

    def _resolve_indicator_code(self, ai_code):
        """解析指标代码。"""
        ai_code = ai_code.strip().upper()
        if ai_code in self.indicator_codes:
            return ai_code
        closest = get_close_matches(ai_code, self.indicator_codes, n=1, cutoff=0.3)
        if closest:
            return closest[0]
        return "SP.POP.TOTL"

    def _build_url(self, country_code, indicator_code, start_year, end_year):
        """构建 World Bank API URL。"""
        return f"{self.wb_base_url}/{country_code}/indicator/{indicator_code}?format=json&date={start_year}:{end_year}"

    def _query_worldbank(self, url):
        """调用 World Bank API。"""

        def do_request():
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            return response.json()

        max_retries = 10
        for attempt in range(1, max_retries + 1):
            try:
                return do_request()
            except Exception as e:
                print(f"[重试 {attempt}/{max_retries}] 错误：{e}")
                time.sleep(1)
        return {"error": "超过最大重试次数", "url": url}

    def query(self, nl_query):
        """处理自然语言查询，返回 World Bank API 结果。

        Args:
            nl_query (str): 自然语言查询，例如“我想要2023年美国的GDP”。

        Returns:
            dict: World Bank API 返回的 JSON 数据，或错误信息。
        """
        # 解析自然语言
        params = self._extract_parameters(nl_query)
        if not params:
            return {"error": "无法解析自然语言查询"}

        # 匹配国家代码
        ccode = self._resolve_country_code(params.get("country", ""))

        # 匹配指标代码
        icode = self._resolve_indicator_code(params.get("indicator", ""))

        # 请求数据
        start = params.get("start", "2010")
        end = params.get("end", "2022")
        url = self._build_url(ccode, icode, start, end)
        result = self._query_worldbank(url)

        return result


if __name__ == "__main__":
    # CLI 示例
    try:
        nlp = WorldBankNLP()
        print("请输入你的自然语言请求：")
        user_query = input("→ ")

        print("【1/4】解析自然语言...")
        params = nlp._extract_parameters(user_query)
        print("→ 解析结果:", params)
        if not params:
            exit(1)

        print("\n【2/4】匹配国家代码...")
        ccode = nlp._resolve_country_code(params.get("country", ""))
        print("→ 匹配的国家代码:", ccode)

        print("\n【3/4】使用 AI 指标代码模糊匹配真实指标...")
        icode = nlp._resolve_indicator_code(params.get("indicator", ""))
        print("→ 使用指标代码:", icode)

        print("\n【4/4】请求数据...")
        start = params.get("start", "2010")
        end = params.get("end", "2022")
        url = nlp._build_url(ccode, icode, start, end)
        print("→ 请求 URL:", url)

        result = nlp._query_worldbank(url)
        print("→ 返回结果:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except Exception as e:
        print(f"[错误] 运行失败: {e}")