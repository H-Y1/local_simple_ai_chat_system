import random
import re

# ======================
# 深度记忆核心类
# ======================
class MemoryFragment:
	def __init__(self, max_size=200):
		self._memory_pool = []  # 存储 [{"content": "...", "weight": 0}, ...]，记忆权重越高越靠前，记忆权重越低越靠后
		self._max_size = max_size
		self._timestamp_seq = 1
	
	def load(self,data):
		self._memory_pool = []
		if "memory_pool_content" in data:
			self._memory_pool = data["memory_pool_content"]
		# 时间戳序列
		self._timestamp_seq = 0
		for mem in self._memory_pool:
			self._timestamp_seq = max(mem.get("timestamp_seq", 0),self._timestamp_seq)
		self._timestamp_seq = self._timestamp_seq + 1
		
	def get_timestamp_seq(self):
		return self._timestamp_seq
	
	def save(self,data):
		data["memory_pool_content"] = self._memory_pool

	def get_size(self):
		return len(self._memory_pool)
	# -----------------------
	# 记忆池的 get / set 方法
	# -----------------------
	def get_memory_pool(self):
		"""获取整个记忆池的副本（用于外部查看或调试）"""
		return self._memory_pool.copy()
	
	def clear_memory_pool(self):
		self._memory_pool.clear()
		self._timestamp_seq = 1

	def set_memory_pool(self, new_pool):
		"""设置整个记忆池（需确保数据结构正确，且不超过最大容量）"""
		if not isinstance(new_pool, list):
			raise TypeError("new_pool must be a list")
		for item in new_pool:
			if not isinstance(item, dict) or "content" not in item or "weight" not in item:
				raise ValueError("Each memory item must be a dict with 'content' and 'weight' keys")
		self._memory_pool = new_pool[:self._max_size]

	# -----------------------
	# 1. 添加新记忆片段（自动管理）
	# -----------------------
	def add_memory(self, contents: list[str]):
		# 添加记忆权重
		add_memory_weight = 10
		# 记忆条目较多时，取中位数
		if len(self._memory_pool) > 5:
			add_memory_weight = self._memory_pool[(int)(len(self._memory_pool) / 2)]["weight"]
		
		# 所有记忆权重 -1（自然遗忘），并移除非正值权重的记忆
		for mem in self._memory_pool:
			mem["weight"] -= (int)(add_memory_weight * 0.2 * (self._max_size / (self._max_size + len(self._memory_pool) * 3)) + 1)
		
		new_mems = []
		for content in contents:
			# 新增记忆，默认权重10，时间序列+1
			new_mems.append({"content": content, "weight": 10, "timestamp_seq": self._timestamp_seq})
			self._timestamp_seq = self._timestamp_seq + 1
		for new_mem in new_mems:
			# 使用插入排序，从后向前检测，直到前面的记忆权重高于自己
			insert_pos = len(self._memory_pool)
			for i in range(len(self._memory_pool) - 1, -1, -1):
				if self._memory_pool[i]["weight"] >= new_mem["weight"]:
					insert_pos = i + 1
					break
				insert_pos = i
			self._memory_pool.insert(insert_pos, new_mem)
		# 检测记忆总长度，如果长度超过最大长度，则删除最后的记忆
		while len(self._memory_pool) > self._max_size:
			self._memory_pool.pop()
	
	def search_recent_topics(self):
		if len(self._memory_pool) <= 3:
			return []
		need_memory = self._memory_pool[:3]
		for i in range(2):
			if need_memory[i]["timestamp_seq"] > need_memory[i + 1]["timestamp_seq"]:
				temp_need_memory = need_memory[i]
				need_memory[i] = need_memory[i + 1]
				need_memory[i + 1] = temp_need_memory
		if need_memory[0]["timestamp_seq"] > need_memory[1]["timestamp_seq"]:
				temp_need_memory = need_memory[0]
				need_memory[0] = need_memory[1]
				need_memory[1] = temp_need_memory
		return need_memory
	
	# -----------------------
	# 2. 关键词检索 + 权重奖励
	# -----------------------
	def search_and_reward(self, keywords: list[str]):
		# 相似匹配并返回权重
		def similar_match(ore_word: str, match_word: str) -> float:
			match_words = 0
			total_word = len(match_word)
			j = 0
			match_start = -1
			match_end = -1
			for i in range(total_word):
				if ore_word[match_words] == match_word[i]:
					if match_start == -1:
						match_start = i
					match_words += 1
				if match_words == len(ore_word):
					match_end = i
					break
			if match_end == -1:
				match_end = len(match_word)
			match_lenth = match_end - match_start
			# 匹配词越多则越接近结果，匹配长度越长越偏离结果，匹配准确性也受到匹配长度再总长度中占比影响
			match_weight = (match_words / len(ore_word)) * (0.2 + 0.8 * (match_words / match_lenth) * (total_word +  len(keywords))/ (total_word + match_lenth))
			return match_weight
		# 附近记忆权重强化
		def memory_strength_near(weight: int, timestamp_seq: int):
			# 强化附近时间点的记忆
			for i in range(len(self._memory_pool)):
				distinct_count = abs(self._memory_pool[i]["timestamp_seq"] - timestamp_seq)
				if distinct_count != 0 and distinct_count <= 5:
					self._memory_pool[i]["weight"] += (int)(0.5 / distinct_count * weight + 1)
					
				
			
		if not keywords:
			return []
		
		# 待选择记忆列表
		selected_memory = []
		
		# 关键词匹配，如果content里面包含匹配词，将记忆选中，weight权重+(记忆池数量 * 最大尺寸 * 3)/(最大尺寸 * 10) + 2，最大不超过20，并加入选中记忆中
		# 回忆强化
		mem_strength = (int)((self.get_size() * self._max_size * 2) / (self._max_size * 10) + 4)
		mem_strength = min(mem_strength,20)
		# 全词匹配
		for mem in self._memory_pool:
			content = mem["content"]
			matched = False
			for kw in keywords:
				if kw in content:
					matched = True
					break
			if matched:
				mem["weight"] += mem_strength
				memory_strength_near(mem_strength,mem.get("timestamp_seq"))
				
				selected_memory.append(mem)
		# 相似匹配
		if len(selected_memory) == 0:
			for mem in self._memory_pool:
				content = mem["content"]
				matched = False
				for kw in keywords:
					weight = similar_match(kw, content)
					if weight > 0.5:
						mem["weight"] += (int)((mem_strength / 2) * weight)
						memory_strength_near((int)((mem_strength / 2) * weight),mem.get("timestamp_seq"))
						selected_memory.append(mem)
						
					
		
		# 使用冒泡排序将记忆池子里面的记忆重新排序（优化版冒泡排序）
		n = len(self._memory_pool)
		for i in range(n - 1):
			swapped = False
			for j in range(0, n - i - 1):
				if self._memory_pool[j]["weight"] < self._memory_pool[j + 1]["weight"]:
					self._memory_pool[j], self._memory_pool[j + 1] = self._memory_pool[j + 1], self._memory_pool[j]
					swapped = True
			if not swapped:
				break
		
		# 简单确定返回记忆的列表
		simple_return_mem_list = self.get_top_memories(selected_memory)
		# 最终确定返回记忆的列表
		final_return_mem_list = []
		need_timestamp_seq_set = set()
		for simple_return_mem in simple_return_mem_list:
			timestamp_seq = simple_return_mem["timestamp_seq"]
			need_timestamp_seq_set.update(range(max(1, timestamp_seq - 2), min(timestamp_seq + 3, self._timestamp_seq)))
		need_timestamp_seq_list = sorted(need_timestamp_seq_set)
		
		# timestamp_seq 添加已经确保是不会重复的，所以用字典
		temp_mem_dict = {}
		for mem_unit in self._memory_pool:
			temp_mem_dict[mem_unit["timestamp_seq"]] = mem_unit
		for need_timestamp_seq in need_timestamp_seq_list:
			final_return_mem_list.append(temp_mem_dict[need_timestamp_seq])
		return final_return_mem_list

	def get_top_memories(self, selected_memory, count=5):
		final_selected_memory = []
		
		# 选中的记忆如果大于5条，则随机重新选中5条放入最终选择记忆（权重/权重和 作为选中几率）
		if len(selected_memory) > count:
			total_weight = sum(mem["weight"] for mem in selected_memory)
			# 避免除零
			if total_weight == 0:
				final_selected_memory = random.sample(selected_memory, count)
			else:
				# 根据权重比例随机选取 count 条（允许重复，但去重保证唯一记忆）
				# 为保持不重复，使用随机无放回或模拟轮盘赌直到取够不重复条目
				temp_pool = selected_memory.copy()
				final_selected_memory = []
				for _ in range(min(count, len(temp_pool))):
					# 动态计算当前池子的总权重
					cur_total = sum(m["weight"] for m in temp_pool)
					if cur_total == 0:
						chosen = random.choice(temp_pool)
					else:
						rand = random.uniform(0, cur_total)
						accum = 0
						chosen = None
						for m in temp_pool:
							accum += m["weight"]
							if accum >= rand:
								chosen = m
								break
						if chosen is None:
							chosen = temp_pool[-1]
					final_selected_memory.append(chosen)
					temp_pool.remove(chosen)  # 防止重复选中同一条
		else:
			# 否则最终选择记忆 = 已选中记忆
			final_selected_memory = selected_memory.copy()
		
		# 返回最终记忆（以内容为主的简化形式，也可返回完整对象）
		return final_selected_memory


if __name__ == "__main__":
	deep_memory = MemoryFragment()
	deep_memory.add_memory(["aaa","bbb","aa0","aa1","aa2","aa3","aa4","aa5","ccc","ddd","eee","fff","ggg","hhh","iii","jjj","kkk","000","111","222"])
	print(deep_memory.search_and_reward("a"))