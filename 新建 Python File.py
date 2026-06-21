import worldbank_nlp_module
params = worldbank_nlp_module.extract_parameters_from_nl("我想要中国2023年GDP")
url = worldbank_nlp_module.build_worldbank_url(
    worldbank_nlp_module.resolve_country_code(params["country"]),
    worldbank_nlp_module.resolve_indicator_code(params["indicator"]),
    params["start"], params["end"]
)
print(worldbank_nlp_module.query_worldbank_api(url))