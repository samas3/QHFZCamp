<h1 align="center" style="border-bottom:none; padding-bottom:0;">
  实验：定向口令爆破|基于PII的口令猜测
</h1>

#### 实验：PCFG 方法理解 + TarGuess-I 训练与使用

> 本实验只使用**合成的虚拟数据**（fake PI / fake password），用于教学与研究演示；禁止用真实个人信息或未经授权的数据。

## 1. 实验目标

1. 理解 PCFG（概率上下文无关文法）在口令猜测中的核心思路：**结构（pattern）+ 终结符（terminal）+ 概率排序**。
2. 能读懂并解释 TarGuess-I 输出的模型文件中“结构概率/终结符概率”的含义。
3. 能完成 TarGuess-I 的**训练**（train）与**猜测**（guess），并用 top-k 指标评估效果。
4. 理解“定向猜测（targeted guessing）”为何比通用猜测更有效：个人信息语义标签如何改变结构分布与候选排序。

## 2. 实验环境与材料

- 目录：`TarGuess-I-main/`
- 可执行文件：
  - `TarGuess-I-main/TarGuess_I_Train/targuess1_train`
  - `TarGuess-I-main/TarGuess_I_Guess/targuess1_guess`
- Python 3（用于生成虚拟数据、评估 top-k）

## 3. 预习：PCFG 的“结构—概率—生成”

本节只保留**关键概念**（不要求掌握形式化推导）。你可以把 PCFG 理解为：

> 用“口令长什么样（结构）”+“每一段常用什么具体字符串（终结符）”来建模，并按概率从高到低输出候选口令。

### 3.1 结构抽象（pattern）

把口令映射为结构：字母段 `L`、数字段 `D`、符号段 `S`（有的实现会保留长度，如 `L8D3S1`；也有实现会把“连续同类段”压缩为重复标签）。

例：`password123!` 可以抽象为：

- 字母段（letter）：`password`
- 数字段（digit）：`123`
- 符号段（symbol）：`!`
- 结构（pattern）：`L + D + S`（或写成 `L8D3S1`）

结构的意义：它描述了“先字母、再数字、再符号”这种常见模板，而不关心具体内容是什么。

### 3.2 训练（计数 → 概率）

训练集里通常要统计两类概率：

- **结构概率** `P(structure)`：某种结构出现的频率，例如 `L+D`、`B`（生日）、`A+D`（用户名+数字）等。
- **终结符概率** `P(terminal | slot)`：在某个结构“槽位”里，常出现的具体串。例如在“数字段长度为 4”的位置，`2025` 出现得多，那么 `P(D4 -> 2025)` 就高。

直观理解：结构告诉我们“模板”，终结符告诉我们“填什么内容更常见”。

### 3.3 猜测（按概率从高到低生成）

生成候选口令时，常用一个简单的乘法模型做排序：

`P(password) = P(structure) × Π P(terminal)`

也就是：

1. 先选一个高概率结构；
2. 再在结构的各个位置，选高概率终结符进行“填空”；
3. 把得到的候选按概率从高到低输出（并设置猜测预算：每个用户最多输出 N 条）。


### 3.4 为什么“top-k”能评价模型

在实际攻击/防御评估里，攻击者通常只有有限猜测次数（预算）。因此我们用：

- **top-1 命中率**：每人只猜 1 次，能猜中的比例；
- **top-10 / top-100 命中率**：每人最多猜 10/100 次，能猜中的比例。

命中率越高，说明模型越能把“更可能的口令”排在前面。

<div style="page-break-after: always;"></div>


## 4. TarGuess-I：带“个人信息语义标签”的个性化 PCFG

TarGuess-I 在结构里加入个人信息相关的标签（例如生日/用户名/邮箱前缀等），并在训练时识别“口令中哪些片段来自 PI”，从而让生成更贴合目标用户。

### 4.1 传统 PCFG 的不足（为什么需要 TarGuess）

传统 PCFG 多数只看“口令本身”，它能学到“高频口令模板”，但对定向目标往往不够好，例如：

- 你知道目标的生日、用户名、手机号后 4 位，但传统 PCFG 不会主动利用这些信息；
- 它更倾向输出“对所有人都常见”的候选（如某些通用弱口令），而不是“对这个人更像”的候选。

### 4.2 TarGuess 做了什么（核心思路，不讲伪代码）

TarGuess 的核心是：把“可能来自个人信息的片段”当作一种**特殊符号/标签**写进结构里。

常见重要标签可以粗略理解为：

> 说明：不同 TarGuess 实现/版本的标签字母可能不同；本实验以本仓库的 C++ 实现为准（见 `TarGuess_I_Train/src/person.cpp`、`TarGuess_I_Guess/src/person.cpp`）。

- `B`：完整生日 `YYYYMMDD`（如 `19940503`）
- `h/i/j/k/l/m/n/o/p/q/r`：生日的常见变体（如去掉某些 0、`YYYYMM`、`YYMMDD`、`MMDD`、`MMDDYYYY` 等）
- `A`：用户名（account）
- `u`：用户名中的“第一段连续数字”（若存在，如 `abc2025` → `2025`）
- `v`：用户名中的“第一段连续字母”（若存在，如 `abc2025` → `abc`）
- `E`：邮箱前缀（`xxx@domain` 的 `xxx`）
- `s`：邮箱前缀中的“第一段连续数字”（若存在）
- `t`：邮箱前缀中的“第一段连续字母”（若存在）
- `N/a/b/c/d/e/f/g`：姓名拼音相关的多种写法（全拼拼接、首字母缩写、姓/名组合等）
- `C`：手机号完整串（本实现用 `C` 表示 phone）
- `G`：证件号完整串
- `w`：证件号后 4 位
- 其余未被 PI 标签覆盖的位置会被标成 `L/D/S`（字母/数字/符号）

训练时，TarGuess 会做一件“很像标注”的事：

1. 对每条样本（PI + 真实口令），检查口令里是否出现了生日/用户名/邮箱前缀等子串；
2. 如果出现，就把那段位置标上相应标签；
3. 剩下没被标注的位置，再按字符类型标成 `L/D/S`；
4. 这样就得到一个“包含 PI 标签的结构”。

猜测时，TarGuess 反过来做“填空”：

- 结构里遇到 `B/A/E/...` 这种标签，就用目标用户的对应 PI 值（或变体）来替换；
- 结构里遇到 `L/D/S` 段，就从训练学到的高概率终结符里挑选；
- 最后按概率排序输出候选。

你不需要背每个标签字母的细节；只需要把握两点：

1. 训练数据里“PI→口令”的复用越强，模型越容易把这些模式排到前面。
2. 猜测时输入的 PI 越完整、越准确，top-k 命中率通常越高。

<div style="page-break-after: always;"></div>


## 5. 实验任务

### 任务 A0：热身（先不跑程序，猜口令）

下面给出训练集中的 5 个虚拟人物（PI 信息）。请你们**不看真实口令**，仅根据常见的“人类取口令习惯”写出你认为最可能的候选（多写几条，尽量覆盖“生日/用户名/组合/变体”）。

> 注意：这些都是虚拟数据，仅用于课堂。

| 编号 | email | name（拼音，空格分隔） | username | birthday | phone | gid | 真实口令（留空） | 口令猜测1 | 口令猜测2 | 口令猜测3 | 口令猜测4 | 口令猜测5 |
| ---: | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | zhaona0@example.com | zhao na | zhaona | 20020108 | 18562137219 | 15630820020108673X |  |  |  |  |  |  |
| 2 | wangyu@example.com | wang yu | wangyu | 20011227 | 17387166832 | 387610200112278425 |  |  |  |  |  |  |
| 3 | zhouming5013@example.com | zhou ming | zhouming5013 | 20030323 | 18316590521 | 572546200303231575 |  |  |  |  |  |  |
| 4 | zhangyu@example.com | zhang yu | zhangyu | 20000221 | 15308520765 | 437751200002216816 |  |  |  |  |  |  |
| 5 | wanglei4@example.com | wang lei | wanglei | 19940503 | 18027895416 | 253684199405033980 |  |  |  |  |  |  |

可选提示（只提示思路，不给答案）：

- 生日：`YYYYMMDD`、`YYMMDD`、`MMDD`、去掉某些 0 的变体
- 用户名/邮箱前缀：`username`、`username123`、`username + 生日后4位`
- 姓名缩写：如 `wy` + 生日
- 符号后缀：如 `!`、`.`、`_` 等

### 任务 A：手工 PCFG（理解结构与概率）

教师提供 20–30 条示例口令（不含真实 PI）。每组完成：

1. 把每条口令抽象成结构（L/D/S 段）。
2. 统计 top-5 结构出现频率，计算 `P(structure)`。
3. 选 1 个结构，统计其中数字段/符号段的常见终结符（例如 `D4` 的 top-5）。
4. 用“结构概率 × 终结符概率”的方式，手工写出你们认为 top-10 的候选口令（只要方法正确，不要求命中）。

### 任务 B：生成虚拟训练/测试数据（全班统一）

在 `TarGuess-I-main/` 下执行：

```bash
python3 tools/generate_lab_dataset.py --seed 20251227 --train 500 --test 120
```

会生成：

- `TarGuess-I-main/lab_data/train.tsv`
- `TarGuess-I-main/lab_data/test.tsv`

格式为 7 列（Tab 分隔）：

`email	password	name	gid	username	phone	birthday`

### 任务 C：训练 TarGuess-I 模型

```bash
cd TarGuess_I_Train
mkdir -p ../lab_models
cp config_lab.ini config.ini
./targuess1_train
```

训练完成后应生成：`TarGuess-I-main/lab_models/lab_model.txt`

#### 模型文件 `lab_model.txt` 的输出格式（理解）

这是一个**纯文本、Tab 分隔**的模型文件，整体结构是：

1) **第 1 段：结构（pattern）概率表**（直到遇到空行）

每行格式：

`<pattern>\t<prob>`

- `pattern`：结构字符串（由 `L/D/S` 与上述 PI 标签字母组成，如 `B`、`A`、`vDDDD` 等）
- `prob`：该结构在训练集中出现的相对频率（近似理解为 `P(pattern)`）

**pattern 怎么读（这点很关键）**  
本仓库的 TarGuess-I 实现里，`L/D/S` 的长度不是写成 `L8/D3/S1` 这种“带数字下标”的形式，而是直接用重复字母表示长度：

- `DDD` 就表示“连续 3 位数字段”（相当于传统写法 `D3`）
- `LLLLL` 就表示“连续 5 位字母段”（相当于 `L5`）
- 之所以你会在模型里看到 `ADDD` 而不是 `AD3`，就是因为这里用“重复次数”编码了长度

而 PI 标签（如 `A/B/E/...`）通常用单个字母表示“一个连续片段”，不在 pattern 里展开到逐字符长度。

2) **空行**（分隔符）

3) **第 2 段：终结符（terminal）概率表**（到文件末尾）

每行格式：

`<TypeLen>\t<terminal>\t<prob>`

- `TypeLen`：`D<k>` / `L<k>` / `S<k>`，表示数字段/字母段/符号段，长度为 `k`
- `terminal`：该段的具体字符串（如 `123`、`2025`、`!`）
- `prob`：在“类型=Type 且长度=k”这个条件下，该字符串出现的相对频率（可理解为 `P(terminal | Type,k)`）

示例（截取 `lab_model.txt` 开头几行；不同随机种子/训练规模会略有不同）：

```text
ADDD	0.184
B	0.182
bB	0.094
A	0.09
n	0.082
Al	0.082
```

这几行的直观解释（示例）：

- `ADDD	0.184`：约 18.4% 的训练口令符合“用户名片段 + 3 位数字”的结构（`A + DDD`，也可读作 `A + D3`）
- `B	0.182`：约 18.2% 的训练口令就是完整生日 `YYYYMMDD`
- `A	0.09`：约 9.0% 的训练口令就是用户名本身
- `n	0.082`：约 8.2% 的训练口令是生日的某种变体（本实现里 `n` 常对应 `MMDD` 这种片段）
- `Al	0.082`：约 8.2% 的训练口令符合“用户名片段 + 生日变体”（这里 `l` 属于生日变体标签之一，例如 `YYMMDD`）

检查模型文件结构（打开前几行/后几行即可）：

```bash
head -n 20 ../lab_models/lab_model.txt
tail -n 20 ../lab_models/lab_model.txt
```

在报告里回答：

1. 你观察到的“高概率结构”是什么？它们对应了哪些常见口令模板？
2. 你观察到的“终结符概率”中，数字串/符号串的 top-3 是什么？这些来自于你们的训练数据生成模板吗？

### 任务 D：对测试集进行定向猜测

```bash
cd ../TarGuess_I_Guess
mkdir -p ../lab_output
cp config_lab.ini config.ini
./targuess1_guess
```

输出在：`TarGuess-I-main/lab_output/guesses.txt`

#### 猜测输出 `guesses.txt` 的格式、含义、作用

`guesses.txt` 是一个**纯文本、Tab 分隔**的结果文件，每行格式为：

`<guess_password>\t<prob>`

- `guess_password`：生成的一个候选口令
- `prob`：该候选在模型下的“相对概率/打分”（用于排序；越大越靠前）

**作用**：这是 TarGuess-I 的“猜测列表”，用来评估模型在有限预算下能否猜中真实口令。

**重要：如何对应到每个用户**  
该文件通常**不写用户ID**，而是按测试集 `lab_data/test.tsv` 的行顺序依次输出：

- 第 1 个用户的猜测：文件的前 `maximum_guess_num` 行（或更少，取决于模型能生成多少）
- 第 2 个用户的猜测：紧接着的下一段
- 以此类推

如果你只想看测试集第 1 个用户的前 20 条猜测（示例）：

```bash
head -n 20 ../lab_output/guesses.txt
```

示例（截取 `guesses.txt` 开头几行；这是“第 1 个用户”的候选列表片段）：

```text
20051110	0.182
yangqiang123	0.178959
yangqiang	0.09
yangqiang051110	0.082
1110	0.082
```

### 任务 E：评估 top-k 命中率

```bash
python3 ../tools/eval_topk.py \
  --test-set ../lab_data/test.tsv \
  --guess-output ../lab_output/guesses.txt \
  --per-user 100 \
  --k 1,10,100
```

说明：

- `--per-user` 填你在 `config.ini` 里设置的 `maximum_guess_num`（这是“最多生成多少条”）。
- 如果模型规模较小导致实际输出行数不足，脚本会自动按“实际每用户可用行数”评估，并在 stderr 打印 warning。

#### 评估输出的格式、含义、作用

评估脚本会输出若干行，每行格式为：

`top-<k>\t<hits>/<users>\t<rate>`

- `k`：每个用户允许尝试的猜测次数（预算）
- `hits/users`：在 top-k 内猜中的用户数量 / 总用户数量
- `rate`：命中率（`hits/users` 的小数形式）

**作用**：把“猜测列表”转成可比较的指标；top-k 越高说明模型越能把更可能的口令排在前面。

示例（一次真实运行输出；不同随机种子/训练规模会不同）：

```text
warning: only 20 guess lines per user are available; evaluating with per-user=20
top-1	0/120	0.0000
top-10	7/120	0.0583
top-100	15/120	0.1250
```

把输出的 top-1 / top-10 / top-100 命中率贴到报告中，并解释：

- 哪类口令最容易被命中？（如生日、用户名+123 等）
- 哪类口令最不容易被命中？（你能从结构/终结符概率解释原因吗？）

### 任务 F（对抗/扩展）：PI 缺失对效果的影响

任选一种“缺失/扰动”策略，重新猜测并评估（至少做 1 次）：

- 把 `lab_data/test.tsv` 的 `birthday` 列清空
- 把 `username` 列清空
- 把 `email` 列清空

#### 缺失实验的输出是什么、为什么有用

你会得到一套新的：

- `guesses.txt`：新的猜测列表（因为 PI 变了）
- top-k 命中率：新的评估指标

**作用**：用“指标变化”量化某个 PI 字段对定向猜测的贡献；这也是防御侧最关心的问题（哪些信息泄露最致命）。

#### 如何正确“清空某一列”（保持文件仍是 7 列 Tab 分隔）

`test.tsv` 的列顺序固定为：

`email	password	name	gid	username	phone	birthday`

为了还能评估命中率，建议**只清空 PI 字段**，保留第 2 列 `password` 作为真实口令（供 `eval_topk.py` 对比用）。

示例（任选其一）：

1) 清空生日（第 7 列）：

```bash
awk -F '\t' 'BEGIN{OFS="\t"}{$7=""; print}' ../lab_data/test.tsv > ../lab_data/test_no_birthday.tsv
```

2) 清空用户名（第 5 列）：

```bash
awk -F '\t' 'BEGIN{OFS="\t"}{$5=""; print}' ../lab_data/test.tsv > ../lab_data/test_no_username.tsv
```

3) 清空邮箱（第 1 列）：

```bash
awk -F '\t' 'BEGIN{OFS="\t"}{$1=""; print}' ../lab_data/test.tsv > ../lab_data/test_no_email.tsv
```

然后把 `TarGuess_I_Guess/config.ini` 的 `personal_info_path` 指向新文件，再运行任务 D + E 复现一次即可。

对比 top-k 命中率变化，并回答：哪个字段影响最大？为什么？


<div style="page-break-after: always;"></div>


## 6. 提交物与评分建议（示例）

每组提交 1 份实验报告（建议 3–6 页），包含：

1. **原理理解（用自己的话）**：
   - PCFG 的“结构/终结符/概率排序”三件事分别是什么
   - TarGuess 相对传统 PCFG 的改进点是什么（为什么能更“定向”）
2. **任务 A0 热身结果**：
   - 你们对 5 个虚拟人物各写了哪些候选（至少每人 3 条）
   - 你们认为“最像人类会设的口令模式”是什么（给出理由）
3. **任务 A 手工 PCFG**：
   - 结构统计表（top-5 结构 + 概率）
   - 至少 1 个结构的终结符统计（top-5）
   - 你们手工生成的 top-10 候选列表（写出你们的排序依据）
4. **TarGuess-I 训练与猜测复现**：
   - 生成数据/训练/猜测/评估的命令与关键配置（`maximum_guess_num` 等）
   - top-1/top-10/top-100 命中率
5. **模型文件解读**：
   - 从 `lab_model.txt` 里挑 3 条高概率结构，解释它们像什么“人类口令模板”
   - 从终结符部分挑 3 条高概率条目，解释它们可能来自哪类习惯（如年份、常见符号等）
6. **对抗实验（任务 F）**：
   - 缺失字段设置、top-k 对比结果
   - 哪个字段影响最大、为什么（结合第 4 节原理解释）

建议同时打包附带以下文件（便于教师复现）：

- `TarGuess-I-main/lab_models/lab_model.txt`
- `TarGuess-I-main/lab_output/guesses.txt`
- 你们用于任务 F 的修改版测试集（如果有）

评分建议（100 分）：

- 原理理解（20）：能把 PCFG / TarGuess 讲清楚、无明显概念错误
- 热身猜口令（10）：候选覆盖面合理（生日/用户名/组合/变体等）
- TarGuess 训练与运行（25）：能跑通、产出模型与猜测结果
- 评估与模型解读（25）：top-k 评估正确，能从结构/终结符解释现象
- 对抗实验与反思（20）：字段影响分析合理，能提出防御建议

## 7. 合法合规与安全提示

- 仅使用本实验生成的虚拟数据；不得用真实账户/真实 PI。
- 不得将该工具用于任何未经授权的口令攻击。
- 课堂演示建议在断网环境或隔离环境进行。
