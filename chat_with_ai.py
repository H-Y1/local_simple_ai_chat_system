import json
import requests
from openai import OpenAI

def chat_with_ai(messages: list[object], api_key: str, selected_ai_model: str, temperature: float, thinking: int):
	# print(messages)
	if "deepseek" in selected_ai_model.lower():
		return chat_with_deepseek(messages, api_key, selected_ai_model, temperature, thinking)
	elif "doubao" in selected_ai_model.lower():
		return chat_with_doubao(messages, api_key, selected_ai_model, temperature, thinking)
	elif "qwen" in selected_ai_model.lower():
		return chat_with_qwen(messages, api_key, selected_ai_model, temperature, thinking)
	elif "kimi" in selected_ai_model.lower():
		return chat_with_kimi(messages, api_key, selected_ai_model, 1, thinking)
	elif "minimax" in selected_ai_model.lower():
		return chat_with_minimax(messages, api_key, selected_ai_model, temperature, thinking)
	elif "glm" in selected_ai_model.lower():
		return chat_with_glm(messages, api_key, selected_ai_model, 1.0 , thinking)
	else:
		return ["作者没有配置该模型！"]

def chat_with_deepseek(messages: list[object], api_key: str, selected_ai_model: str, temperature: float, thinking : int):
	extra_body = {
		"thinking": {"type": "disabled"}  # 关闭思考，直接回答
	}
	if thinking > 0:
		extra_body["thinking"]["type"] = "enabled"
	return chat_template_with_response("https://api.deepseek.com/chat/completions", messages, api_key, selected_ai_model, temperature, thinking)

def chat_with_minimax(messages: list[object], api_key: str, selected_ai_model: str, temperature: float, thinking: int):
	# 这个模型关不了深度思考
	data = {
		"model": selected_ai_model,
		"messages": messages,
		"stream": False,
		"extra_body":{"thinking": {"type": "enable"}}
	}
	if thinking > 0:
		data["extra_body"]["thinking"]["type"] = "enable"
	headers = {
		"Content-Type": "application/json",
		"Authorization": f"Bearer {api_key}"
	}
	try:
		response = requests.post("https://api.minimaxi.com/v1/text/chatcompletion_v2", json=data, headers=headers)
		response.raise_for_status()	
		result = response.json()
		# show_token_info(result)
		if thinking > 0:
			return [result["choices"][0]["message"]["content"], result["choices"][0]["message"]["reasoning_content"]]
		else:
			return [result["choices"][0]["message"]["content"]]
	except requests.exceptions.RequestException as e:
		return [f"请求错误: {e}"]
	except (KeyError, json.JSONDecodeError) as e:
		return [f"解析响应失败: {e}"]


def chat_with_glm(messages: list[object], api_key: str, selected_ai_model: str, temperature: float, thinking : int):
	return chat_template_with_response("https://open.bigmodel.cn/api/paas/v4/chat/completions", messages, api_key, selected_ai_model, 1.0, thinking)

	
def chat_with_doubao(messages: list[object], api_key: str, selected_ai_model: str, temperature: float, thinking : int):
	extra_body = {
		"thinking": {"type": "disabled"}  # 关闭思考，直接回答
	}
	if thinking > 0:
		extra_body["thinking"]["type"] = "enabled"
		extra_body["reasoning_effort"] = "medium"
		if thinking > 1:
			extra_body["reasoning_effort"] = "high"
	return chat_template_with_openai(messages, api_key, selected_ai_model, "https://ark.cn-beijing.volces.com/api/v3", temperature, extra_body)

def chat_with_qwen(messages: list[object], api_key: str, selected_ai_model: str, temperature: float, thinking : int):
	# thinking = min(1, thinking)
	# 如果开启深度思考，则修改参数
	extra_body = {
		"thinking": {"type": "disabled"}  # 关闭思考，直接回答
	}
	if thinking > 0:
		extra_body["thinking"]["type"] = "enabled"
		extra_body["reasoning_effort"] = "medium"
		if thinking > 1:
			extra_body["reasoning_effort"] = "xhigh"
	return chat_template_with_openai(messages, api_key, selected_ai_model, "https://dashscope.aliyuncs.com/compatible-mode/v1", temperature, extra_body)

def chat_with_kimi(messages: list[object], api_key: str, selected_ai_model: str, temperature: float, thinking : int):
	# 没有max思考模式
	# thinking = min(1, thinking)
	# 如果开启深度思考，则修改参数
	temperature = 0.6
	extra_body = {
		"thinking": {"type": "disabled"}  # 关闭思考，直接回答
	}
	if thinking > 0:
		extra_body["thinking"]["type"] = "enabled"
		temperature = 1
	return chat_template_with_openai(messages, api_key, selected_ai_model, "https://api.moonshot.cn/v1", temperature, extra_body)

def chat_template_with_response(url: str, messages: list[object], api_key: str, selected_ai_model: str, temperature: float, thinking : int):
	result = ""
	# 我知道这个模板可能不太通用？但是目前就是Deepseek和GLM调用，而且thinking接口一致，我就懒得改了，反正只是我个人开发的，懒得优化了
	headers = {
		"Authorization": f"Bearer {api_key}",
		"Content-Type": "application/json"
	}
	data = {
		"model": selected_ai_model,
		"messages": messages,
		"stream": False,
		"extra_body":{"thinking": {"type": "disabled"}}
	}
	# 如果开启深度思考，则修改参数
	if thinking > 0:
		data["extra_body"]["thinking"]["type"] = "enable"
		if thinking > 1:
			data["extra_body"]["reasoning_effort"] = "max"
	
	try:
		response = requests.post(url, headers=headers, json=data)
		#response.raise_for_status()
		result = response.json()
		# 输出展示token消耗
		show_token_info(result)
		if thinking > 0 and "reasoning_content" in result["choices"][0]["message"]:
			return [result["choices"][0]["message"]["content"], result["choices"][0]["message"]["reasoning_content"]]
		else:
			return [result["choices"][0]["message"]["content"]]
	except requests.exceptions.RequestException as e:
		return [f"请求错误: {e}，{result}"]
	except (KeyError, json.JSONDecodeError) as e:
		return [f"解析响应失败: {e}，{result}"]

def chat_template_with_openai(messages: list[object], api_key: str, selected_ai_model: str, base_url: str, temperature: float, extra_body: object):
	client = OpenAI(
		api_key=api_key,
		base_url= base_url,
	)
	completion = ""
	try:
		completion = client.chat.completions.create(
			model=selected_ai_model,
			messages=messages,
			stream=False,
			temperature = temperature,
			extra_body = extra_body
		)
		show_token_info_openai(completion)
		
		if extra_body["thinking"]["type"] == "enabled":
			return [completion.choices[0].message.content,completion.choices[0].message.reasoning_content]
		else:
			return [completion.choices[0].message.content]
	except Exception as e:
		return [f"错误: {e}，{completion}"]
	

def show_token_info(response):
	if "usage" in response:
		try:
			cache_rate = ((int)(response["usage"]["prompt_cache_hit_tokens"]) * 100) / (int)(response["usage"]["total_tokens"])
			print(f'token信息：输入 - {response["usage"]["prompt_tokens"]},输出 - {response["usage"]["completion_tokens"]}，总token - {response["usage"]["total_tokens"]},缓存命中率 - {cache_rate}%')
		except Exception as e:
			print [f"错误: {e}"]
		

def show_token_info_openai(response):
	
	try:
		cache_rate = ((int)(response.usage.prompt_tokens_details.cached_tokens) * 100) / (int)(response.usage.total_tokens)
		print(f'token信息：输入 - {response.usage.prompt_tokens},输出 - {response.usage.completion_tokens}，总token - {response.usage.total_tokens},缓存命中率 - {cache_rate}%')
	except Exception as e:
		print [f"错误: {e}"]
