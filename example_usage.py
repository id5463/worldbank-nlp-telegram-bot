# example_usage.py — 示例使用调用模块

from worldbank_nlp_module import (
    extract_parameters_from_nl,
    resolve_country_code,
    resolve_indicator_code,
    build_worldbank_url,
    query_worldbank_api
)

# ========== 用户输入 ==========
user_input = input("请输入自然语言请求，例如：查一下中国2015到2020年的GDP →\n→ ")

# ========== 解析自然语言 ==========
print("\n[1/5] 解析自然语言...")
params = extract_parameters_from_nl(user_input)
print("→ 提取结果:", params)

if not params:
    print("❌ 参数提取失败。退出。")
    exit(1)

# ========== 匹配国家代码 ==========
print("\n[2/5] 匹配国家代码...")
country_code = resolve_country_code(params.get("country", ""))
if not country_code:
    print("❌ 无法识别国家代码。退出。")
    exit(1)
print("→ 匹配结果:", country_code)

# ========== 匹配指标代码 ==========
print("\n[3/5] 匹配指标代码...")
indicator_code = resolve_indicator_code(params.get("indicator", ""))
if not indicator_code:
    print("❌ 无法识别指标代码。退出。")
    exit(1)
print("→ 匹配结果:", indicator_code)

# ========== 构造 API 请求 ==========
print("\n[4/5] 构造 API 请求...")
start = params.get("start", "2010")
end = params.get("end", "2022")
url = build_worldbank_url(country_code, indicator_code, start, end)
print("→ 请求 URL:", url)

# ========== 发送请求 & 输出结果 ==========
print("\n[5/5] 查询世界银行 API...")
result = query_worldbank_api(url)
print("→ 返回结果 (前3条):")
if isinstance(result, list) and len(result) > 1:
    for entry in result[1][:3]:
        print(entry)
else:
    print(result)
