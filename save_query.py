import tkinter as tk
import os

class SaveQuery:
	use_font = ""
	save_file_name = ""
	def __init__(self, use_font):
		self.use_font = use_font
	# 设定窗口
	def open_settings(self, root):
		def ok():
			settings_win.destroy()  # 关闭窗口
		def close():
			self.save_file_name = ""
			settings_win.destroy()  # 关闭窗口
		def query():
			listbox.delete(0, tk.END)
			base_query_command = "dir /ad /b saves\\roles\\"
			find_str_command = ""
			if len(input_entry.get()) > 0:
				find_str_command = "| findstr " + input_entry.get()
			find_answer = os.popen(base_query_command + find_str_command).read()
			for item in find_answer.split("\n"):
				if item:
					listbox.insert(tk.END, item)
		def on_listbox_select(event):
			selected_indices = listbox.curselection()
			if selected_indices:
				index = selected_indices[0]
				self.save_file_name = listbox.get(index)
		self.save_file_name = ""
		height = 600
		width = 800
		# 创建设置窗口
		settings_win = tk.Toplevel(root)
		settings_win.title("设置")
		settings_win.geometry(f"{width}x{height}")
		settings_win.transient(root)  # 设置为父窗口的临时窗口
		settings_win.grab_set()       # 模态（必须关闭才能操作父窗口）
		
		frame = tk.Frame(settings_win)
		frame.pack(fill=tk.X, padx=10, side=tk.TOP)
		
		input_entry = tk.Entry(frame, font=(self.use_font, 12))
		input_entry.bind("<Return>", lambda event: query())
		input_entry.pack(side=tk.TOP, fill=tk.X, expand=False)
		
		tk.Button(frame, text="搜索", command=query).pack(pady=5,side="left", expand=True)
		
		
		listbox = tk.Listbox(settings_win, selectmode=tk.SINGLE, height=20)
		listbox.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)
		
		# 绑定选中事件
		listbox.bind("<<ListboxSelect>>", on_listbox_select)
		
		bottom_frame = tk.Frame(settings_win)
		bottom_frame.pack(fill=tk.X, padx=10, side=tk.TOP)
		
		tk.Button(bottom_frame, text="确定", command=ok).pack(pady=5,side= tk.LEFT, expand=True)
		tk.Button(bottom_frame, text="关闭", command=close).pack(pady=5,side= tk.LEFT, expand=True)
		
		query()
		
		# 等待窗口关闭
		root.wait_window(settings_win)
