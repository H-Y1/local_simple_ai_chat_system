import os

file_path = "saves/roles/aaa/knowledge/test.txt"
filename = os.path.basename(file_path)
print(filename.rsplit('.', 1)[0])  # 输出: test.txt