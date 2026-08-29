import tkinter as tk

class SettingBase:
	_memory_setting = ""
	# tempurature参数
	_temperature_setting = 0.6
	# 记忆碎片
	_enable_memory_fragment = 0
	# 多按钮
	_enable_multiple_images = 0
	# 显示深度思考内容
	_show_thinking_content = 1
	# 深度思考
	_enable_thinking_type = 0
	use_font = ""
	# 知识库查找次数/提示词
	_knowledge_count = 0
	_knowledge_prompt = ""
	
	def get_data_str_content(self, data, key):
		if key in data:
			value = data[key]
			if isinstance(value, str):
				value = (value + "\n").strip("\n")
			return data[key]
			
		return ""
	
	def save_setting(self, data):
		data["memory_setting_content"] = self.get_memory_setting()
		data["temperature_setting_content"] = self.get_temperature_setting()
		data["enable_memory_fragment"] = self.get_enable_memory_fragment()
		data["enable_multiple_images"] = self.get_enable_multiple_images()
		data["enable_thinking_type"] = self.get_enable_thinking_type()
		data["show_thinking_content"] = self.get_show_thinking_content()
		data["knowledge_count"] = self.get_knowledge_count()
		data["knowledge_prompt"] = self.get_knowledge_prompt()
		
	
	def load_setting(self, data):
		self.set_memory_setting(self.get_data_str_content(data, "memory_setting_content"))
		self.set_temperature_setting(self.get_data_str_content(data, "temperature_setting_content"))
		self.set_enable_memory_fragment((self.get_data_str_content(data, "enable_memory_fragment")))
		self.set_enable_multiple_images((self.get_data_str_content(data, "enable_multiple_images")))
		self.set_enable_thinking_type((self.get_data_str_content(data, "enable_thinking_type")))
		self.set_show_thinking_content((self.get_data_str_content(data, "show_thinking_content")))
		self.set_knowledge_count((self.get_data_str_content(data, "knowledge_count")))
		self.set_knowledge_prompt((self.get_data_str_content(data, "knowledge_prompt")))
		
		
	
	
	def __init__(self, use_font):
		self.use_font = use_font
	# 设定窗口
	def open_settings(self, root):
		def on_ok():
			self.set_memory_setting(memory_setting.get("1.0", tk.END))
			self.set_knowledge_prompt(knowledge_prompt.get("1.0", tk.END).strip())
			
			self.set_temperature_setting(temperature_setting.get().strip('\n'))
			settings_win.destroy()  # 关闭窗口
		
		def on_cancel():
			settings_win.destroy()
		
		def check_status_enable_memory_fragment():
			self._enable_memory_fragment = checkpoint_enable_memory_fragment.get()
		
		def check_status_enable_multiple_images():
			self._enable_multiple_images = checkpoint_enable_multiple_images.get()
		
		def check_status_enable_thinking_type():
			self._enable_thinking_type = checkpoint_enable_thinking_type.get()
		
		def check_status_knowledge_count_type():
			self._knowledge_count = checkpoint_knowledge_count_type.get()
		
		def check_status_show_thinking_content():
			self._show_thinking_content = checkpoint_show_thinking_content.get()
		
		height = 800
		width = 1200
		# 创建设置窗口
		settings_win = tk.Toplevel(root)
		settings_win.title("设置")
		settings_win.geometry(f"{width}x{height}")
		settings_win.transient(root)  # 设置为父窗口的临时窗口
		settings_win.grab_set()       # 模态（必须关闭才能操作父窗口）
		
		up_part_menu = tk.Frame(settings_win, bd=2, relief="groove", width=width, height=height - 150)
		up_part_menu.pack_propagate(False)  # 固定尺寸
		up_part_menu.pack(side="top", padx=10, pady=20, fill="both", expand=True)
		
		bottom_menu = tk.Frame(settings_win, bd=2, relief="groove", height=50)
		bottom_menu.pack_propagate(False)  # 固定尺寸
		bottom_menu.pack(side="top", padx=10, pady=20, fill="both", expand=True)

		
		left_menu = tk.Frame(up_part_menu, bd=2, relief="groove", width=width / 2, height=height - 150)
		left_menu.pack_propagate(False)  # 固定尺寸
		left_menu.pack(side="left", padx=10, pady=20, fill="both", expand=True)
		
		right_menu = tk.Frame(up_part_menu, bd=2, relief="groove", width=width / 2, height=height - 150)
		right_menu.pack_propagate(False)  # 固定尺寸
		right_menu.pack(side="left", padx=10, pady=20, fill="both", expand=True)
		
		# 启用记忆碎片（使用额外的记忆碎片空间存储过往碎片记忆）
		checkpoint_enable_memory_fragment = tk.IntVar()
		checkpoint_enable_memory_fragment.set(self._enable_memory_fragment)
		
		enable_memory_fragment_label = tk.Label(left_menu, text="记忆碎片（试行功能，使用额外的记忆碎片空间存储过往碎片记忆，会在控制台输出具体内容）", font=(self.use_font, 10))
		enable_memory_fragment_label.pack(side=tk.TOP, fill=tk.X, expand=False)
		enable_memory_fragment_checkpoint = tk.Checkbutton(left_menu, text="启用记忆碎片", variable=checkpoint_enable_memory_fragment, command=check_status_enable_memory_fragment)
		enable_memory_fragment_checkpoint.pack()
		
		# 启用多图片功能
		checkpoint_enable_multiple_images = tk.IntVar()
		checkpoint_enable_multiple_images.set(self._enable_multiple_images)
		
		enable_memory_fragment_label = tk.Label(left_menu, text="允许角色多图片（和AI对话，AI会根据当前对话内容从\n图片列表查找图片返回，必须开图片展示才会生效）", font=(self.use_font, 10))
		enable_memory_fragment_label.pack(side=tk.TOP, fill=tk.X, expand=False)
		enable_memory_fragment_checkpoint = tk.Checkbutton(left_menu, text="允许角色多图片", variable=checkpoint_enable_multiple_images, command=check_status_enable_multiple_images)
		enable_memory_fragment_checkpoint.pack()
		
		# 深度思考文本显示
		checkpoint_show_thinking_content = tk.IntVar()
		checkpoint_show_thinking_content.set(self._show_thinking_content)
		
		enable_memory_fragment_label = tk.Label(left_menu, text="是否显示深度思考内容", font=(self.use_font, 10))
		enable_memory_fragment_label.pack(side=tk.TOP, fill=tk.X, expand=False)
		enable_memory_fragment_checkpoint = tk.Checkbutton(left_menu, text="显示深度思考内容", variable=checkpoint_show_thinking_content, command=check_status_show_thinking_content)
		enable_memory_fragment_checkpoint.pack()
		
		# 启用深度思考功能
		enable_thinking_frame = tk.Frame(left_menu, bd=0, relief="groove", height = 100)
		enable_thinking_frame.pack_propagate(False)  # 固定尺寸
		enable_thinking_frame.pack(padx=10, pady=20, fill=tk.X, expand=False)
		
		checkpoint_enable_thinking_type = tk.IntVar()
		checkpoint_enable_thinking_type.set(self._enable_thinking_type)
		
		enable_memory_fragment_label = tk.Label(enable_thinking_frame, text="深度思考选项开启后模型会进行深度思考并在上下文同步输出思考过程\n注意部分模型仅存在一种思考模式，后面两项选择是一样的。\n对于deepseek，是不思考/high/max思考模式，\n如果对应通义，中级思考=medium，最大思考是xhigh，\n豆包则是medium/high，各个模型有所不同", font=(self.use_font, 10))
		enable_memory_fragment_label.pack(side=tk.TOP, fill=tk.X, expand=False)
		
		
		think_1 = tk.Radiobutton(enable_thinking_frame, text="关闭思考", variable=checkpoint_enable_thinking_type, value=0, command=check_status_enable_thinking_type)
		think_2 = tk.Radiobutton(enable_thinking_frame, text="中级思考", variable=checkpoint_enable_thinking_type, value=1, command=check_status_enable_thinking_type)
		think_3 = tk.Radiobutton(enable_thinking_frame, text="最大思考", variable=checkpoint_enable_thinking_type, value=2, command=check_status_enable_thinking_type)

		think_1.pack(side=tk.LEFT)
		think_2.pack(side=tk.LEFT)
		think_3.pack(side=tk.LEFT)
		
		# 温度
		temperature_setting_label = tk.Label(left_menu, text="temperature（注意：某些模型无法配置temperature，例如Kimi是0.6，GLM是1.0）", font=(self.use_font, 10))
		temperature_setting_label.pack(side=tk.TOP, fill=tk.X, expand=False)
		temperature_setting = tk.Entry(left_menu, font=(self.use_font, 12))
		temperature_setting.pack(side=tk.TOP, fill=tk.X, padx=10,pady=10)
		temperature_setting.insert(tk.END,self._temperature_setting)
		
		# 记忆窗口
		memory_setting_label = tk.Label(left_menu, text="记忆储存设定提示词[注意：深度思考上下文不会作为记忆总结内容输入]", font=(self.use_font, 10))
		memory_setting_label.pack(side=tk.TOP, fill=tk.X, expand=False)
		memory_setting = tk.Text(left_menu, font=(self.use_font, 12),height = 10)
		memory_setting.pack(side=tk.TOP, fill=tk.BOTH, padx=10,pady=10)
		memory_setting.insert(tk.END,self._memory_setting)
		
		# 知识库检索迭代次数迭代
		knowledge_count_tip = tk.Label(right_menu, text="（懒得开发了，就是加载知识库，在knowledge目录下的test.txt文件写，\n# 标题 后面是正文这样的格式），下面的次数是加载次数", font=(self.use_font, 10))
		knowledge_count_tip.pack(side=tk.TOP)
		
		knowledge_count_frame = tk.Frame(right_menu, bd=0, relief="groove", height = 100)
		knowledge_count_frame.pack_propagate(False)  # 固定尺寸
		knowledge_count_frame.pack(padx=10, pady=20, fill=tk.X, expand=False,side=tk.TOP)
		
		checkpoint_knowledge_count_type = tk.IntVar()
		checkpoint_knowledge_count_type.set(self._knowledge_count)
		
		knowledge_count_1 = tk.Radiobutton(knowledge_count_frame, text="0", variable=checkpoint_knowledge_count_type, value=0, command=check_status_knowledge_count_type)
		knowledge_count_2 = tk.Radiobutton(knowledge_count_frame, text="1", variable=checkpoint_knowledge_count_type, value=1, command=check_status_knowledge_count_type)
		knowledge_count_3 = tk.Radiobutton(knowledge_count_frame, text="2", variable=checkpoint_knowledge_count_type, value=2, command=check_status_knowledge_count_type)
		knowledge_count_4 = tk.Radiobutton(knowledge_count_frame, text="3", variable=checkpoint_knowledge_count_type, value=3, command=check_status_knowledge_count_type)
		knowledge_count_5 = tk.Radiobutton(knowledge_count_frame, text="4", variable=checkpoint_knowledge_count_type, value=4, command=check_status_knowledge_count_type)

		knowledge_count_1.pack(side=tk.LEFT)
		knowledge_count_2.pack(side=tk.LEFT)
		knowledge_count_3.pack(side=tk.LEFT)
		knowledge_count_4.pack(side=tk.LEFT)
		knowledge_count_5.pack(side=tk.LEFT)
		
		
		tk.Button(bottom_menu, text="确定", command=on_ok).pack(pady=5,side="left", expand=True)
		tk.Button(bottom_menu, text="取消", command=on_cancel).pack(pady=5,side="left", expand=True)
		
		# 知识库额外提示词
		knowledge_prompt_label = tk.Label(right_menu, text="知识库搜索额外提示词：", font=(self.use_font, 10))
		knowledge_prompt_label.pack(side=tk.TOP, fill=tk.X, expand=False)
		knowledge_prompt = tk.Text(right_menu, font=(self.use_font, 12),height = 10)
		knowledge_prompt.pack(side=tk.TOP, fill=tk.BOTH, padx=10,pady=10)
		knowledge_prompt.insert(tk.END,self._knowledge_prompt)
		
		# 等待窗口关闭
		root.wait_window(settings_win)

	
	def set_memory_setting(self, memory_setting):
		self._memory_setting = ""
		if memory_setting == None:
			return
		if isinstance(memory_setting, str):
			self._memory_setting = memory_setting


	def get_memory_setting(self):
		return self._memory_setting


	def set_temperature_setting(self, temperature_setting):
		if temperature_setting == None:
			return
		try:
			temperature_setting = float(temperature_setting)
		except Exception as e:
			print(e)
			return
		if isinstance(temperature_setting, float):
			self._temperature_setting = temperature_setting
			if self._temperature_setting > 3.0:
				self._temperature_setting = 3.0
			elif self._temperature_setting < 0.1:
				self._temperature_setting = 0.1


	def get_temperature_setting(self):
		return self._temperature_setting

		
	def set_enable_memory_fragment(self, enable_memory_fragment):
		if isinstance(enable_memory_fragment, int):
			self._enable_memory_fragment = enable_memory_fragment
		else:
			self._enable_memory_fragment = 0


	def get_enable_memory_fragment(self):
		return self._enable_memory_fragment
	
	
	def set_enable_multiple_images(self, enable_multiple_images):
		if isinstance(enable_multiple_images, int):
			self._enable_multiple_images = enable_multiple_images
		else:
			self._enable_multiple_images = 0


	def get_enable_multiple_images(self):
		return self._enable_multiple_images
		
	def get_enable_thinking_type(self):
		return self._enable_thinking_type
	
	def get_knowledge_count(self):
		return self._knowledge_count
	
	def set_enable_thinking_type(self, enable_thinking_type):
		if isinstance(enable_thinking_type, int):
			self._enable_thinking_type = enable_thinking_type
		else:
			self._enable_thinking_type = 0
	
	def get_show_thinking_content(self):
		return self._show_thinking_content
	
	
	def set_show_thinking_content(self, show_thinking_content):
		if isinstance(show_thinking_content, int):
			self._show_thinking_content = show_thinking_content
		else:
			self._show_thinking_content = 1
			
	def get_show_thinking_content(self):
		return self._show_thinking_content
	
	
	def set_knowledge_count(self, knowledge_count):
		if isinstance(knowledge_count, int):
			self._knowledge_count = knowledge_count
		else:
			self._knowledge_count = 0
	
	def get_knowledge_prompt(self):
		return self._knowledge_prompt
	
	def set_knowledge_prompt(self, knowledge_prompt):
		self._knowledge_prompt = ""
		if knowledge_prompt == None:
			return
		if isinstance(knowledge_prompt, str):
			self._knowledge_prompt = knowledge_prompt
	
	
	
