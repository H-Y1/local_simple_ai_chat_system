import tkinter as tk
from tkinter import ttk


def on_listbox_select(event):
	"""获取并显示选中的选项"""
	# curselection() 返回选中项的索引元组
	selected_indices = listbox.curselection()
	if selected_indices:
		index = selected_indices[0]
		value = listbox.get(index)
		label_result.config(text=f"你选择了：{value}")


# 创建主窗口
root = tk.Tk()
root.title("列表选择器 - Listbox 示例")
root.geometry("300x250")

# 创建 Listbox 并设置选择模式
# selectmode 可选：tk.SINGLE（单选）, tk.BROWSE, tk.MULTIPLE（多选）, tk.EXTENDED[citation:4]
listbox = tk.Listbox(root, selectmode=tk.SINGLE, height=6)
listbox.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)

# 添加选项
options = ["Python", "JavaScript", "Java", "Go", "Rust", "C++","Python", "JavaScript", "Java", "Go", "Rust", "C++"]
for item in options:
	listbox.insert(tk.END, item)


# 绑定选中事件
listbox.bind("<<ListboxSelect>>", on_listbox_select)

# 显示结果的标签
label_result = tk.Label(root, text="请选择一个选项", fg="blue")
label_result.pack(pady=10)

# 添加滚动条（选项较多时的最佳实践）
scrollbar = ttk.Scrollbar(root, orient="vertical", command=listbox.yview)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
listbox.config(yscrollcommand=scrollbar.set)

root.mainloop()