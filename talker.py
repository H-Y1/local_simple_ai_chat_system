import subprocess
import tkinter as tk
from tkinter import messagebox
import json
import requests
import chat_with_ai
from PIL import Image, ImageTk
from setting_base import SettingBase
from save_query import SaveQuery
from memory_fragment import MemoryFragment
import glob
import os
import threading


"""
点进来了？我知道下面写的是屎山，但是，你就说能不能跑吧……我也懒得分文件整理了。
用记事本写的代码，而且分文件可能会更麻烦，主要我本来以为不大就懒得开pyCharm写了。
好吧主要是我自己想玩就懒得花太多心思在代码整理规划上了，最开始只是想写个小小的对话插件，结果不知不觉就几百行了？我当初是当Demo写的，根本没想到会写了这么多？。
		-- 作者：幻焰极光
"""

"""
AI上下文格式：
system	设定AI的角色、行为、回答风格	告诉模型“你是谁”、“该怎么回答”
user	用户输入的消息	用户的问题或指令
assistant	AI生成回复消息	保存历史对话，用于多轮对话
tool	工具调用的结果	函数调用(function calling)场景
"""

# 初始的通用变量
# 模型列表
all_model_list =  ["deepseek-v4-flash","deepseek-v4-pro","deepseek-chat","doubao-seed-2-0-mini-260215","doubao-seed-character-251128","qwen3.6-max-preview","kimi-k2.6","kimi-k2.5","MiniMax-M2.7-highspeed"]
# 上下文
contents: list[object] = []
# 字体
use_font = "Arial"
# use_font = "宋体"
# 已知图片列表
already_config_image = []

# 决定多少上下文的时候需要优化和记忆总结[注意：一次user+ai的对话是2个次数]
MAX_CONTENTS_COUNT:int = 18
# 进行记忆的时候，上下文筛选数量[注意：一次user+ai的对话是2个次数]
MEMORY_CONTENTS_COUNT:int = 10
# 发送对话的时候，携带的上下文总数[注意：一次user+ai的对话是2个次数]
SEND_MESSAGE_CONTENTS_COUNT:int = 18

user_nickname = "user"
ai_nickname = "AI"
talk_split_symbols_before_user = "======================================================="
reasoning_content_symbols = "##************************************************************##"
# 知识
knowledge = {}

width = 1200
height = 825

img_width = 365
img_height = 650

# 是否使用图片？默认0
is_use_image = 0
# 正在引用图片
using_image = None

# 当前的加载文件名
loading_file_name = ""
# 正在使用的图片名
using_img_name = ""

# 设置类
setting_base = SettingBase(use_font)
save_query = SaveQuery(use_font)
memory_fragment = MemoryFragment(200)

def get_contents(contents):
	return_contents = []
	for content in contents:
		return_contents.append({"role":content["role"],"content":content["content"]})
	return return_contents

# 初始化模型列表
def init_model_list():
	global all_model_list
	file: str = "model_list.txt"
	temp_all_model_list = []
	with open(file, "r", encoding="utf-8") as f:
		for line in f:
			content = line.strip()
			if len(content) > 2:
				temp_all_model_list.append(content)
	if len(temp_all_model_list) > 1:
		all_model_list = temp_all_model_list

# 加载背景图片
def load_background(show_img_path: str):
	global loading_file_name
	if loading_file_name == "":
		return
	if os.path.exists(f"saves/roles/{loading_file_name}/{show_img_path}"):
		show_img_path = f"saves/roles/{loading_file_name}/{show_img_path}"
	
	img = Image.open(show_img_path)
	img = img.resize((img_width, img_height))
	bg_photo = ImageTk.PhotoImage(img)
	# 删除背景
	if canvas.bg_item is not None:
		canvas.delete(canvas.bg_item)
	# 画背景（关键：保存引用，防止被垃圾回收）
	canvas.bg_image = bg_photo  # 保存引用！
	canvas.bg_item = canvas.create_image(0, 0, anchor='nw', image=bg_photo)

def save_query_windows():
	global setting_base
	save_query.open_settings(root)
	if save_query.save_file_name:
		file_entry.delete(0, tk.END)
		file_entry.insert(tk.END, save_query.save_file_name)
		load()
	
		
	
def base_setting():
	global setting_base
	setting_base.open_settings(root)

# 输出上下文到窗口
def output_contents_to_view():
	global contents
	if len(contents) < 0:
		return
	output_text.delete("1.0", tk.END)
	for msg in contents:
		if msg["role"] == "user":
			if len(output_text.get("1.0", tk.END)) > 1:
				output_text.insert(tk.END, '\n' + talk_split_symbols_before_user + '\n')
			output_text.insert(tk.END, f'{user_nickname}：{msg["content"]}' + '\n\n')
		if msg["role"] == "assistant":
			output_text.insert(tk.END, f'{ai_nickname}：')
			if setting_base.get_show_thinking_content() == 1 and "reasoning_content" in msg:
				output_text.insert(tk.END, "\n" + reasoning_content_symbols + "\n" + f'深度思考：{msg["reasoning_content"]}' + "\n" + reasoning_content_symbols + '\n')
			output_text.insert(tk.END, f'{msg["content"]}' + '\n\n')
	output_text.see(tk.END)

def revoke():
	global contents
	if len(contents) < 1:
		return
	contents = contents[:-1]
	output_contents_to_view()

# 修改对话
def modify_say():
	# 如果记录本就是空的，则重说无法调用
	global contents
	if len(contents) < 1:
		return
	modify_text_content = output_text.get("1.0", tk.END)
	len_befor_modify = len(contents)
	split_special_symbols = "M4Fmgx84-+U#r_1FMOlQ@@$##"
	
	# 插入分割符号
	modify_text_content = modify_text_content.replace("\n" + f"{ai_nickname}：", f"{split_special_symbols}")
	if user_nickname != ai_nickname:
		modify_text_content = modify_text_content.replace("\n" + f"{user_nickname}：", f"{split_special_symbols}").strip("\n")
	# 特殊处理首行的内容
		if modify_text_content[:len(ai_nickname)] == ai_nickname:
			modify_text_content = modify_text_content[len(ai_nickname) + 1:]
		elif modify_text_content[:len(user_nickname)] == user_nickname:
			modify_text_content = modify_text_content[len(user_nickname) + 1:]
	
	modify_text_content_list = modify_text_content.split(split_special_symbols)
	
	if len(modify_text_content_list) == len(contents):
		for i in range(len(modify_text_content_list)):
			text = modify_text_content_list[i].split("\n" + talk_split_symbols_before_user)[0].strip("\n")
			reasoning_content = ""
			if reasoning_content_symbols in text:
				text_split = text.split(reasoning_content_symbols)
				if len(text_split) != 3:
					messagebox.showinfo("提示", "上下文段落数量和修改后文本段落数量或者结构不一致，无法继续修改对话内容")
					return
				reasoning_content = text_split[1][6:].strip("\n")
				text = text_split[2].strip("\n")
				contents[i]["reasoning_content"] = reasoning_content
			contents[i]["content"] = text
			if setting_base.get_show_thinking_content() == 1 and reasoning_content == "" and "reasoning_content" in contents[i]:
				del contents[i]["reasoning_content"]
		messagebox.showinfo("提示", "修改成功")
	else:
		messagebox.showinfo("提示", "上下文段落数量和修改后文本段落数量或者结构不一致，无法重新修改对话内容")

	output_contents_to_view()
	

# 灵感回复
def inspiration_reply():
	def reply():
		thread = threading.Thread(target=reply_run)
		thread.daemon = True
		thread.start()
		
	def reply_run():
		ok_btn.config(state = tk.DISABLED)
		refresh_btn.config(state = tk.DISABLED)
		select_text_1.delete("1.0", tk.END)
		select_text_2.delete("1.0", tk.END)
		select_text_3.delete("1.0", tk.END)
		select_text_4.delete("1.0", tk.END)
		select_text_1.insert(tk.END,"正在思考中……")
		select_text_2.insert(tk.END,"正在思考中……")
		select_text_3.insert(tk.END,"正在思考中……")
		select_text_4.insert(tk.END,"正在思考中……")
		
		return_messages = chat_with_ai.chat_with_ai(setting_and_message, api_key, selected_ai_model, 0.8, 0)[0]
		return_messages_split = return_messages.split("|||")
		
		select_text_1.delete("1.0", tk.END)
		select_text_1.insert(tk.END,return_messages_split[0])
		
		select_text_2.delete("1.0", tk.END)
		if len(return_messages_split) > 1:
			select_text_2.insert(tk.END,return_messages_split[1])
		else:
			select_text_2.insert(tk.END,"……")
		
		select_text_3.delete("1.0", tk.END)
		if len(return_messages_split) > 2:
			select_text_3.insert(tk.END,return_messages_split[2])
		else:
			select_text_3.insert(tk.END,"……")
		
		select_text_4.delete("1.0", tk.END)
		if len(return_messages_split) > 3:
			select_text_4.insert(tk.END,return_messages_split[3])
		else:
			select_text_4.insert(tk.END,"……")

		ok_btn.config(state = tk.NORMAL)
		refresh_btn.config(state = tk.NORMAL)
	def on_ok():
		input_entry.delete("1.0", tk.END)
		select_index_int = select_index.get()
		if select_index_int == 0:
			input_entry.insert(tk.END, select_text_1.get("1.0",tk.END).strip("\n"))
		elif select_index_int == 1:
			input_entry.insert(tk.END, select_text_2.get("1.0",tk.END).strip("\n"))
		elif select_index_int == 2:
			input_entry.insert(tk.END, select_text_3.get("1.0",tk.END).strip("\n"))
		elif select_index_int == 3:
			input_entry.insert(tk.END, select_text_4.get("1.0",tk.END).strip("\n"))
			
		inspiration_reply_win.destroy()
	def on_refresh():
		reply()
	global contents
	# 如果没有上下文，则灵感回复失败
	if len(contents) < 1:
		messagebox.askokcancel("提示", "对话内容不够，无法使用该功能")
		return
	height = 600
	width = 400
	api_key: str = input_api_key.get()
	selected_ai_model = selected_model.get()
	inspiration_reply_need_infomation = "请你为我提出建议，从我的角度出发，必须从user的说话角度出发，从用户的角度出发，结合场景，为我提供三条回复内容。下面的内容是已知信息"
	
	# 如果用户正在输入，则可以参考用户输入的内容
	if len(input_entry.get("1.0", tk.END).strip("\n")) > 3:
		inspiration_reply_need_infomation = inspiration_reply_need_infomation + "\n用户当前输入框的内容：" + input_entry.get("1.0", tk.END).strip("\n")
	
	# 获取用户设定
	if len(user_info.get("1.0", tk.END)) > 1:
		user_info_contents = "\n用户设定：" + user_info.get("1.0", tk.END)
		inspiration_reply_need_infomation = inspiration_reply_need_infomation + user_info_contents


	# 获取记忆文本
	if len(memory.get("1.0", tk.END)) > 1:
		memory_contents = "\n历史记忆：" + memory.get("1.0", tk.END)
		inspiration_reply_need_infomation = inspiration_reply_need_infomation + memory_contents

	if len(system_setting.get("1.0", tk.END)) > 1:
		system_setting_contents = "\nAI对话目标的设定内容：" + system_setting.get("1.0", tk.END)
		inspiration_reply_need_infomation = inspiration_reply_need_infomation + system_setting_contents
	
	
	# 获取上下文
	inspiration_reply_need_infomation = inspiration_reply_need_infomation + f'对话的上下文内容：{get_contents(contents)}'
	
	# 窗口
	inspiration_reply_win = tk.Toplevel(root)
	inspiration_reply_win.title("设置")
	inspiration_reply_win.geometry(f"{width}x{height}")
	inspiration_reply_win.transient(root)  # 设置为父窗口的临时窗口
	inspiration_reply_win.grab_set()       # 模态（必须关闭才能操作父窗口）
	
	select_frame = tk.Frame(inspiration_reply_win, bd=0, relief="groove", height = 50)
	select_frame.pack_propagate(False)  # 固定尺寸
	select_frame.pack(padx=10, pady=20, fill=tk.X, expand=False)

	
	# 选择按钮
	select_index = tk.IntVar()
	select_1 = tk.Radiobutton(select_frame, text="选项1", variable=select_index, value=0)
	select_2 = tk.Radiobutton(select_frame, text="选项2", variable=select_index, value=1)
	select_3 = tk.Radiobutton(select_frame, text="选项3", variable=select_index, value=2)
	select_4 = tk.Radiobutton(select_frame, text="选项4", variable=select_index, value=3)
	select_1.pack(side=tk.LEFT)
	select_2.pack(side=tk.LEFT)
	select_3.pack(side=tk.LEFT)
	select_4.pack(side=tk.LEFT)
	
	# 文本窗口
	select_text_1 = tk.Text(inspiration_reply_win, font=(use_font, 12),height = 4)
	select_text_1.pack(side=tk.TOP, fill=tk.BOTH, padx=10,pady=10)
	select_text_1.insert(tk.END,"正在思考中……")
	select_text_2 = tk.Text(inspiration_reply_win, font=(use_font, 12),height = 4)
	select_text_2.pack(side=tk.TOP, fill=tk.BOTH, padx=10,pady=10)
	select_text_2.insert(tk.END,"正在思考中……")
	select_text_3 = tk.Text(inspiration_reply_win, font=(use_font, 12),height = 4)
	select_text_3.pack(side=tk.TOP, fill=tk.BOTH, padx=10,pady=10)
	select_text_3.insert(tk.END,"正在思考中……")
	select_text_4 = tk.Text(inspiration_reply_win, font=(use_font, 12),height = 4)
	select_text_4.pack(side=tk.TOP, fill=tk.BOTH, padx=10,pady=10)
	select_text_4.insert(tk.END,"正在思考中……")
	
	bottom_frame = tk.Frame(inspiration_reply_win, bd=0, relief="groove", height = 50)
	bottom_frame.pack_propagate(False)  # 固定尺寸
	bottom_frame.pack(padx=10, pady=20, fill=tk.X, expand=False)
	
	ok_btn = tk.Button(bottom_frame, text="确定", command=on_ok)
	ok_btn.pack(pady=5,side=tk.LEFT, expand=True)
	refresh_btn = tk.Button(bottom_frame, text="刷新", command=on_refresh)
	refresh_btn.pack(pady=5,side=tk.LEFT, expand=True)
		
	# 上下文和设置
	setting_and_message = [{"role":"system","content":"\
# 角色\n\
你是一个专业的用户回复的建议角色，你作为user的替身，请根据历史的上下文对话、用户设定、系统设定以及记忆，生成用户可能进行的回复。一共4条，且每一条回复中间使用|||进行隔开。回复内容简短。\n\
回复方案不应当过度类似，从用户的角度进行对话回复建议，应当给用户做出回复选择。方案1偏正常思维，方案2偏向激进思维，方案3偏向天马行空的思维方式，方案4结合上下文进行超自由发挥，离谱但是有一定道理\n\
# 多场景\n\
如果是角色扮演，()内部是动作或者场景或者内心想法，外部是所说的话\n\
如果是讨论，则按照正常的讨论语气即可\n\
# 回复格式\n\
回复|||回复|||回复|||回复\n\
# 限制\n\
 - 你扮演的角色是用户user，应当从用户的视角出发进行适当地回复\n\
 - 适配当前对话语境：不能脱离上下文凭空生成回复\n\
 - 贴合角色 / 人设：所有灵感都要符合用户扮演的角色设定\n\
 - 每一条回复中间使用|||进行隔开。回复内容简短不超过100字。\n\
 - 你的回复语言思考角度应当从用户的角度出发！而不是从assitance的角度出发\n\
 - 你应当从用户的角度出发，带入用户的角色进行回复，智能体的设定仅供参考\n\
 - 隔开的符号必须是|||，少一个|都不行\n\
 - 不要标注回复1，回复2这样的字样，直接显示回复内容即可\n\
	"}, {"role":"user","content":inspiration_reply_need_infomation}]
	reply()
	# 等待窗口关闭
	root.wait_window(inspiration_reply_win)
	
	

# 继续说
def continue_say():
	# 如果记录本就是空的，则重说无法调用
	global contents
	if len(contents) < 1:
		return
	
	# 记录并临时清除用户文本
	user_message = input_entry.get("1.0", tk.END).strip("\n")
	input_entry.delete("1.0", tk.END)
	
	send_message()
	input_entry.insert(tk.END, user_message)

# 重说
def resay():
	# 如果记录本就是空的，则重说无法调用
	global contents
	if len(contents) < 1:
		return
	
	# 记录并临时清除用户文本
	user_message = input_entry.get("1.0", tk.END).strip("\n")
	input_entry.delete("1.0", tk.END)
	# 删除上一个上下文
	contents = contents[:-1]
	send_message()
	input_entry.insert(tk.END, user_message)
	
# 图片是否展示的修改
def modify_image_show():
	global is_use_image
	if is_use_image == 0:
		canvas.config(width=img_width, height=img_height)
		is_use_image = 1
	else:
		canvas.config(width=1, height=1)
		is_use_image = 0
	canvas.pack(side=tk.TOP, expand=True)

def send_message_input_entry(event):
	# 判断是否按下了 Shift 键
	if event.state & 0x0001:
		# 按下了 Shift，不发送
		return
	else:
		# 没有按 Shift，发送消息
		send_message()
		return

def set_button_state(state: bool):
	button_state = tk.NORMAL
	if state == False:
		button_state = tk.DISABLED
	# 修改按钮是否禁用
	# input_entry.config(state=button_state)
	send_btn.config(state=button_state)
	resay_btn.config(state=button_state)
	revoke_btn.config(state=button_state)
	continue_btn.config(state=button_state)
	clear_btn.config(state=button_state)
	reset_btn.config(state=button_state)
	save_btn.config(state=button_state)
	load_btn.config(state=button_state)
	modify_say_btn.config(state=button_state)
	file_entry.config(state=button_state)
	save_query_btn.config(state=button_state)

def send_message():
	# 如果按钮无效，则无法发送
	if send_btn.cget("state") == tk.DISABLED:
		return
	# 设置用户消息
	user_msg = ""
	if len(input_entry.get("1.0", tk.END)) > 0:
		user_msg = (str)(input_entry.get("1.0", tk.END))
		user_msg = user_msg.strip('\n')
	input_entry.delete("1.0", tk.END)  # 清空输入框
	
	
	
	thread = threading.Thread(target=send_message_execute_thread, args=(user_msg,))
	thread.daemon = True
	thread.start()

def send_message_execute_thread(user_msg: str):
	global contents
	global is_use_image
	global using_img_name
	global knowledge
	try:
		# 获取API key
		api_key: str = input_api_key.get()
		# 验证API是不是错的太离谱了
		api_key.encode('latin-1')
		set_button_state(False)
		# 获取设定文本
		setting_and_message: list[object] = []
		role_system_setting_contents = ""
		if len(system_setting.get("1.0", tk.END)) > 1:
			system_setting_contents = "\n系统设定：" + system_setting.get("1.0", tk.END)
			role_system_setting_contents = role_system_setting_contents + system_setting_contents
		# 获取用户设定
		if len(user_info.get("1.0", tk.END)) > 1:
			user_info_contents = "\n用户设定：" + user_info.get("1.0", tk.END)
			role_system_setting_contents = role_system_setting_contents + user_info_contents
		# 获取记忆文本
		if len(memory.get("1.0", tk.END)) > 1:
			memory_contents = "\n更早的历史记忆：" + memory.get("1.0", tk.END)
			role_system_setting_contents = role_system_setting_contents + memory_contents
		
		setting_and_message.append({"role":"system","content": role_system_setting_contents})
		# 开场白：无记忆文本，并且无上下文的时候插入
		if len(contents) < 1 and len(memory.get("1.0", tk.END)) < 5 and len(opening_remarks.get("1.0", tk.END)) > 1:
			opening_remarks_contents = {"role":"assistant","content": opening_remarks.get("1.0", tk.END)}
			contents.append(opening_remarks_contents)
		# 获取AI对话模型
		selected_ai_model = selected_model.get()
		# 历史对话
		# 选取最后
		contents_len = len(contents)
		if contents_len > SEND_MESSAGE_CONTENTS_COUNT:
			last_contents = contents[-SEND_MESSAGE_CONTENTS_COUNT:]
		else:
			last_contents = contents
		for content in last_contents:
			setting_and_message.append(content)
		# 用户输入文本
		if len(user_msg) > 1:
			# 处理文本，去掉特殊字符
			user_msg = user_msg.replace(f"{talk_split_symbols_before_user}","---------------------------")
			user_msg = user_msg.replace(f"{reasoning_content_symbols}","##*****##")
			user_msg = user_msg.replace(f"{user_nickname}：",f"{user_nickname}:")
			user_msg = user_msg.replace(f"{ai_nickname}：",f"{ai_nickname}:")
			
			setting_and_message.append({"role":"user","content": user_msg})
		
		if len(setting_and_message) > 0:
			if len(user_msg) > 1:
				contents.append({"role":"user", "content": user_msg})
			# 输入思考中的文本
			output_contents_to_view()
			output_text.insert(tk.END, f'{ai_nickname}：正在思考中...' + '\n\n')
			# 如果开启了记忆碎片的回忆，则在系统内容里面设置记忆碎片
			if setting_base.get_enable_memory_fragment() == 1 and len(contents) > 2 and memory_fragment.get_size() > 1:
				memory_fragment_prompt = []
				memory_fragment_prompt.append({"role":"system", "content": "你是一个专业的记忆总结提炼工具，根据当前对话内容，提取1-3个可能和历史记忆相关联的关键词，每个词长度为2-5个字，词语必须包含完整信息禁止出现歧义。关键词使用;进行隔开。输出内容仅包含关键词，不包含任何的其他内容，你的输出结果必须规范，用于作为其他工具的接口！输出示例：被夸害羞;被夸可爱;白皎皎。"})
				memory_fragment_need_contents = get_contents(contents)
				if len(memory_fragment_need_contents) > 8:
					memory_fragment_need_contents = memory_fragment_need_contents[-8:]
				memory_fragment_prompt.append({"role":"user", "content": f"需要解析的内容，请结合当前场景，输出对应的记忆总结关键词。禁止讨论模式，禁止对话模式，必须严格按照系统要求的格式。之前的对话：{memory_fragment_need_contents}"})
				return_message = chat_with_ai.chat_with_ai(memory_fragment_prompt, api_key, selected_ai_model, setting_base.get_temperature_setting(), setting_base.get_enable_thinking_type())[0]
				# 将搜索到的返回文本添加到初始设定中
				keywords = return_message.split(";")
				memory_fragment_content = memory_fragment.search_and_reward(keywords)
				
				print(f"之前的对话：{memory_fragment_need_contents}")
				print(f'记忆碎片关键词：{return_message}')
				print(f'{memory_fragment.get_timestamp_seq() + MEMORY_CONTENTS_COUNT}：查找到的记忆碎片：{memory_fragment_content}')
				print(f'回忆碎片高频：{memory_fragment.search_recent_topics()}')
				setting_and_message[0]["content"] = setting_and_message[0]["content"] + "\n过往经历过的一些碎片回忆的内容：\n" + f'{memory_fragment_content}' + "\n近期回忆频率较高的会议碎片内容：\n" + f'{memory_fragment.search_recent_topics()}' + "\n" + f"当前时间戳序列：{(memory_fragment.get_timestamp_seq() + MEMORY_CONTENTS_COUNT)}"
				
			# print("知识库加载完成：" + f"{knowledge}")
			# 知识库获取内容
			if setting_base.get_knowledge_count() > 0 and len(setting_and_message) > 1 and len(knowledge) > 0:
				knowledge_content_list = []
				for k_key in knowledge.keys():
					for k in knowledge[k_key].keys():
						knowledge_content_list.append(f"{k_key}-{k}")
				# print(f'{knowledge_content_list}')
				select_knowledge_set = set()
				knowledge_content_prompt = []
				knowledge_content_prompt.append({"role":"system", "content": "你是一个专业的检索工具，请根据过往对话，输出下一次对话可能需要用到的知识库的标题，需要最精准的知识库，从已有知识库选择需要的信息，如果找不到查找方向，必须优先查找相关性最高的目录或者大纲，然后可以根据知识库返回的内容进行二次选中需要的知识库名称。如果可能和下次对话无关，则不要选中和下一次对话无关的内容。知识库列表：" + f"{knowledge_content_list}" + "输出内容仅包含知识库名字，注意必须是已有的知识库的内容！，如果没有需要查找的知识库条目列表，则输出'无'（如果真的不需要知识库的知识，则不要浪费后续算力，直接输出无）！正常输出情况下的输出格式示例：XXX;XXX;XXX\n\n其中，前面"})
				if len(setting_base.get_knowledge_prompt()) > 3:
					print(f"用户要求：{setting_base.get_knowledge_prompt()}")
					knowledge_content_prompt.append({"role":"user", "content": f"知识库检索额外要求：{setting_base.get_knowledge_prompt()}"})
				knowledge_content_need_contents = get_contents(contents)
				if len(knowledge_content_need_contents) > 6:
					knowledge_content_need_contents = knowledge_content_need_contents[-6:]
				knowledge_content_prompt.append({"role":"user", "content": f"禁止讨论模式，禁止对话模式，必须严格按照系统要求的格式。对于无法完全确信或者确定的题目选择，如果存在目录，则必须先查询目录，如果没有需要返回的信息，则输出'无'。之前的对话如下：{knowledge_content_need_contents}"})
				
				knowledge_content_prompt.append({"role":"user", "content": f"已经知道的知识内容：暂无"})
				
				
				for i in range(0,setting_base.get_knowledge_count()):
					print(f"第{i + 1}次递归总结知识库内容")
					already_get_knowledge = ""
					for select_knowledge in select_knowledge_set:
						select_knowledfe_key = select_knowledge.rsplit('-', 1)
						if select_knowledfe_key[0] in knowledge and select_knowledfe_key[1] in knowledge[select_knowledfe_key[0]]:
							already_get_knowledge = f"#{select_knowledfe_key[0]}-{select_knowledfe_key[1]}" "\n" + knowledge[select_knowledfe_key[0]][select_knowledfe_key[1]]
					knowledge_content_prompt[len(knowledge_content_prompt) - 1] = {"role":"user", "content": f"知识库返回结果：{already_get_knowledge}"}
					return_message = chat_with_ai.chat_with_ai(knowledge_content_prompt, api_key, selected_ai_model, setting_base.get_temperature_setting(), 0)[0]
					# 如果未选中知识，则中断循环
					if return_message == "无" or return_message == "'无'":
						break
					print(f"AI获取的信息：{return_message}")
					select_knowledge_size = len(select_knowledge_set)
					for ai_select_knowledge in return_message.split(";"):
						select_knowledge_set.add(ai_select_knowledge)
					# 如果没有新的选择的内容，则不再循环
					if select_knowledge_size == len(select_knowledge_set):
						print("AI没有选中新的知识库内容，不再继续检索！")
						break
					
				# 返回搜索结果
				already_get_knowledge = ""
				for select_knowledge in select_knowledge_set:
					select_knowledfe_key = select_knowledge.rsplit('-', 1)
					if select_knowledfe_key[0] in knowledge and select_knowledfe_key[1] in knowledge[select_knowledfe_key[0]]:
						already_get_knowledge = already_get_knowledge + f"#{select_knowledfe_key[0]}-{select_knowledfe_key[1]}" "\n" + knowledge[select_knowledfe_key[0]][select_knowledfe_key[1]] + "\n"
				print("获取的知识库目录：\n" + f"{select_knowledge_set}")
				print("获取的知识库知识如下：\n" + already_get_knowledge)
				print("获取的知识库目录：\n" + f"{select_knowledge_set}")
				setting_and_message[0]["content"] = setting_and_message[0]["content"] + "\n知识库：\n" + f'{already_get_knowledge}'

			# 调用AI
			return_message = chat_with_ai.chat_with_ai(setting_and_message, api_key, selected_ai_model, setting_base.get_temperature_setting(), setting_base.get_enable_thinking_type())
			# 返回空值，可能是AI的特殊设计？再次发送请求，在setting_and_message增加提示消息
			if return_message[0] == "":
				setting_and_message.append({"role":"user","content": "(请根据之前的对话，继续说出你所需要进行的对话！)"})
				return_message = chat_with_ai.chat_with_ai(setting_and_message, api_key, selected_ai_model, setting_base.get_temperature_setting(),setting_base.get_enable_thinking_type())
			new_content = {"role":"assistant", "content": return_message[0].replace("\n\n","\n")}
			if len(return_message) > 1:
				new_content["reasoning_content"] = return_message[1]
			contents.append(new_content)
			
			# 如果开启了多图片测试返回模式，则可能根据AI对话返回不同的图片。
			if is_use_image == 1 and setting_base.get_enable_multiple_images() == 1:
				# 测试是否存在图片，如果存在图片则继续，否则方案中止。这里读取已经配置图片的列表
				if len(already_config_image) > 1:
					multiple_image_need_contents = get_contents(contents)
					if len(multiple_image_need_contents) > 6:
						multiple_image_need_contents = multiple_image_need_contents[-6:]
					multiple_image_prompt = []
					multiple_image_prompt.append({"role":"system", "content": "# 角色\n\
你是一个专业场景对话配图工具，请综合对话上下文内容，判断该对话场景，从assistant角色的角度出发，从assistant的视角角度下，判断更适合为什么图片。\n\
其中，如果存在image，则image.jpg或者image.png是默认图片，在无特殊情境的时候使用。\n\
## 多场景\n\
- 如果是角色扮演，则从assistant的角度出发，选择与assistant当前所说的话情绪相关的图片，绝对不是叙述user情绪的图片。例如user认错，但是assistant没有认错，输出的图片主题不可能是\"我错了\"相关的内容\n\
- 如果是事件扮演或者小说，则根据当前场景和角色或者主题内容选择图片。\n\
- 如果是多角色扮演，则图片显示的是最后说话的角色相关图片\n\
- 如果是讨论模式，可根据讨论的客观事实配图\n\
- 配图以最新的对话为标准，历史对话仅供参考！\n\
图片列表\n" + f'{already_config_image}'
"\n## 限制\n\
你的输出传递给工具使用，有且仅能输出图片名称，不能输出任何其他的内容。"})
					multiple_image_prompt.append({"role":"user", "content": f"当前时间戳序列：{(memory_fragment.get_timestamp_seq() + MEMORY_CONTENTS_COUNT)}。历史对话上下文内容 {multiple_image_need_contents}"})
					# 调用AI进行返回图片的判断
					image_need = chat_with_ai.chat_with_ai(multiple_image_prompt, api_key, selected_ai_model, setting_base.get_temperature_setting(), setting_base.get_enable_thinking_type())[0]
					if image_need in already_config_image:
						using_img_name = image_need
						load_background(image_need)
			# 输出文本
			output_contents_to_view()
		if len(contents) > MAX_CONTENTS_COUNT:
			output_text.insert(tk.END, f'{ai_nickname}：正在总结记忆中...' + '\n\n')
			set_memory()
			output_contents_to_view()
	except UnicodeEncodeError as e:
		messagebox.askokcancel("提示", "你输入的什么奇怪API啊？格式明显不对，重新输入！")
		print (f"来自send_message_execute_thread的错误，字符 api 应当遵循 latin-1 编码，位置: {e.start}-{e.end}")
	except Exception as e:
		print(f"错误: {e}")
	finally:
		set_button_state(True)


# 设置记忆
def set_memory():
	global contents
	global setting_base
	
	if len(contents) < MAX_CONTENTS_COUNT:
		return
	memory_content = ""
	# 获取AI对话模型
	selected_ai_model = selected_model.get()
	if len(memory.get("1.0", tk.END)) > 1:
		memory_content = memory.get("1.0", tk.END)
	system_setting_init = ""
	if len(system_setting.get("1.0", tk.END)) > 1:
		system_setting_init = system_setting.get("1.0", tk.END)
	if len(setting_base.get_memory_setting().strip("\n")) < 5:
		setting_base.set_memory_setting("\
# 任务需求\n\
你是专属长期文本的记忆总结智能体，负责整合旧记忆+最近的对话，迭代升级记忆库，实现接近永久长效记忆留存。\n\
\n\
# 任务要求：\n\
1. 合并历史记忆与新增对话，不丢失关键事件、互动细节、过往事件；\n\
2. 不随意删减角色的记忆与印象；\n\
3. 只剔除重复废话、无效口水话，保留核心内容并进行总结。\n\
4. 如果智能体设定存在特殊记忆需求，则根据特殊需求记忆额外信息！\n\
5. 随着剧情的推进，当前事件如果一直持续则根据情况决定总结进短期事件，短期事件如果一直持续则根据情况决定总结进长期事件.事件总览则是精准把一个事件总结成精准的几个字后，放入总览其中\n\
6. 判断事件的记忆印象点，当达到最大字数时，不深刻的记忆会逐渐淡忘，深刻的记忆则会保留\n\
7. 部分重要的事情必须标注重要性重点强调，比如角色的第一次约会、或者对角色的救命之恩这些\n\
\n\
# 固定输出板块：\n\
必须包含五项，每项独立、内容不重复：\n\
1. 事件总览：包括历史事件和现在发生的所有事件加在一起的总和概括，最大不超过200字。\n\
 - 输出内容按照XX1使用XX1做了XX1;XX2使用XX2做了XX2格式类推，每个事件中间用;隔开\n\
2. 长期事件：长期关系，长期以来做过的事，最大不超过200字\n\
3. 短期事件：近期连续互动、阶段性剧情，最大不超过80字\n\
4. 刚才发生事件：当下正在进行的对话&场景，最大不超过80字\n\
5. 细节记忆：和用户对话中的一些小记忆细节，最大不超过400字，记忆细节。\n\
  - 格式为单个记忆加上;隔开然后记录下一个记忆。\n\
  - 细节记忆示例\"生日的小蛋糕是白学姐送的;腿上伤口是贪玩划伤的\"。\n\
  - 对于可能变化的东西，例如伤口恢复后也会修改描述,例如\"腿上伤口是贪玩划伤的\"，在恢复后变为\"曾经贪玩划伤的伤口已恢复\"\n\
  - 描述必须根据事件实际情况。例如进攻想要刺穿敌人心脏最终失败，记录的时候一定要记上XXX试图刺穿XXX心脏失败\n\
6. 数据：对用户身份和称呼方面录入数据。其他方面，如果智能体初始设定无特殊要求则无视改项，如果系统要求记录某些数据，或者是用户提出的必须记录的设定，你必须如实记录，字数不限，类似数据库的功能！但是必须按照用户要求记录的数据，并且数据精确无损失。有且仅有系统要求记录该内容，你才会记录！\n\
7.对用户看法：对user的看法，结合对话语境和对话场景，简明扼要的说出看法\n\
 - 如果是单个角色扮演模拟器，对用户看法最大不超过150字\n\
 - 如果是你是多个角色的扮演模拟器，则对用户的看法需要具体到每个角色上，每个角色的看法不超过100字\n\
\n\
# 限制：\n\
 - 每个板块内容语言凝练，条理清晰，不编造、不脑补、不歪曲原有设定。\n\
 - 记忆不需要把人设写进去，只是客观记录！需要节省文本内存！\n\
 - 对于用户给出的设定内容，你不能忘记！如果字数不够，你应当精简后进行记忆\n\
 - 对于剧情转折相关或者重点的内容，或者第一次见面以及印象深刻事情，应当保留下来！清理的优先级最低。\n\
# 输出格式：\n\
必须包含事件总览、长期事件、短期事件、刚才发生事件、细节记忆。数据如果没有可以不输出\n\
如果无数据记录的要求，可以不返回数据\n")

	# 设置消息传输
	set_memory_messages_list: list[obj] = [{"role":"system","content": setting_base.get_memory_setting()}]
	# API Key
	api_key: str = input_api_key.get()
	# 上下文
	# 对话内容录入
	history_talking_message: str = "请根据下文交流记录内容进行输出，我会告诉你user和AI的对话，如下，根据这些对话内容，进行记忆总结，禁止进行对话，而是提炼记忆内容！：\n"
	history_talking_message = history_talking_message + "\n智能体初始设定：\n" + system_setting_init + "\n"
	for content in get_contents(contents[:MEMORY_CONTENTS_COUNT]):
		if content["role"] == "user":
			history_talking_message = history_talking_message + "user说：" +  content["content"] + "\n"
		elif content["role"] != "user":
			history_talking_message = history_talking_message + "ai说：" +  content["content"] + "\n"
	# 判断是否需要获取过往的记忆碎片
	memory_fragment_content = ""

	if setting_base.get_enable_memory_fragment() == 1:
		memory_fragment_get_from_ai_message = []
		# 提示词
		memory_fragment_get_from_ai_message.append({"role":"system","content":"\
		你是一个专业的记忆总结工具，请结合历史对话，提炼出最近对话发生事件和关键词，如果事件和角色有关则必须指明是什么角色，每一项事件的字数不超过50字。每个事件总结成为下面元素：\n\
人物，具体事件，事件细节，地点（可选参数）\n\
提取1-3个可能和历史记忆相关联的关键词，每个词长度为2-5个字。关键词使用;进行隔开，必须是英文的分号\n\
事件和关键词之间使用|进行隔开\n\
其中，地点如果无法确定具体位置，可以不输出！\n\
不要使用生僻字，总结字段尽量口语化\n\
的简略版本，每个事件使用;进行隔开，必须是英文的分号。输出内容仅包含事件和词，不包含任何其他内容，你的输出结果必须规范，用于作为其他工具的接口！\n\
如果涉及具体细节，你需要阐述细节。例如XXX被攻击，应该指明被谁攻击的被什么攻击\n\
其中，智能体的初始设定仅供背景参考，不参与记忆碎片内容的提炼，你需要提炼的仅仅是用户和AI的对话部分！\n\
如果只能总结1个事件而不足3个，不需要强行凑到3个，输出1个也可以！\n\
事件总结必须分清楚角色关系！例如A对B道歉不能写 B道歉 ，必须完整写出 A对B道歉 \n\
事情总结必须搞清楚因果关系！例如道歉的事情，必须说明想清楚原因才输出\n\
事件总结必须明确，例如受到惩罚必须明确受到了什么惩罚！\n\
更早期记忆的内容（如果有）不作为当前事件总结的参考，仅作为情绪和角色情绪看法方面的参考\n\
输出示例：\n\
白皎皎收到用户的小茶糕并分享，白皎皎想了想觉得分享出来更好，所以决定和用户一起吃，彼此逐渐产生好感;白皎皎被用户夸可爱感到害羞，但是表面上微微偏过头不承认，然而眼神出卖了她;用户在白皎皎的星光城堡内，送白皎皎喜欢吃的小茶糕，白皎皎开心的收下并表达感谢;用户在大榕树下，深情地看着白皎皎，然后为白皎皎戴上花环，白皎皎嘴上说着不喜欢实际上心里面乐开了花|小茶糕;被夸可爱;戴上花环\n\
"})
		# 对话记录
		memory_fragment_get_from_ai_message.append({"role":"user","content":history_talking_message})
		# 将数据提交AI并总结记忆碎片
		return_fragment_content_message = chat_with_ai.chat_with_ai(memory_fragment_get_from_ai_message, api_key, selected_ai_model, setting_base.get_temperature_setting(),setting_base.get_enable_thinking_type())[0]
		if "|" in return_fragment_content_message:
			# 提取事件和关键词：
			memory_fragment_event_and_keywords = return_fragment_content_message.split("|")
			memory_fragment_event = memory_fragment_event_and_keywords[0].split(";")
			keywords = memory_fragment_event_and_keywords[1].split(";")
			# 添加记忆碎片
			memory_fragment.add_memory(memory_fragment_event)
			print(f'记忆事件总结添加：{memory_fragment_event}')
			# 返回记忆碎片并添加到总结文本
			memory_fragment_content = "\n想起过往的更多记忆碎片列表，可以补充到记忆中，仅仅是过去经历事件的部分碎片回忆：\n" + f"{memory_fragment.search_and_reward(keywords)}"


	history_talking_message = history_talking_message + "对更早事件的记忆内容：\n" + memory_content
	history_talking_message = history_talking_message + memory_fragment_content
	

	set_memory_messages_list.append({"role":"user","content":history_talking_message})
	# 让AI进行总结
	return_message = chat_with_ai.chat_with_ai(set_memory_messages_list, api_key, selected_ai_model, setting_base.get_temperature_setting(), setting_base.get_enable_thinking_type())[0]
	memory.delete('1.0', tk.END)
	memory.insert(tk.END, return_message)
	contents = contents[MEMORY_CONTENTS_COUNT:]

def load():
	global contents
	global setting_base
	global is_use_image
	global img_width
	global img_height
	global already_config_image
	global loading_file_name
	global using_img_name
	global knowledge
	def get_data_str_content(data, key):
		if key in data:
			value = data[key]
			if value is not None and isinstance(value, str):
				value = (value + "\n").strip("\n")
			return value
		return ""
		
	if len(file_entry.get()) <= 0:
		return
	file_name = file_entry.get()
	loading_file_name = file_name
	data = {}
	try:
		with open(f"saves/roles/{file_name}/settings.json", "r", encoding="utf-8") as f:
			data = json.load(f)
	except Exception as e:
		messagebox.askokcancel("提示", "读取失败，可能文件不存在？")
		return
	
	# 测试功能 - 读取知识库
	knowledge = {}
	# 获取知识库列表
	knowledge_files = glob.glob(f"saves/roles/{file_name}/knowledge/*.txt")
	for file_path in knowledge_files:
		knowledge_file_name = os.path.basename(file_path).rsplit('.', 1)[0]
		if os.path.exists(file_path):
			with open(file_path, "r", encoding="utf-8") as f:
				knowledge_text = f.read()
			knowledge_text = knowledge_text.split("\n")
			knowledge[knowledge_file_name] = {}
			read_line_temp_title = "总体设定"
			for line in knowledge_text:
				if line.startswith('# '):
					read_line_temp_title = line[1:].strip()
				else:
					if read_line_temp_title not in knowledge[knowledge_file_name]:
						knowledge[knowledge_file_name][read_line_temp_title] = ""
					knowledge[knowledge_file_name][read_line_temp_title] = knowledge[knowledge_file_name][read_line_temp_title] + line + "\n"
		else:
			print("知识库不存在")
	
	
	contents = data["contents"]
	selected_model_content = all_model_list[0]
	if "selected_model_content" in data:
		selected_model_content = data["selected_model_content"]
	data["user_info"]
	input_api_key.delete(0, tk.END) 
	input_api_key.insert(tk.END, data["key"])
	
	system_setting.delete("1.0", tk.END)
	output_text.delete("1.0", tk.END)
	memory.delete("1.0", tk.END)
	user_info.delete("1.0", tk.END)
	opening_remarks.delete("1.0", tk.END)
	
	system_setting.insert(tk.END, data["system_setting"])
	
	memory.insert(tk.END, data["memory"])
	user_info.insert(tk.END, data["user_info"])
	# 开场白
	opening_remarks.insert(tk.END, get_data_str_content(data, "opening_remarks_content"))
	# 对话模型
	selected_model.set(get_data_str_content(data, "selected_model_content"))
	
	setting_base.load_setting(data)
	memory_fragment.load(data)
	
	# 是否正在使用图片
	is_use_image = data.get("is_use_image", 0)
	# 正在使用图片名
	using_img_name = data.get("using_img_name", "")
	
	is_use_image = 1 - is_use_image
	modify_image_show()
	
	# 加载背景图片
	show_img_path = "background.png"
	if os.path.exists(f"saves/roles/{file_name}/image.png"):
		show_img_path = f"image.png"
	elif os.path.exists(f"saves/roles/{file_name}/image.jpg"):
		show_img_path = f"image.jpg"
	# 如果之前存在加载的图片，则采用之前的图片
	if using_img_name != "" and os.path.exists(f"saves/roles/{file_name}/{using_img_name}"):
		show_img_path = using_img_name
	# 加载背景图片
	load_background(show_img_path)

	# 获取图片列表
	role_path = "saves\\roles\\" + file_name
	already_config_image = []
	already_config_image = glob.glob(f"{role_path}/*.png")
	already_config_image = already_config_image + glob.glob(f"{role_path}/*.jpg")

	# 只保留最后的文件名
	for i in range(len(already_config_image)):
		already_config_image[i] = already_config_image[i].split("\\")[-1:][0]
	
	# 开场白自动填充
	if len(contents) == 0 and get_data_str_content(data, "opening_remarks_content") != "" and memory.get("1.0", tk.END).strip("\n") != "":
		contents.append({"role":"assistant","content":get_data_str_content(data, "opening_remarks_content")})
		
	output_contents_to_view()

def open_dir():
	file_name = file_entry.get().strip("\n")
	dir_path = "saves/roles/" + file_name
	if file_name != "" and os.path.exists(dir_path):
		os.startfile(os.path.abspath(dir_path))
	else:
		messagebox.askokcancel("提示", "目录不存在")

def save():
	global contents
	global setting_base
	global is_use_image
	global using_img_name
	if len(file_entry.get()) <= 0:
		messagebox.askokcancel("提示", "文件名未输入！")
		return
	if len(input_api_key.get()) <= 5:
		messagebox.askokcancel("提示", "key为空无法保存！")
		return
	file_name = file_entry.get()
	
	memory_save_content = ""
	system_setting_save_content = ""
	output_text_save_content = ""
	user_info_save_content = ""
	start_talk_content_content = ""
	opening_remarks_content = ""
	selected_model_content = selected_model.get()
	
	if len(memory.get("1.0", tk.END)) > 1:
		memory_save_content = memory.get("1.0", tk.END).strip("\n")
	if len(system_setting.get("1.0", tk.END)) > 1:
		system_setting_save_content = system_setting.get("1.0", tk.END).strip("\n")
	if len(output_text.get("1.0", tk.END)) > 1:
		output_text_save_content = output_text.get("1.0", tk.END).strip("\n")
	if len(user_info.get("1.0", tk.END)) > 1:
		user_info_save_content = user_info.get("1.0", tk.END).strip("\n")
	if len(opening_remarks.get("1.0", tk.END)) > 1:
		opening_remarks_content = opening_remarks.get("1.0", tk.END).strip("\n")
	
	
	# 数据
	data = {
		"key": input_api_key.get(),
		"contents": contents,
		"memory": memory_save_content,
		"system_setting": system_setting_save_content,
		"user_info": user_info_save_content,
		"selected_model_content": selected_model_content,
		"opening_remarks_content": opening_remarks_content,
		"is_use_image": is_use_image,
		"using_img_name": using_img_name
	}
	setting_base.save_setting(data)
	memory_fragment.save(data)
	if not os.path.exists(f"saves/roles/{file_name}"):
		os.mkdir(f"saves/roles/{file_name}")
	# 写入文件
	with open(f"saves/roles/{file_name}/settings.json", "w", encoding="utf-8") as f:
		json.dump(data, f, ensure_ascii=False, indent=4)
	messagebox.askokcancel("提示", "保存完成")

def clear_all():
	global contents
	system_setting.delete("1.0", tk.END)
	user_info.delete("1.0", tk.END)
	opening_remarks.delete("1.0", tk.END)
	setting_base.set_memory_setting("")
	reset()
	
def reset():
	global contents
	contents = []
	output_text.delete("1.0", tk.END)
	memory.delete("1.0", tk.END)
	memory_fragment.clear_memory_pool()
	
	# 开场白自动填充
	if len(contents) == 0 and opening_remarks.get("1.0", tk.END).strip("\n") != "":
		contents.append({"role":"assistant","content":opening_remarks.get("1.0", tk.END).strip("\n")})
		
	output_contents_to_view()

# 初始化模型列表
init_model_list()

# 创建主窗口
root = tk.Tk()
root.title("简易的本地AI对话平台")
root.geometry(f"{width}x{height}")

# 对话盒子
# 创建左右两个容器（并排放置）
top_menu = tk.Frame(root, bd=2, relief="groove", width=width, height=50)
top_menu.pack_propagate(False)  # 固定尺寸
top_menu.pack(side="top", padx=10, pady=20, fill="both", expand=True)

body_menu = tk.Frame(root, bd=2, relief="groove", width=width, height=height - 50)
body_menu.pack_propagate(False)  # 固定尺寸
body_menu.pack(side="top", padx=10, pady=20, fill="both", expand=True)

left_box = tk.Frame(body_menu, bd=2, relief="groove", width=width - (img_width + 75), height=height - 50)
left_box.pack_propagate(False)  # 固定尺寸
left_box.pack(side="left", padx=10, pady=20, fill="both", expand=True)

right_box = tk.Frame(body_menu, bd=2, relief="groove", width = (img_width + 75), height = height - 50)
right_box.pack_propagate(False)
right_box.pack(side="left", padx=10, pady=20, fill=tk.Y, expand=True)

# 加载和保存按钮
# 右侧的发送按钮（使用pack布局，将其放在输入框右侧需要用frame）
file_entry = tk.Entry(top_menu, font=(use_font, 12))
file_entry.bind("<Return>", lambda event: load())
file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

# 上方的操作按钮
setting_btn = tk.Button(top_menu, text="基础设置", command=base_setting)
setting_btn.pack(side=tk.RIGHT, padx=(5,0))

# 上方的操作按钮
save_query_btn = tk.Button(top_menu, text="存档查询", command=save_query_windows)
save_query_btn.pack(side=tk.RIGHT, padx=(5,0))

clear_btn = tk.Button(top_menu, text="清空", command=clear_all)
clear_btn.pack(side=tk.RIGHT, padx=(5,0))

reset_btn = tk.Button(top_menu, text="重置对话", command=reset)
reset_btn.pack(side=tk.RIGHT, padx=(5,0))

open_dir_btn = tk.Button(top_menu, text="打开目录", command=open_dir)
open_dir_btn.pack(side=tk.RIGHT, padx=(5,0))

save_btn = tk.Button(top_menu, text="保存", command=save)
save_btn.pack(side=tk.RIGHT, padx=(5,0))

load_btn = tk.Button(top_menu, text="加载", command=load)
load_btn.pack(side=tk.RIGHT, padx=(5,0))


# API和语言模型
# API输入文本框
api_box = tk.Frame(left_box, bd=2, relief="groove")
api_box.pack(side="top", padx=10, pady=5, fill="both", expand=False)

api_key_label = tk.Label(api_box, text="API密钥：", font=(use_font, 10))
api_key_label.pack(side=tk.LEFT, expand=False)
input_api_key = tk.Entry(api_box, font=(use_font, 12))
input_api_key.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10,pady=10)

# 下拉菜单
selected_model = tk.StringVar()
selected_model.set("deepseek-v4-pro")  # 默认值
options: list[str] = all_model_list
dropdown = tk.OptionMenu(api_box, selected_model, *options)
dropdown.pack(pady=20)


# 右侧的发送按钮（使用pack布局，将其放在输入框右侧需要用frame）
frame = tk.Frame(left_box)
frame.pack(fill=tk.X, padx=10)
input_entry = tk.Text(frame, font=(use_font, 12), height = 3)
input_entry.pack(side=tk.TOP, fill=tk.X, expand=False)
# 绑定回车键
input_entry.bind("<Return>", lambda event: send_message_input_entry(event))
# 按钮发送
send_btn = tk.Button(frame, text="发送", command=send_message)
send_btn.pack(side=tk.LEFT, padx=(5,0))
# 按钮重说
resay_btn = tk.Button(frame, text="重说", command=resay)
resay_btn.pack(side=tk.LEFT, padx=(5,0))
# 按钮撤回刚刚的消息
revoke_btn = tk.Button(frame, text="撤回", command=revoke)
revoke_btn.pack(side=tk.LEFT, padx=(5,0))
# 继续说！
continue_btn = tk.Button(frame, text="继续说", command=continue_say)
continue_btn.pack(side=tk.LEFT, padx=(5,0))
# 修改对话
modify_say_btn = tk.Button(frame, text="修改对话（格式不能变）", command=modify_say)
modify_say_btn.pack(side=tk.LEFT, padx=(5,0))
# 灵感回复
inspiration_reply_btn = tk.Button(frame, text="灵感回复", command=inspiration_reply)
inspiration_reply_btn.pack(side=tk.LEFT, padx=(5,0))
# 图片状态改变
modify_image_show_btn = tk.Button(frame, text="图片展示/收起", command=modify_image_show)
modify_image_show_btn.pack(side=tk.LEFT, padx=(5,0))


# 下方的文本输出窗口（多行）
output_text = tk.Text(left_box, font=(use_font, 12), wrap=tk.WORD)
output_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

canvas = tk.Canvas(right_box, width=1, height=1, highlightthickness=0)

# 加载背景图片
img = Image.open("background.png")
img = img.resize((img_width, img_height))
bg_photo = ImageTk.PhotoImage(img)

# 画背景（关键：保存引用，防止被垃圾回收）
canvas.bg_image = bg_photo  # 保存引用！
canvas.bg_item = canvas.create_image(0, 0, anchor='nw', image=bg_photo)

# 放置组件
canvas.pack(side=tk.TOP, expand=True)



# 系统设定
system_setting_label = tk.Label(right_box, text="系统设定", font=(use_font, 10))
system_setting_label.pack(side=tk.TOP, fill=tk.X, expand=False)
system_setting = tk.Text(right_box, font=(use_font, 12),height = 12)
system_setting.pack(side=tk.TOP, fill=tk.BOTH, padx=10,pady=10)

# 记忆
memory_label = tk.Label(right_box, text="记忆", font=(use_font, 10))
memory_label.pack(side=tk.TOP, fill=tk.X, expand=False)
memory = tk.Text(right_box, font=(use_font, 12),height = 5)
memory.pack(side=tk.TOP, fill=tk.BOTH, padx=10,pady=10)

# 开场白
opening_remarks_label = tk.Label(right_box, text="开场白", font=(use_font, 10))
opening_remarks_label.pack(side=tk.TOP, fill=tk.X, expand=False)
opening_remarks = tk.Text(right_box, font=(use_font, 12),height = 4)
opening_remarks.pack(side=tk.TOP, fill=tk.BOTH, padx=10,pady=10)

# 用户设定
user_info_label = tk.Label(right_box, text="用户设定", font=(use_font, 10))
user_info_label.pack(side=tk.TOP, fill=tk.X, expand=False)
user_info = tk.Text(right_box, font=(use_font, 12),height = 4)
user_info.pack(side=tk.TOP, fill=tk.BOTH, padx=10,pady=10)

root.mainloop()

